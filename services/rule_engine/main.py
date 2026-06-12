import json
import paho.mqtt.client as mqtt
from dotenv import load_dotenv
import os
import sys
import time

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from database.db_helper import DatabaseHelper

load_dotenv()

MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))

db = DatabaseHelper()

last_auto_watering_time = 0
pump_auto_active = False

def on_connect(client, userdata, flags, rc):
    print("Rule Engine conectado a MQTT Broker!")
    client.subscribe("iot/sensores/telemetria")
    client.subscribe("iot/vision/alerta")
    client.subscribe("iot/actuadores/bomba/estado")

def on_message(client, userdata, msg):
    try:
        if msg.topic == "iot/sensores/telemetria":
            payload = json.loads(msg.payload.decode())
            temp = payload.get("temperatura")
            hum_env = payload.get("humedad_ambiental")
            hum_soil = payload.get("humedad_suelo")
            
            db.insert_telemetry(temp, hum_env, hum_soil)
            
            global last_auto_watering_time, pump_auto_active
            current_time = time.time()

            # Reglas
            if hum_soil < 30.0:
                # Anti-Spam: Solo alertar y regar si pasaron al menos 60 segundos
                if current_time - last_auto_watering_time > 60:
                    alert_msg = f"ALERTA: Humedad de suelo muy baja ({hum_soil}%)."
                    print(alert_msg)
                    db.insert_alert("CRITICAL", alert_msg)
                    client.publish("iot/alerta/notificar", alert_msg)
                    
                    # Riego automático
                    client.publish("iot/actuadores/bomba", "ON")
                    client.publish("iot/alerta/notificar", "🚰 Sistema de riego encendido automáticamente.")
                    last_auto_watering_time = current_time
                    pump_auto_active = True
            
            elif hum_soil > 60.0 and pump_auto_active:
                # Si la humedad subió gracias al riego automático, lo apagamos
                client.publish("iot/actuadores/bomba", "OFF")
                pump_auto_active = False
                
        elif msg.topic == "iot/vision/alerta":
            payload = json.loads(msg.payload.decode())
            tipo = payload.get("tipo")
            conf = payload.get("confianza")
            imgPath = payload.get("imagen_path")
            alert_msg = f"ALERTA VISUAL: Se detectó {tipo} con confianza {conf}."
            print(alert_msg)
            db.insert_alert("VISUAL", alert_msg, imgPath)
            
            # Enviar notificación estructurada para el bot
            notif = {
                "mensaje": alert_msg,
                "imagen_path": imgPath
            }
            client.publish("iot/alerta/notificar_visual", json.dumps(notif))
            
        elif msg.topic == "iot/actuadores/bomba/estado":
            estado = msg.payload.decode()
            if estado == "OFF":
                success_msg = "✅ Riego finalizado con éxito. Sensores de humedad estabilizados."
                print(success_msg)
                client.publish("iot/alerta/notificar", success_msg)
            
    except Exception as e:
        print(f"Error procesando mensaje: {e}")

client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message

client.connect(MQTT_BROKER, MQTT_PORT, 60)

print("Iniciando Rule Engine...")
try:
    client.loop_forever()
except KeyboardInterrupt:
    print("Deteniendo...")
    client.disconnect()
