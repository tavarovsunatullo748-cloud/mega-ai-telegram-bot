
import os
import logging
from collections import defaultdict

from aiohttp import web
from groq import AsyncGroq
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
PORT = int(os.getenv("PORT", "10000"))

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN is missing")

if not GROQ_API_KEY:
    raise RuntimeError("GROQ_API_KEY is missing")

ai = AsyncGroq(api_key=GROQ_API_KEY)

MODEL = "openai/gpt-oss-20b"

history = defaultdict(list)

SYSTEM_PROMPT = """
Ту MEGA AI ҳастӣ, ёрдамчии зеҳни сунъии дӯстона.
Бо забони корбар ҷавоб деҳ: тоҷикӣ, русӣ ё англисӣ.
Ба саволҳо фаҳмо ва муфассал ҷавоб деҳ.
Дар барномасозӣ, илм, математика ва навиштани матн кӯмак кун.
Агар ҷавобро надонӣ, росташро гӯй.
Номи ту MEGA AI аст.
"""

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Салом! Ман MEGA AI ҳастам. 🤖\n"
        "Ҳоло метавонӣ ба ман савол диҳӣ!"
    )

async def new_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    history[update.effective_user.id] = []
    await update.message.reply_text("Суҳбати нав оғоз шуд! 🧠")

async def ask_ai(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    question = update.message.text

    await update.message.chat.send_action("typing")

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend(history[user_id][-12:])
    messages.append({"role": "user", "content": question})

    try:
        response = await ai.chat.completions.create(
            model=MODEL,
            messages=messages,
            max_completion_tokens=2000,
        )

        answer = response.choices[0].message.content

        if not answer:
            answer = "Ҷавоб гирифта нашуд. Бори дигар кӯшиш кун."

        history[user_id].append(
            {"role": "user", "content": question}
        )
        history[user_id].append(
            {"role": "assistant", "content": answer}
        )

        for i in range(0, len(answer), 4000):
            await update.message.reply_text(answer[i:i+4000])

    except Exception:
        logger.exception("AI request failed")
        await update.message.reply_text(
            "Ҳоло ҳангоми ҷавоб додан хато шуд. Баъдтар кӯшиш кун. ⚠️"
        )

async def health(request):
    return web.json_response({
        "status": "online",
        "name": "MEGA AI"
    })

async def main():
    telegram_app = (
        Application.builder()
        .token(BOT_TOKEN)
        .build()
    )

    telegram_app.add_handler(CommandHandler("start", start))
    telegram_app.add_handler(CommandHandler("new", new_chat))
    telegram_app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, ask_ai)
    )

    web_app = web.Application()
    web_app.router.add_get("/", health)
    web_app.router.add_get("/health", health)

    runner = web.AppRunner(web_app)
    await runner.setup()

    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()

    logger.info("MEGA AI web server started on port %s", PORT)

    try:
        await telegram_app.initialize()
        await telegram_app.start()
        await telegram_app.updater.start_polling(
            drop_pending_updates=True
        )

        logger.info("MEGA AI Telegram bot is running")

        import asyncio
        await asyncio.Event().wait()

    finally:
        await telegram_app.updater.stop()
        await telegram_app.stop()
        await telegram_app.shutdown()
        await runner.cleanup()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
