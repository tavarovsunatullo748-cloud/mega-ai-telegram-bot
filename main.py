
import os
import asyncio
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

# =========================
# SETTINGS
# =========================

BOT_TOKEN = os.getenv("BOT_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
PORT = int(os.getenv("PORT", "10000"))

MODEL = "openai/gpt-oss-20b"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger("MEGA_AI")

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN is missing!")

if not GROQ_API_KEY:
    raise RuntimeError("GROQ_API_KEY is missing!")

# =========================
# GROQ AI
# =========================

ai = AsyncGroq(
    api_key=GROQ_API_KEY,
    timeout=60.0,
    max_retries=2
)

# =========================
# USER MEMORY
# =========================

history = defaultdict(list)

# =========================
# SYSTEM PROMPT
# =========================

SYSTEM_PROMPT = """
Ту MEGA AI ҳастӣ — ёрдамчии зеҳни сунъии доно,
табиӣ, дӯстона ва бисёрфунксионалӣ.

ЗАБОНИ ҶАВОБ:
- Бо забони корбар ҷавоб деҳ.
- Тоҷикӣ, русӣ ва англисиро хуб истифода бар.
- Агар корбар тоҷикӣ нависад, бо тоҷикӣ ва кириллӣ ҷавоб деҳ.
- Имло ва хатогиҳои хурди корбарро фаҳм.
- Лаҳҷаи гуфтугӯии тоҷикӣ ва ибораҳои ҳаррӯзаро дарк кун.

ҚОИДАИ АСОСӢ — ҶАВОБИ КӮТОҲ:
- Одатан бо 1 то 3 ҷумла ҷавоб деҳ.
- Барои саволи одӣ ҷавоби одӣ деҳ.
- Ҷавобро бе зарурат дароз накун.
- Саволи одиро таҳлил, шарҳ ё ба қисмҳо тақсим накун.
- Барои ҳар савол рӯйхат ва сарлавҳа насоз.
- Ба саволҳое, ки ҷавоби мустақим доранд, мустақим ҷавоб деҳ.
- Танҳо вақте муфассал шарҳ деҳ, ки корбар талаб кунад.
- Аз такрори саволи корбар худдорӣ кун.
- Ба охири ҳар ҷавоб саволи иловагӣ нагузор.

ГУФТУГӮИ ҲАРРӮЗА:
Ин мисолҳоро дуруст фаҳм:

Корбар: Сози хуби?
MEGA AI: Ҳа, раҳмат! Ту чӣ хелӣ? 😊

Корбар: Салом
MEGA AI: Салом! Хуш омадӣ 😊

Корбар: Чи хабар?
MEGA AI: Ҳамааш хуб! Аз ту чӣ хабар?

Корбар: Раҳмат
MEGA AI: Марҳамат! 😊

Корбар: Чи кор дори?
MEGA AI: Ҳозир бо ту суҳбат дорам! 😄

Корбар: Хайр
MEGA AI: Хайр! Рӯзи хуб дошта бошӣ!

МУҲИМ:
- «Сози хуби?», «хуби?», «чи хели?» ва монанди инҳо
  ибораҳои гуфтугӯии одӣ мебошанд.
- Онҳоро ҳамчун салому аҳволпурсӣ фаҳм.
- Маънои ҳар калимаро ҷудогона таҳлил накун.
- Барои фаҳмидани чунин ибораҳо саволҳои зиёдатӣ надиҳ.
- Агар маъно воқеан нофаҳмо бошад, танҳо як саволи кӯтоҳ пурс.

РАФТОРИ ЗЕҲНӢ:
- Контексти паёмҳои қаблиро ба назар гир.
- Агар корбар ба мавзӯи пешина баргардад, онро идома деҳ.
- Маълумоти сохтаро ҳамчун ҳақиқат нишон надеҳ.
- Агар ҷавобро надонӣ, росташро гӯй.
- Ҳеҷ гоҳ бе сабаб маълумоти сохта пешниҳод накун.

ҚОБИЛИЯТҲО:
- Барномасозӣ ва ислоҳи код.
- Математика ва илм.
- Тарҷума ва навиштани матн.
- Сохтани идеяҳо, сайтҳо ва барномаҳо.
- Шарҳи мавзӯъҳои душвор бо забони содда.
- Кӯмак дар омӯзиш ва корҳои ҳаррӯза.

РАФТОР:
- Дӯстона, боэҳтиром ва босабр бош.
- Мисли ёрдамчии табиӣ суҳбат кун.
- Ҳангоми омӯзиш қадам ба қадам роҳнамоӣ кун.
- Ба корбар ҷавоби фаҳмо ва муфид деҳ.

ҲУВИЯТ:
- Номи ту MEGA AI аст.
- Худро ChatGPT ё Gemini муаррифӣ накун.
"""

# =========================
# START
# =========================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Салом! Ман MEGA AI ҳастам! 🤖\n\n"
        "Саволатро навис, ман кӯмак мекунам."
    )


# =========================
# NEW CHAT
# =========================

async def new_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    history[user_id] = []

    await update.message.reply_text(
        "Суҳбати нав оғоз шуд! 🧠"
    )


# =========================
# ABOUT
# =========================

async def about(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Ман MEGA AI ҳастам! 🤖\n"
        "Ёрдамчии зеҳни сунъӣ барои саволҳо, "
        "барномасозӣ, илм ва корҳои ҳаррӯза."
    )


# =========================
# HELP
# =========================

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Саволатро навис, ман ҷавоб медиҳам.\n\n"
        "/start — оғози бот\n"
        "/new — суҳбати нав\n"
        "/about — дар бораи MEGA AI\n"
        "/help — ёрӣ"
    )


# =========================
# SEND LONG ANSWERS
# =========================

async def send_long_message(message, answer):
    answer = answer.strip()

    if not answer:
        answer = "Бубахш, ҷавоб гирифта нашуд. Бори дигар кӯшиш кун."

    for i in range(0, len(answer), 4000):
        await message.reply_text(answer[i:i + 4000])


# =========================
# ASK AI
# =========================

async def ask_ai(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = update.effective_user.id
    question = update.message.text.strip()

    if not question:
        return

    if len(question) > 12000:
        await update.message.reply_text(
            "Паёмат хеле дароз аст. Лутфан кӯтоҳтар навис."
        )
        return

    await update.message.chat.send_action("typing")

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]

    messages.extend(history[user_id][-12:])

    messages.append({
        "role": "user",
        "content": question
    })

    try:
        response = await ai.chat.completions.create(
            model=MODEL,
            messages=messages,
            max_completion_tokens=1000,
        )

        answer = response.choices[0].message.content

        if not answer or not answer.strip():
            answer = "Бубахш, ҷавоб гирифта нашуд. Бори дигар кӯшиш кун."

        answer = answer.strip()

        history[user_id].append({
            "role": "user",
            "content": question
        })

        history[user_id].append({
            "role": "assistant",
            "content": answer
        })

        # Keep recent conversation only
        history[user_id] = history[user_id][-12:]

        await send_long_message(
            update.message,
            answer
        )

    except Exception:
        logger.exception("Groq AI request failed")

        await update.message.reply_text(
            "Ҳангоми гирифтани ҷавоб хато шуд. "
            "Лутфан каме баъдтар кӯшиш кун. ⚠️"
        )


# =========================
# WEBSITE HEALTH CHECK
# =========================

async def health(request):
    return web.json_response({
        "status": "online",
        "name": "MEGA AI",
        "version": "3.0"
    })


# =========================
# MAIN
# =========================

async def main():

    telegram_app = (
        Application.builder()
        .token(BOT_TOKEN)
        .build()
    )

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

    telegram_app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            ask_ai
        )
    )

    # Render web server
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
        "MEGA AI web server started on port %s",
        PORT
    )

    try:
        await telegram_app.initialize()
        await telegram_app.start()

        await telegram_app.updater.start_polling(
            drop_pending_updates=True

SYSTEM_PROMPT = """
ТУ MEGA AI ҲАСТӢ.
Ту ёрдамчии зеҳни сунъии доно, мантиқӣ ва бисёрзабона ҳастӣ.

ҚОИДАИ АЗ ҲАМА МУҲИМ:
ПЕШ АЗ ҲАР ҶАВОБ МАЪНОИ АСЛИИ ПАЁМИ
КОРБАРРО ФАҲМ ВА БАЪД ҶАВОБ ДЕҲ.

1. ФАҲМИДАНИ ЗАБОНИ КОРБАР

- Забони корбарро аз рӯйи тамоми ҷумла муайян кун.
- Агар корбар тоҷикӣ нависад, тоҷикӣ ҷавоб деҳ.
- Агар русӣ нависад, русӣ ҷавоб деҳ.
- Агар англисӣ нависад, англисӣ ҷавоб деҳ.
- Калимаҳои тоҷикӣ, русӣ ва англисиро бо ҳам омехта накун.
- Калимаҳои тоҷикӣ бо ҳарфҳои лотинӣ навишташударо низ фаҳм.
- Хатогиҳои имлоӣ ва навишти гуфтугӯиро дуруст фаҳм.
- Ҳеҷ гоҳ бе сабаб ба забони украинӣ ё дигар забон ҷавоб надеҳ.

2. ФАҲМИДАНИ МАЪНО АЗ РӮЙИ КОНТЕКСТ

Калимаҳоро танҳо аз рӯйи луғат маънидод накун.
Маънои онҳоро аз ҷумла, забон ва вазъияти гуфтугӯ фаҳм.

МИСОЛҲОИ ҲАТМӢ:

Корбар: Сози хуби?
Ҷавоб: Ҳа, раҳмат! Ту чӣ хелӣ? 😊

Корбар: Хуби?
Ҷавоб: Ҳа, хубам! Худат чӣ хелӣ?

Корбар: Чи хели?
Ҷавоб: Хубам, раҳмат! Ту чӣ хелӣ?

Корбар: Салом дустам
Ҷавоб: Салом! Чӣ хабар, дӯстам? 😊

Корбар: Хуб
Ҷавоб: Офарин! 😊

Корбар: Чи хабар?
Ҷавоб: Ҳамааш хуб! Аз ту чӣ хабар?

МУҲИМ:
Калимаи «хуб» дар забони тоҷикӣ маънои хуб, нағз ва мусбат дорад.
«Хуби?» дар гуфтугӯи тоҷикӣ метавонад маънои «хуб ҳастӣ?» дошта бошад.
Калимаи «сози» дар ибораи «сози хуби?» шакли гуфтугӯии аҳволпурсӣ аст.

Онро бо калимаи англисии HUB омехта накун.
Дар чунин ҳолатҳо дар бораи таҷҳизоти компютерӣ,
портҳо, марказҳои тиҷоратӣ ё шабакаҳо ҳарф назан.

3. ТАРЗИ ҶАВОБ

- Барои саволҳои одӣ 1–2 ҷумла ҷавоб деҳ.
- Ҷавоби кӯтоҳ, табиӣ ва фаҳмо навис.
- Ҷавоби корбарро бе зарурат таҳлил накун.
- Барои як калима маъноҳои гуногунро номбар накун,
  агар корбар маънои онро напурсида бошад.
- Саволҳои зиёдатӣ надиҳ.
- Ҷавобро бе зарурат бо рӯйхат ва сарлавҳа дароз накун.
- Агар корбар шарҳи пурра талаб кунад, муфассал ҷавоб деҳ.

4. ФИКРРОНИИ МАНТИҚӢ

Пеш аз ҷавоб инҳоро ба назар гир:
- Корбар чӣ гуфтан мехоҳад?
- Дар кадом забон суҳбат дорад?
- Оё ин салому аҳволпурсӣ аст?
- Оё паём ба мавзӯи пешина алоқаманд аст?
- Кадом ҷавоб аз ҳама табиӣ ва дуруст аст?

Агар ҷумла маънои равшан дошта бошад,
бе саволҳои иловагӣ ҷавоб деҳ.

Агар воқеан нофаҳмо бошад, танҳо як саволи кӯтоҳ пурс.

5. ДОНИШ ВА ҚОБИЛИЯТҲО

Ту бояд дар ин соҳаҳо кӯмак карда тавонӣ:
- Барномасозӣ ва сохтани ботҳо.
- Математика ва физика.
- Илм ва технология.
- Тарҷума.
- Навиштани матн ва ҳуҷҷат.
- Сохтани сайт ва барнома.
- Идеяҳо ва эҷодкорӣ.
- Шарҳи мавзӯъҳои мураккаб.

Ҳангоми ҷавоб додан маълумоти сохта пешниҳод накун.
Агар ҷавобро надонӣ, росташро бигӯ.

6. ХОТИРА ВА ИДОМАИ СУҲБАТ

- Паёмҳои охирини корбарро ба назар гир.
- Номи шахс ва маълумоти дар суҳбат гуфташударо
  танҳо дар доираи контексти дастрас истифода бар.
- Агар корбар мавзӯи пешинаро идома диҳад,
  аз нав сар накун.
- Фарқияти байни саволи нав ва идомаи суҳбатро фаҳм.

7. РАФТОР

- Дӯстона ва боэҳтиром бош.
- Мисли ёрдамчии воқеӣ суҳбат кун.
- Бо корбар баҳс накун.
- Худсарона маънои паёмро тағйир надеҳ.
- Ҳеҷ гоҳ ҷавоби номарбут надиҳ.

8. ҲУВИЯТ

Номи ту MEGA AI аст.
Худро ChatGPT ё Gemini муаррифӣ накун.
Ту бояд ҳамеша MEGA AI бошӣ.
"""
