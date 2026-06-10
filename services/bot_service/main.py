import os
import sys
import json
import asyncio
import threading
import httpx
from dotenv import load_dotenv
import paho.mqtt.client as mqtt
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from database.db_helper import DatabaseHelper

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))

db = DatabaseHelper()
app = None
mqtt_client = None

# --- Funciones del Bot ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        ["/estado", "/captura"],
        ["/regar", "/resumen"]
    ]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text(
        "¡Hola! Soy HuertoIbero bot. Usa los botones abajo para ver los sensores o revisar las plantas.",
        reply_markup=reply_markup
    )

async def estado(update: Update, context: ContextTypes.DEFAULT_TYPE):
    print(f"=========================================")
    print(f"TU TELEGRAM_CHAT_ID ES: {update.message.chat_id}")
    print(f"=========================================")
    
    latest = db.get_latest_telemetry()
    if latest:
        msg = f"🌿 *Estado actual:*\n🌡 Temperatura: {latest.temperature}°C\n💧 Humedad Amb: {latest.humidity_env}%\n🌱 Humedad Suelo: {latest.humidity_soil}%"
    else:
        msg = "No hay datos recientes."
    await update.message.reply_text(msg, parse_mode='Markdown')

async def captura(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Solicitando captura a la cámara...")
    mqtt_client.publish("iot/solicitud/captura", "trigger")

async def regar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🚰 Enviando orden para encender la bomba de riego...")
    mqtt_client.publish("iot/actuadores/bomba", "ON")

async def resumen(update: Update, context: ContextTypes.DEFAULT_TYPE):
    summary = db.get_summary()
    await update.message.reply_text(summary, parse_mode='Markdown')
    
    graph_path = db.generate_history_graph()
    if graph_path and os.path.exists(graph_path):
        with open(graph_path, 'rb') as f:
            await update.message.reply_photo(photo=f)

# --- Funciones MQTT ---
def on_connect(client, userdata, flags, rc):
    print("Bot Service conectado a MQTT Broker!")
    client.subscribe("iot/alerta/notificar")
    client.subscribe("iot/alerta/notificar_visual")

def on_message(client, userdata, msg):
    if not TOKEN or not CHAT_ID:
        print(f"[SIMULADO TELEGRAM] Mensaje en {msg.topic}: {msg.payload.decode()}")
        return
    
    # Send message to telegram via synchronous HTTP request
    try:
        base_url = f"https://api.telegram.org/bot{TOKEN}"
        
        if msg.topic == "iot/alerta/notificar":
            alert_msg = msg.payload.decode()
            httpx.post(f"{base_url}/sendMessage", data={"chat_id": CHAT_ID, "text": alert_msg})
            
        elif msg.topic == "iot/alerta/notificar_visual":
            payload = json.loads(msg.payload.decode())
            # Enviar mensaje de texto
            res_text = httpx.post(f"{base_url}/sendMessage", data={"chat_id": CHAT_ID, "text": payload["mensaje"]})
            print(f"Telegram text response: {res_text.status_code} - {res_text.text}")
            
            # Enviar foto si existe
            if payload.get("imagen_path") and os.path.exists(payload["imagen_path"]):
                with open(payload["imagen_path"], 'rb') as f:
                    files = {'photo': f}
                    res_photo = httpx.post(f"{base_url}/sendPhoto", data={"chat_id": CHAT_ID}, files=files)
                    print(f"Telegram photo response: {res_photo.status_code} - {res_photo.text}")
    except Exception as e:
        print(f"Error al enviar notificación a Telegram: {e}")

def mqtt_thread():
    global mqtt_client
    mqtt_client = mqtt.Client()
    mqtt_client.on_connect = on_connect
    mqtt_client.on_message = on_message
    mqtt_client.connect(MQTT_BROKER, MQTT_PORT, 60)
    mqtt_client.loop_forever()

if __name__ == '__main__':
    print("Iniciando Bot Service...")
    
    # Iniciar MQTT en hilo separado
    t = threading.Thread(target=mqtt_thread, daemon=True)
    t.start()
    
    if not TOKEN:
        print("ADVERTENCIA: TELEGRAM_BOT_TOKEN no configurado. El bot funcionará en modo simulado solo por consola para notificaciones push.")
        # Mantener el script vivo si no hay token (solo escucha MQTT)
        while True:
            pass
    else:
        app = ApplicationBuilder().token(TOKEN).build()
        app.add_handler(CommandHandler("start", start))
        app.add_handler(CommandHandler("estado", estado))
        app.add_handler(CommandHandler("captura", captura))
        app.add_handler(CommandHandler("regar", regar))
        app.add_handler(CommandHandler("resumen", resumen))
        
        print("Bot de Telegram en ejecución...")
        app.run_polling()
