import time
import json
import random
import paho.mqtt.client as mqtt
from dotenv import load_dotenv
import os

load_dotenv()

MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("Connected to MQTT Broker!")
    else:
        print(f"Failed to connect, return code {rc}")

client = mqtt.Client()
client.on_connect = on_connect
client.connect(MQTT_BROKER, MQTT_PORT, 60)
client.subscribe("iot/actuadores/bomba")

is_watering = False

def on_message(client, userdata, msg):
    global is_watering
    if msg.topic == "iot/actuadores/bomba":
        comando = msg.payload.decode()
        if comando == "ON":
            is_watering = True
            print("\n*** 🚰 HARDWARE SIMULADO: ¡Bomba de riego ENCENDIDA! Aumentando humedad... ***\n")
        elif comando == "OFF":
            is_watering = False
            print("\n*** 🚰 HARDWARE SIMULADO: ¡Bomba de riego APAGADA! ***\n")
            client.publish("iot/actuadores/bomba/estado", "OFF")

client.on_message = on_message
client.loop_start()

print("Iniciando Ingestion Service (Simulador)...")
try:
    while True:
        # Simular lectura de sensores
        temp = round(random.uniform(20.0, 30.0), 2)
        hum_env = round(random.uniform(40.0, 70.0), 2)
        
        if is_watering:
            hum_soil = round(random.uniform(80.0, 95.0), 2)
        else:
            hum_soil = round(random.uniform(20.0, 60.0), 2) # A veces caerá bajo el umbral de 30%

        payload = {
            "temperatura": temp,
            "humedad_ambiental": hum_env,
            "humedad_suelo": hum_soil
        }

        print(f"Publicando telemetría: {payload}")
        client.publish("iot/sensores/telemetria", json.dumps(payload))
        time.sleep(10) # Cada 10 segundos
except KeyboardInterrupt:
    print("Deteniendo...")
    client.loop_stop()
    client.disconnect()
