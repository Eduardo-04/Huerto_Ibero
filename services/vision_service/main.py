import time
import json
import paho.mqtt.client as mqtt
from dotenv import load_dotenv
import os
import cv2
import numpy as np

load_dotenv()

MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))

EVIDENCE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'storage', 'evidences')
os.makedirs(EVIDENCE_DIR, exist_ok=True)

def simulate_capture_and_analysis():
    print("Simulando captura de cámara...")
    # Crear una imagen negra simple
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    
    # Dibujar algo que parezca una "plaga" (un círculo rojo)
    cv2.circle(img, (320, 240), 50, (0, 0, 255), -1)
    # Dibujar bounding box
    cv2.rectangle(img, (260, 180), (380, 300), (0, 255, 0), 2)
    cv2.putText(img, "Anomalia Detectada: Pulgon", (250, 170), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
    
    filename = f"captura_{int(time.time())}.jpg"
    filepath = os.path.join(EVIDENCE_DIR, filename)
    cv2.imwrite(filepath, img)
    print(f"Imagen guardada en {filepath}")
    
    return {
        "plaga_detectada": True,
        "tipo": "Pulgon",
        "confianza": 0.85,
        "imagen_path": filepath
    }

def on_connect(client, userdata, flags, rc):
    print("Vision Service conectado a MQTT Broker!")
    client.subscribe("iot/solicitud/captura")

def on_message(client, userdata, msg):
    print(f"Solicitud recibida en {msg.topic}")
    if msg.topic == "iot/solicitud/captura":
        resultado = simulate_capture_and_analysis()
        if resultado["plaga_detectada"]:
            client.publish("iot/vision/alerta", json.dumps(resultado))
            print(f"Alerta visual publicada: {resultado}")

client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message

client.connect(MQTT_BROKER, MQTT_PORT, 60)

print("Iniciando Vision Service...")
try:
    client.loop_forever()
except KeyboardInterrupt:
    print("Deteniendo...")
    client.disconnect()
