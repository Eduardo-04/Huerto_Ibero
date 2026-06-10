import httpx
import os
from dotenv import load_dotenv
load_dotenv()
res = httpx.get(f"https://api.telegram.org/bot{os.getenv('TELEGRAM_BOT_TOKEN')}/getUpdates")
print(res.json())
