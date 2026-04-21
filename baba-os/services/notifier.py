import aiohttp
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core.config_manager import ConfigManager

CM = ConfigManager()
config = CM.as_dict()
BOT_TOKEN = CM.get("telegram_bot_token") or config.get("telegram_bot_token")
CHAT_ID = CM.get("telegram_chat_id") or config.get("telegram_chat_id")

async def notify(user_id: str, message: str):
    # For Telegram, use bot API
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    async with aiohttp.ClientSession() as session:
        await session.post(url, json={"chat_id": user_id, "text": message})
