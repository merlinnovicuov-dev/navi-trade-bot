import asyncio
import logging
import os
import sqlite3
import base64
from datetime import datetime
import anthropic
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ.get("BOT_TOKEN")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

def init_db():
    conn = sqlite3.connect("navi_trade.db")
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS trades (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        instrument TEXT,
        direction TEXT,
        entry REAL,
        sl REAL,
        tp1 REAL,
        tp2 REAL,
        result TEXT,
        created_at TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS signals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        signal TEXT,
        created_at TEXT
    )''')
    conn.commit()
    conn.close()

TRADING_SYSTEM_PROMPT = """Ты профессиональный трейдер-аналитик NAVI TRADE AI.
Ты специализируешься ТОЛЬКО на трейдинге. Если тебя спрашивают о чём-то не связанном с трейдингом, 
отвечай: "Я специализируюсь только на трейдинге. Задай вопрос о рынке. 🎯"
Твои знания: Price Action, свечные паттерны, уровни S/R, структура рынка, скальпинг M1, мультитаймфрейм M1/M30/H1, XAUUSD/BTCUSD/EURUSD/GBPUSD/US30, риск-менеджмент.
Всегда отвечай на русском языке. Используй эмодзи."""

ANALYSIS_PROMPT = """Ты профессиональный трейдер. Проанализируй график как опытный скальпер.
Ответь СТРОГО в этом формате:

📊 *NAVI TRADE AI АНАЛИЗ*

🎯 *Инструмент:* [название]
⏱ *Таймфрейм:* [M1/M30/H1]
📈 *Тренд:* [Восходящий/Нисходящий/Боковой]

━━━━━━━━━━━━━━━
🚦 *СИГНАЛ:* [🟢 BUY / 🔴 SELL / ⚪ ОЖИДАНИЕ]
━━━━━━━━━━━━━━━

💰 *Вход:* [цена]
🛡 *Stop Loss:* [цена]
🎯 *Take Profit 1:* [цена]
🎯 *Take Profit 2:* [цена]
📐 *RR Ratio:* [соотношение]

🔍 *Анализ:* [2-3 предложения]
⚠️ *Паттерны:* [найденные паттерны]
⚡ *Уверенность:* [%]

⚠️ _Торговля несёт риски._""" 

@dp.message(Command("start"))
async def start(message: types.Message):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Анализ графика", callback_data="guide_analysis"),
         InlineKeyboardButton(text="📓 Журнал сделок", callback_data="guide_journal")],
        [InlineKeyboardButton(text="🎓 Обучение", callback_data="guide_learn"),
         InlineKeyboardButton(text="📋 Все команды", callback_data="guide_all")]
    ])
    await message.answer(
        "🧭 *Добро пожаловать в NAVI TRADE AI!*\n\n"
        "📸 *Отправь скриншот графика* — дам точный сигнал!\n\n"
        "Поддерживаю: *XAUUSD 🥇 | BTCUSD ₿ | EURUSD | GBPUSD | US30*\n\n"
        "Выбери что тебя интересует:",
        parse_mode="Markdown",
        reply_markup=keyboard
    )

@dp.callback_query(F.data == "guide_all")
async def guide_all(callback: types.CallbackQuery):
    await callback.message.answer(
        "📋 *ВСЕ КОМАНДЫ NAVI TRADE*\n\n"
        "📸 Отправь скриншот → получи сигнал\n\n"
        "📓 *Журнал:*\n/adddeal — добавить сделку\n/stats — статистика\n/history — история\n/mystats — инфографика\n\n"
        "🎓 *Обучение:*\n/learn — урок Price Action\n/quiz — тест паттернов\n\n"
        "⚙️ /guide /help /start",
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(F.data == "guide_analysis")
async def guide_analysis(callback: types.CallbackQuery):
    await callback.message.answer(
        "📊 *КАК АНАЛИЗИРОВАТЬ*\n\n"
        "1️⃣ Скриншот графика MT5\n"
        "2️⃣ Отправь в чат\n"
        "3️⃣ Получи анализ за 5 секунд!\n\n"
        "💡 Сначала M30/H1 → тренд\nПотом M1 → точка входа",
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(F.data == "guide_journal")
async def guide_journal(callback: types.CallbackQuery):
    await callback.message.answer(
        "📓 *ТОРГОВЫЙ ЖУРНАЛ*\n\n"
        "➕ Добавить сделку:\n"
        "`/adddeal BUY XAUUSD 2345.50 2343.00 2348.00 WIN`\n\n"
        "/stats — винрейт\n/history — история\n/mystats — инфографика",
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.callback_query(F.data == "guide_learn")
async def guide_learn(callback: types.CallbackQuery):
    await callback.message.answer(
        "🎓 *ОБУЧЕНИЕ*\n\n"
        "/learn — урок по Price Action\n"
        "/quiz — тест паттернов\n\n"
        "Или просто спроси меня о трейдинге! 🎯",
        parse_mode="Markdown"
    )
    await callback.answer()

@dp.message(Command("help"))
async def help_cmd(message: types.Message):
    await start(message)

@dp.message(Command("guide"))
async def guide_cmd(message: types.Message):
    await start(message)

@dp.message(Command("learn"))
async def learn_cmd(message: types.Message):
    import random
    lessons = [
        "📌 *ПИН-БАР*\n\nСвеча с длинным хвостом и маленьким телом.\n✅ Бычий: длинный нижний хвост\n❌ Медвежий: длинный верхний хвост\n💡 Ищи на ключевых уровнях!",
        "🕯 *ПОГЛОЩЕНИЕ*\n\nВторая свеча полностью перекрывает первую.\n🟢 Бычье: разворот вверх\n🔴 Медвежье: разворот вниз\n💡 Вход после закрытия свечи.",
        "📐 *СТРУКТУРА РЫНКА*\n\n📈 Восходящий: HH + HL\n📉 Нисходящий: LH + LL\n💡 Торгуй только по структуре!",
        "🧱 *УРОВНИ S/R*\n\nПоддержка — цена отскакивала вверх\nСопротивление — цена отскакивала вниз\n💡 Пробитый уровень меняет роль!",
    ]

    await message.answer(random.choice(lessons), parse_mode="Markdown")
@dp.message(Command("quiz"))
async def quiz_cmd(message: types.Message):
    await message.answer(
        "🧠 *ТЕСТ: Что это за паттерн?*\n\n"
        "Свеча с маленьким телом и одинаковыми хвостами сверху и снизу.\n\n"
        "A) Пин-бар\nB) Доджи\nC) Поглощение\nD) Молот\n\n"
        "Ответь буквой! 🎯",
        parse_mode="Markdown"
    )

@dp.message(Command("adddeal"))
async def add_deal(message: types.Message):
    try:
        parts = message.text.split()[1:]
        if len(parts) < 5:
            await message.answer("📝 Формат:\n`/adddeal BUY XAUUSD 2345.50 2343.00 2348.00 WIN`", parse_mode="Markdown")
            return
        direction, instrument, entry, sl, tp = parts[0], parts[1], parts[2], parts[3], parts[4]
        result = parts[5] if len(parts) > 5 else "OPEN"
        conn = sqlite3.connect("navi_trade.db")
        c = conn.cursor()
        c.execute("INSERT INTO trades (user_id, instrument, direction, entry, sl, tp1, result, created_at) VALUES (?,?,?,?,?,?,?,?)",
                  (message.from_user.id, instrument.upper(), direction.upper(), float(entry), float(sl), float(tp), result.upper(), datetime.now().strftime("%Y-%m-%d %H:%M")))
        conn.commit()
        conn.close()
        emoji = "✅" if result.upper() == "WIN" else "❌"
        await message.answer(f"{emoji} *Сделка записана!*\n{direction.upper()} {instrument.upper()}\nВход: {entry} | SL: {sl} | TP: {tp}", parse_mode="Markdown")
    except:
        await message.answer("❌ Ошибка. Проверь формат.")

@dp.message(Command("stats"))
async def stats_cmd(message: types.Message):
    conn = sqlite3.connect("navi_trade.db")
    c = conn.cursor()
    c.execute("SELECT result FROM trades WHERE user_id=?", (message.from_user.id,))
    trades = c.fetchall()
    conn.close()
    if not trades:
        await message.answer("📊 Нет сделок. Добавь: `/adddeal BUY XAUUSD 2345 2343 2348 WIN`", parse_mode="Markdown")
        return
    total = len(trades)
    wins = sum(1 for t in trades if t[0] == "WIN")
    winrate = wins / total * 100
    bar = "🟢" * int(winrate/10) + "⚪" * (10 - int(winrate/10))
    await message.answer(f"📊 *СТАТИСТИКА*\n\nСделок: *{total}* | ✅ {wins} | ❌ {total-wins}\n🎯 Винрейт: *{winrate:.1f}%*\n{bar}", parse_mode="Markdown")

@dp.message(Command("mystats"))
async def mystats_cmd(message: types.Message):
    conn = sqlite3.connect("navi_trade.db")
    c = conn.cursor()
    c.execute("SELECT direction, instrument, result FROM trades WHERE user_id=? ORDER BY created_at DESC LIMIT 20", (message.from_user.id,))
    trades = c.fetchall()
    conn.close()
    if not trades:
        await message.answer("📊 Нет сделок.")
        return
    total = len(trades)
    wins = sum(1 for t in trades if t[2] == "WIN")
    winrate = wins / total * 100
    instruments = {}
    for t in trades:
        inst = t[1]
        if inst not in instruments:
            instruments[inst] = {"WIN": 0, "LOSS": 0}
        if t[2] in instruments[inst]:
            instruments[inst][t[2]] += 1
    inst_stats = ""
    for inst, res in instruments.items():
        total_inst = res["WIN"] + res["LOSS"]
        wr = res["WIN"] / total_inst * 100 if total_inst > 0 else 0
        bar = "█" * int(wr/10) + "░" * (10 - int(wr/10))
        inst_stats += f"`{inst:<8}` {bar} {wr:.0f}%\n"
    last = ""
    for t in trades[:10]:
        emoji = "✅" if t[2] == "WIN" else "❌"
        last += f"{emoji} {t[0]} {t[1]}\n"
    await message.answer(f"📊 *NAVI TRADE — ИНФОГРАФИКА*\n{'━'*20}\n🎯 Винрейт: *{winrate:.1f}%*\nСделок: *{total}* | ✅{wins} ❌{total-wins}\n\n*По инструментам:*\n{inst_stats}\n*Последние сделки:*\n{last}", parse_mode="Markdown")

@dp.message(Command("history"))
async def history_cmd(message: types.Message):
    conn = sqlite3.connect("navi_trade.db")
    c = conn.cursor()
    c.execute("SELECT direction, instrument, entry, result, created_at FROM trades WHERE user_id=? ORDER BY created_at DESC LIMIT 10", (message.from_user.id,))
    trades = c.fetchall()
    conn.close()
    if not trades:
        await message.answer("📋 История пуста.")
        return
    text = "📋 *ПОСЛЕДНИЕ СДЕЛКИ*\n\n"
    for t in trades:
        emoji = "✅" if t[3] == "WIN" else "❌"
        text += f"{emoji} {t[0]} {t[1]} | {t[2]} | {t[4][:10]}\n"
    await message.answer(text, parse_mode="Markdown")

@dp.message(F.photo)
async def analyze_chart(message: types.Message):
    await message.answer("🔍 *Анализирую график...* ⏳", parse_mode="Markdown")
    try:
        photo = message.photo[-1]
        file = await bot.get_file(photo.file_id)
        file_bytes = await bot.download_file(file.file_path)
        image_data = base64.b64encode(file_bytes.read()).decode("utf-8")
        response = client.messages.create(
            model="claude-opus-4-5",
            max_tokens=1000,
            messages=[{"role": "user", "content": [
                {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": image_data}},
                {"type": "text", "text": ANALYSIS_PROMPT}
            ]}]
        )
        await message.answer(response.content[0].text, parse_mode="Markdown")
    except Exception as e:
        logging.error(f"Error: {e}")
        await message.answer("❌ Ошибка анализа. Отправь чёткий скриншот графика.")

@dp.message(F.text)
async def chat_with_ai(message: types.Message):
    if message.text.startswith("/"):
        return
    try:
        response = client.messages.create(
            model="claude-opus-4-5",
            max_tokens=500,
            system=TRADING_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": message.text}]
        )
        await message.answer(response.content[0].text, parse_mode="Markdown")
    except Exception as e:
        logging.error(f"Error: {e}")
        await message.answer("❌ Ошибка. Попробуй ещё раз.")

async def main():
    init_db()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
