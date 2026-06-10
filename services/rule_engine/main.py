import json
import paho.mqtt.client as mqtt
from dotenv import load_dotenv
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from database.db_helper import DatabaseHelper

load_dotenv()

MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))

db = DatabaseHelper()

def on_connect(client, userdata, flags, rc):
    print("Rule Engine conectado a MQTT Broker!")
    client.subscribe("iot/sensores/telemetria")
    client.subscribe("iot/vision/alerta")

def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode())
        if msg.topic == "iot/sensores/telemetria":
            temp = payload.get("temperatura")
            hum_env = payload.get("humedad_ambiental")
            hum_soil = payload.get("humedad_suelo")
            
            db.insert_telemetry(temp, hum_env, hum_soil)
            
            # Reglas
            if hum_soil < 30.0:
                alert_msg = f"ALERTA: Humedad de suelo muy baja ({hum_soil}%)."
                print(alert_msg)
                db.insert_alert("CRITICAL", alert_msg)
                client.publish("iot/alerta/notificar", alert_msg)
                
                # Riego automático
                client.publish("iot/actuadores/bomba", "ON")
                client.publish("iot/alerta/notificar", "🚰 Sistema de riego encendido automáticamente.")
                
        elif msg.topic == "iot/vision/alerta":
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
