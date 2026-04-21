import asyncio, aiohttp, sys, os, logging
from pathlib import Path
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core.config_manager import ConfigManager

CM = ConfigManager()
config = CM.as_dict()
log_dir = CM.get_log_dir()
os.makedirs(log_dir, exist_ok=True)
logging.basicConfig(filename=str(log_dir / "agent.log"), level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
BOT_TOKEN = CM.get("telegram_bot_token") or config.get("telegram_bot_token")
ORCH_URL = f"http://127.0.0.1:{int(config.get('orchestrator_port', 8000))}/internal"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Baba OS v1 ready. Send any message.")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    text = update.message.text
    if text.startswith("APPROVE "):
        approval_id = text.split()[1]
        async with aiohttp.ClientSession() as session:
            await session.post(f"{ORCH_URL}/approve/{approval_id}", json={"approved": True})
        await update.message.reply_text("✅ Approved")
        return
    if text.startswith("DENY "):
        approval_id = text.split()[1]
        async with aiohttp.ClientSession() as session:
            await session.post(f"{ORCH_URL}/approve/{approval_id}", json={"approved": False})
        await update.message.reply_text("❌ Denied")
        return
    async with aiohttp.ClientSession() as session:
        resp = await session.post(f"{ORCH_URL}/chat", json={"user_id": user_id, "text": text})
        data = await resp.json()
        await update.message.reply_text(data["answer"])

async def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("Telegram bot running...")
    await app.run_polling()

if __name__ == "__main__":
    asyncio.run(main())
