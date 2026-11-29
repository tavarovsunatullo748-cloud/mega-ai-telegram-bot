
import os
import logging
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

logging.basicConfig(level=logging.INFO)

TOKEN = os.environ.get("BOT_TOKEN")
PORT = int(os.environ.get("PORT", "10000"))
BASE_URL = os.environ.get("RENDER_EXTERNAL_URL")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤖 Салом! MEGA AI BOT фаъол шуд!\n"
        "Ман ҳоло дар марҳилаи сохтмон ҳастам."
    )

async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Паёми ту қабул шуд! 🤖\n"
        "Ҳоло мо ба ман зеҳни сунъӣ илова мекунем."
    )

def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN дар танзимоти сервер нест!")

    if not BASE_URL:
        raise RuntimeError("RENDER_EXTERNAL_URL ёфт нашуд!")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, chat)
    )

    app.run_webhook(
        listen="0.0.0.0",
        port=PORT,
        url_path=TOKEN,
        webhook_url=f"{BASE_URL}/{TOKEN}"
    )

if __name__ == "__main__":
    main()
  
