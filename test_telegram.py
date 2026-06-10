import httpx
import os
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

base_url = f"https://api.telegram.org/bot{TOKEN}"
try:
    print("Sending text...")
    res = httpx.post(f"{base_url}/sendMessage", data={"chat_id": CHAT_ID, "text": "Mensaje de prueba directo por httpx"})
    print(res.status_code, res.text)
    
    print("Sending photo...")
    # Find any image in the evidences folder
    ev_dir = "storage/evidences"
    if os.path.exists(ev_dir):
        files_in_dir = os.listdir(ev_dir)
        if files_in_dir:
            img_path = os.path.join(ev_dir, files_in_dir[0])
            with open(img_path, "rb") as f:
                files = {'photo': f}
                res2 = httpx.post(f"{base_url}/sendPhoto", data={"chat_id": CHAT_ID}, files=files)
                print(res2.status_code, res2.text)
        else:
            print("No image found.")
except Exception as e:
    print("Error:", e)
