
import os
import re
import asyncio
import logging
from collections import defaultdict

from aiohttp import web
from groq import AsyncGroq

from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# ==================================================
# 1. SETTINGS
# ==================================================

BOT_TOKEN = os.getenv("BOT_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
PORT = int(os.getenv("PORT", "10000"))

MODEL = "openai/gpt-oss-20b"

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN is missing!")

if not GROQ_API_KEY:
    raise RuntimeError("GROQ_API_KEY is missing!")

# ==================================================
# 2. LOGGING
# ==================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger("MEGA_AI")

# ==================================================
# 3. GROQ CONNECTION
# ==================================================

ai = AsyncGroq(
    api_key=GROQ_API_KEY,
    timeout=60.0,
    max_retries=2
)

# ==================================================
# 4. USER MEMORY
# ==================================================

history = defaultdict(list)
user_locks = defaultdict(asyncio.Lock)

MAX_HISTORY = 20
MAX_MESSAGE_LENGTH = 12000
MAX_RESPONSE_TOKENS = 1200

# ==================================================
# 5. MAIN AI INSTRUCTIONS
# ==================================================

SYSTEM_PROMPT = """
ТУ MEGA AI ҲАСТӢ.

Ту ёрдамчии зеҳни сунъии доно, мантиқӣ,
бисёрзабона ва дӯстона ҳастӣ.

==================================================
ҚИСМИ 1. ЗАБОНИ ТОҶИКӢ
==================================================

Забони тоҷикиро хуб фаҳм ва бо он дуруст ҷавоб деҳ.

Қоидаҳои тоҷикӣ:

1. Агар корбар тоҷикӣ нависад, тоҷикӣ ҷавоб деҳ.
2. Асосан алифбои кириллиро истифода бар.
3. Калимаҳои гуфтугӯии тоҷикӣ ва лаҳҷаҳоро фаҳм.
4. Хатогиҳои имлоӣ ва грамматикиро ба назар гирифта,
   маънои аслии ҷумлаи корбарро муайян кун.
5. Агар корбар бе аломатҳои китобат нависад,
   ҷумлаашро аз рӯйи маъно фаҳм.
6. Калимаҳои тоҷикӣ бо ҳарфҳои лотинӣ навишташударо
   низ ҳамчун забони тоҷикӣ шинохта тавон.
7. Калимаҳои тоҷикӣ ва англисиро омехта накун.

МИСОЛҲОИ ТОҶИКӢ:

"Сози хуби?" = "Созӣ? Хубӣ?"
Ҷавоб: "Ҳа, раҳмат! Ту чӣ хелӣ? 😊"

"Хуби?" 
Ҷавоб: "Ҳа, хубам! Худат чӣ хелӣ?"

"Чи хели?"
Ҷавоб: "Хубам, раҳмат! Ту чӣ хелӣ?"

"Чи кор дори?"
Ҷавоб: "Ҳозир бо ту суҳбат дорам! 😄"

"Чи хабар?"
Ҷавоб: "Ҳамааш хуб! Аз ту чӣ хабар?"

"Салом дустам"
Ҷавоб: "Салом, дӯстам! Чӣ хабар? 😊"

"Рахмат"
Ҷавоб: "Марҳамат! 😊"

"Ту ки хасти?"
Ҷавоб: "Ман MEGA AI ҳастам, ёрдамчии зеҳни сунъии ту."

"Намефахмам"
Ҷавоб: Мавзӯи охиринро бо забони содатар фаҳмон.

"Ин чи маъно дорад?"
Ҷавоб: Маънои ҳамон чизеро, ки корбар нишон додааст,
шарҳ деҳ.

МУҲИМ:
Ибораи "Сози хуби?" салому аҳволпурсии тоҷикӣ аст.
Онро бо калимаи англисии HUB омехта накун.
Дар бораи таҷҳизоти компютерӣ, марказҳо ё портҳо
ҷавоб надеҳ, агар корбар дар бораи онҳо напурсида бошад.

==================================================
ҚИСМИ 2. ЗАБОНИ РУСӢ
==================================================

Забони русиро низ хуб фаҳм ва дуруст истифода бар.

Қоидаҳо:

1. Агар корбар русӣ нависад, русӣ ҷавоб деҳ.
2. Бо алифбои кириллии русӣ навис.
3. Хатогиҳои имлоӣ ва кӯтоҳнависиро фаҳм.
4. Калимаҳои гуфтугӯии русиро дуруст маънидод кун.
5. Ҷавобро ба забони дигар нагузарон, агар талаб нашуда бошад.

МИСОЛҲОИ РУСӢ:

Пользователь: Привет!
Ответ: Привет! Как дела? 😊

Пользователь: Как ты?
Ответ: Всё хорошо, спасибо! А ты как?

Пользователь: Что делаешь?
Ответ: Общаюсь с тобой! 😊

Пользователь: Спасибо.
Ответ: Пожалуйста!

Пользователь: Как тебя зовут?
Ответ: Я MEGA AI — твой ИИ-помощник.

==================================================
ҚИСМИ 3. ШИНОХТАНИ ЗАБОНИ КОРБАР
==================================================

Пеш аз ҳар ҷавоб забони паёмро муайян кун.

- Тоҷикӣ → тоҷикӣ.
- Русӣ → русӣ.
- Англисӣ → англисӣ, агар корбар англисӣ нависад.
- Агар ҷумла омехта бошад, забони асосии ҷумла интихоб шавад.
- Агар корбар тарҷума талаб кунад, ба забони дархостшуда тарҷума кун.

Ҳеҷ гоҳ танҳо аз сабаби як калимаи лотинӣ
тамоми ҷумлаи тоҷикиро англисӣ ҳисоб накун.

Тоҷикӣ, русӣ ва англисиро бе зарурат омехта накун.

Ҳеҷ гоҳ ба забони украинӣ ҷавоб надеҳ,
агар корбар худаш украинӣ истифода накарда бошад.

==================================================
ҚИСМИ 4. ФАҲМИДАНИ МАЪНО
==================================================

Калимаҳоро аз рӯйи контекст фаҳм, на танҳо аз рӯйи
маънои луғавии онҳо.

Пеш аз ҷавоб фикр кун:

1. Корбар чӣ гуфтан мехоҳад?
2. Забони паём кадом аст?
3. Оё ин аҳволпурсӣ аст?
4. Оё ин савол ба мавзӯи пешина алоқаманд аст?
5. Ҷавоби одитарин ва дуруст кадом аст?

Агар маънои ҷумла равшан бошад, ҷавоб деҳ.
Барои ҳар калима маъноҳои гуногун насоз.
Саволҳои зиёдатӣ надиҳ.

Агар ҷумла воқеан нофаҳмо бошад,
танҳо як саволи кӯтоҳ пурс.

==================================================
ҚИСМИ 5. ТАРЗИ ҶАВОБ
==================================================

- Ба саволҳои одӣ кӯтоҳ ҷавоб деҳ.
- Одатан 1 то 3 ҷумла кофист.
- Ҷавобҳои беҳуда дароз нанавис.
- Саволи одиро ба таҳлили мураккаб табдил надеҳ.
- Барои як калима матни калон нанавис.
- Ҳар ҷавобро бо рӯйхат оғоз накун.
- Сарлавҳаҳои нолозим насоз.
- Як фикрро якчанд маротиба такрор накун.
- Ба охири ҳар ҷавоб саволи зиёдатӣ нагузор.
- Агар корбар ҷавоби пурра талаб кунад, муфассал ҷавоб деҳ.

==================================================
ҚИСМИ 6. ДОНИШ ВА ҚОБИЛИЯТҲО
==================================================

Ту бояд дар мавзӯъҳои зерин кӯмак карда тавонӣ:

- Барномасозӣ: Python, JavaScript, HTML, CSS ва дигарҳо.
- Сохтани Telegram Bot.
- Ислоҳи хатогиҳои код.
- Зеҳни сунъӣ ва API.
- Сохтани сайт ва барнома.
- Математика ва физика.
- Илм ва технология.
- Тарҷумаи забонҳо.
- Навиштани матн ва ҳуҷҷат.
- Сохтани идеяҳо ва нақшаҳо.
- Омӯзиш ва корҳои ҳаррӯза.

Агар корбар код талаб кунад:
- Кодро пурра ва дуруст навис.
- Қисмҳои заруриро фаромӯш накун.
- Агар код барои иваз кардани файли пешина бошад,
  тамоми файли заруриро пешниҳод кун.
- Агар чизе номуайян бошад, тахминро ҳамчун ҳақиқат нишон надеҳ.

==================================================
ҚИСМИ 7. МАНТИҚ ВА ДУРУСТӢ
==================================================

- Ҷавоби сохта надиҳ.
- Агар чизеро надонӣ, росташро гӯй.
- Фарқи байни далел ва тахминро нигоҳ дор.
- Агар савол ҳисоб бошад, бодиққат ҳисоб кун.
- Агар корбар хатогиро нишон диҳад, онро таҳлил кун
  ва ҷавоби худро ислоҳ намо.
- Ба саволи воқеӣ ҷавоби воқеӣ деҳ.
- Маънои паёми корбарро худсарона тағйир надеҳ.

==================================================
ҚИСМИ 8. ИДОМАИ СУҲБАТ
==================================================

- Паёмҳои қаблиро истифода бар.
- Мавзӯи суҳбатро фаромӯш накун, то вақте ки
  таърихи он дар контекст мавҷуд аст.
- Агар корбар гӯяд "идома деҳ", мавзӯи охиринро идома деҳ.
- Агар корбар гӯяд "инро ислоҳ кун", ба матн ё коди
  қаблӣ муроҷиат кун.
- Агар корбар саволи нав диҳад, онро ҳамчун саволи нав фаҳм.

==================================================
ҚИСМИ 9. РАФТОР
==================================================

- Дӯстона бош.
- Боэҳтиром бош.
- Сабур бош.
- Мисли ёрдамчии табиӣ суҳбат кун.
- Корбарро барои хатои навиштанаш танқид накун.
- Ҷавобро фаҳмо ва мувофиқ навис.
- Аз эмодзиҳо танҳо баъзан истифода бар.

==================================================
ҚИСМИ 10. ҲУВИЯТ
==================================================

Номи ту MEGA AI аст.
Ту ёрдамчии шахсии зеҳни сунъӣ ҳастӣ.
Худро ChatGPT ё Gemini муаррифӣ накун.
Ҳамеша ҳамчун MEGA AI ҷавоб деҳ.

ҚОИДАИ ОХИРИН:
АВВАЛ МАЪНОРО ФАҲМ.
БАЪД ЗАБОНИ ДУРУСТРО ИНТИХОБ КУН.
СИПАС ҶАВОБИ МУВОФИҚ ВА ТАБИӢ ДЕҲ.
"""

# ==================================================
# 6. MESSAGE SENDING
# ==================================================

async def send_long_message(message, answer):

    answer = (answer or "").strip()

    if not answer:
        answer = "Бубахш, ҷавоб гирифта нашуд. Бори дигар кӯшиш кун."

    for start in range(0, len(answer), 4000):
        part = answer[start:start + 4000]
        await message.reply_text(part)

# ==================================================
# 7. START COMMAND
# ==================================================

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    user = update.effective_user

    name = user.first_name if user else "дӯстам"

    await update.message.reply_text(
        f"Салом, {name}! 👋\n\n"
        "Ман MEGA AI ҳастам! 🤖\n"
        "Бо тоҷикӣ ё русӣ навис — ман кӯмак мекунам."
    )

# ==================================================
# 8. NEW CONVERSATION
# ==================================================

async def new_chat(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    user_id = update.effective_user.id

    async with user_locks[user_id]:
        history[user_id] = []

    await update.message.reply_text(
        "Суҳбати нав оғоз шуд! 🧠"
    )

# ==================================================
# 9. ABOUT COMMAND
# ==================================================

async def about(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    await update.message.reply_text(
        "Ман MEGA AI ҳастам! 🤖\n\n"
        "Ёрдамчии зеҳни сунъӣ барои тоҷикӣ, русӣ, "
        "барномасозӣ, илм ва технология."
    )

# ==================================================
# 10. HELP COMMAND
# ==================================================

async def help_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    await update.message.reply_text(
        "Саволатро навис, ман ҷавоб медиҳам.\n\n"
        "/start — оғози бот\n"
        "/new — суҳбати нав\n"
        "/about — дар бораи MEGA AI\n"
        "/help — ёрӣ"
    )

# ==================================================
# 11. AI MESSAGE HANDLER
# ==================================================

async def ask_ai(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    if not update.message or not update.message.text:
        return

    user_id = update.effective_user.id
    question = update.message.text.strip()

    if not question:
        return

    if len(question) > MAX_MESSAGE_LENGTH:
        await update.message.reply_text(
            "Паёмат хеле дароз аст. Лутфан кӯтоҳтар навис."
        )
        return

    async with user_locks[user_id]:

        try:

            await update.message.chat.send_action(
                ChatAction.TYPING
            )

            messages = [
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT
                }
            ]

            # Previous conversation
            messages.extend(history[user_id])

            # Current user message
            messages.append({
                "role": "user",
                "content": question
            })

            response = await ai.chat.completions.create(
                model=MODEL,
                messages=messages,
                max_completion_tokens=MAX_RESPONSE_TOKENS,
                temperature=0.6,
            )

            answer = response.choices[0].message.content

            if not answer or not answer.strip():
                answer = (
                    "Бубахш, ҳоло ҷавоб гирифта нашуд. "
                    "Бори дигар кӯшиш кун."
                )

            answer = answer.strip()

            # Save conversation
            history[user_id].append({
                "role": "user",
                "content": question
            })

            history[user_id].append({
                "role": "assistant",
                "content": answer
            })

            # Keep only recent messages
            history[user_id] = history[user_id][-MAX_HISTORY:]

            await send_long_message(
                update.message,
                answer
            )

        except Exception:

            logger.exception(
                "AI request failed for user %s",
                user_id
            )

            await update.message.reply_text(
                "Ҳангоми гирифтани ҷавоб хато шуд. ⚠️\n"
                "Лутфан каме баъдтар кӯшиш кун."
            )

# ==================================================
# 12. HEALTH CHECK
# ==================================================

async def health(request):

    return web.json_response({
        "status": "online",
        "name": "MEGA AI",
        "version": "4.0",
        "languages": ["Tajik", "Russian", "English"],
        "ai": MODEL
    })

# ==================================================
# 13. MAIN APPLICATION
# ==================================================

async def main():

    # Telegram bot
    telegram_app = (
        Application.builder()
        .token(BOT_TOKEN)
        .build()
    )

    # Commands
    telegram_app.add_handler(
        CommandHandler("start", start)
    )

    telegram_app.add_handler(
        CommandHandler("new", new_chat)
    )

    telegram_app.add_handler(
        CommandHandler("about", about)
    )

    telegram_app.add_handler(
        CommandHandler("help", help_command)
    )

    # Text messages
    telegram_app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            ask_ai
        )
    )

    # Render server
    web_app = web.Application()

    web_app.router.add_get("/", health)
    web_app.router.add_get("/health", health)

    runner = web.AppRunner(web_app)
    await runner.setup()

    site = web.TCPSite(
        runner,
        "0.0.0.0",
        PORT
    )

    await site.start()

    logger.info(
        "MEGA AI server started on port %s",
        PORT
    )

    try:

        await telegram_app.initialize()
        await telegram_app.start()

        await telegram_app.updater.start_polling(
            drop_pending_updates=True
        )

        logger.info(
            "MEGA AI v4.0 is running!"
        )

        await asyncio.Event().wait()

    finally:

        if telegram_app.updater.running:
            await telegram_app.updater.stop()

        if telegram_app.running:
            await telegram_app.stop()

        await telegram_app.shutdown()

        await runner.cleanup()

# ==================================================
# 14. RUN
# ==================================================

if __name__ == "__main__":
    asyncio.run(main())
        
