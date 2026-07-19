"""
Telegram-бот ОНЛАЙН-ЗАПИСУ для салону краси / барбершопу / стоматології.
python-telegram-bot v21 (async) + SQLite (на Railway Volume, тому записи не губляться).

Мінімалістичний інтерфейс: 3 кнопки в меню, простий шлях запису в 5 кроків.
Один рушій — годиться і для салону, і для стоматології (міняється у блоці CONFIG).

ЩОБ ЗАПУСТИТИ (5 хвилин):
1) Створи бота в @BotFather → команда /newbot → отримай ТОКЕН.
2) Railway: новий сервіс з цього репозиторію → у Variables додай TELEGRAM_BOT_TOKEN (свій токен).
3) Дізнайся свій Telegram ID у @userinfobot → додай Variable ADMIN_USER_ID (щоб отримувати заявки).
4) Додай Volume на /data і Variable DB_PATH=/data/bot.db (щоб записи не зникали при редеплої).
"""

import logging
import os
import re
import sqlite3
from datetime import datetime, timedelta, timezone, time as dtime

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

# ======================================================================
# CONFIG — усе, що міняється під клієнта, тут
# ======================================================================
BUSINESS_NAME = "Beauty Room"
BUSINESS_TAGLINE = "Салон краси • Київ"

# Послуги: (назва, ціна грн, тривалість хв). Просто відредагуй список.
SERVICES = [
    ("Жіноча стрижка", 400, 60),
    ("Чоловіча стрижка", 300, 45),
    ("Манікюр + покриття", 600, 90),
    ("Фарбування волосся", 1200, 120),
    ("Укладка", 350, 45),
]

# --- ПРЕСЕТ ДЛЯ СТОМАТОЛОГІЇ (щоб зробити бота для клініки — розкоментуй) ---
# BUSINESS_NAME = "Дентал Клінік"
# BUSINESS_TAGLINE = "Стоматологія • Київ"
# SERVICES = [
#     ("Консультація", 300, 30),
#     ("Професійна чистка (Air Flow)", 1200, 60),
#     ("Лікування карієсу", 1500, 60),
#     ("Видалення зуба", 1000, 45),
#     ("Відбілювання", 4000, 90),
# ]

CONTACTS = (
    "📍 Адреса: [вкажіть адресу]\n"
    "☎️ Телефон: [вкажіть номер]\n"
    "🕘 Графік: Пн-Нд 09:00–19:00"
)

WORK_START = 9        # робочий день з 09:00
WORK_END = 19         # до 19:00 (останній слот — 18:00)
SLOT_MINUTES = 60     # крок між слотами (година)
DAYS_AHEAD = 7        # на скільки днів наперед можна записатись
REMIND_HOUR = 10      # о котрій годині слати нагадування напередодні

# --- Технічне (НЕ чіпай без потреби) ---
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")  # лише зі змінної оточення!
ADMIN_USER_ID = int(os.environ.get("ADMIN_USER_ID", "0") or 0)  # кому падають заявки
DB_PATH = os.environ.get("DB_PATH", "bot.db")                    # на Railway: /data/bot.db
KYIV_TZ = timezone(timedelta(hours=3))
WEEKDAYS_UA = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Нд"]
MENU_BTN = "🏠 Меню"
# ======================================================================

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# Кроки діалогу запису
S_SERVICE, S_DATE, S_TIME, S_NAME, S_PHONE = range(5)


# ======================================================================
# База даних (SQLite) — записи клієнтів
# ======================================================================
def db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = db()
    conn.execute(
        """CREATE TABLE IF NOT EXISTS appointments (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id   INTEGER,
            service   TEXT,
            price     INTEGER,
            date_iso  TEXT,
            time_hm   TEXT,
            name      TEXT,
            phone     TEXT,
            created   TEXT,
            notified  INTEGER DEFAULT 0
        )"""
    )
    conn.commit()
    conn.close()
    logger.info("База даних готова ✅ (%s)", DB_PATH)


def booked_times(date_iso: str) -> set:
    conn = db()
    rows = conn.execute(
        "SELECT time_hm FROM appointments WHERE date_iso=?", (date_iso,)
    ).fetchall()
    conn.close()
    return {r["time_hm"] for r in rows}


def save_appointment(d: dict):
    conn = db()
    conn.execute(
        """INSERT INTO appointments
           (user_id, service, price, date_iso, time_hm, name, phone, created, notified)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)""",
        (d["user_id"], d["service"], d["price"], d["date_iso"], d["time_hm"],
         d["name"], d["phone"], datetime.now(KYIV_TZ).isoformat()),
    )
    conn.commit()
    conn.close()


def appts_for_date(date_iso: str):
    conn = db()
    rows = conn.execute(
        "SELECT * FROM appointments WHERE date_iso=? ORDER BY time_hm", (date_iso,)
    ).fetchall()
    conn.close()
    return rows


def appts_tomorrow_unnotified():
    tomorrow = (datetime.now(KYIV_TZ).date() + timedelta(days=1)).isoformat()
    conn = db()
    rows = conn.execute(
        "SELECT * FROM appointments WHERE date_iso=? AND notified=0", (tomorrow,)
    ).fetchall()
    conn.close()
    return rows


def mark_notified(aid: int):
    conn = db()
    conn.execute("UPDATE appointments SET notified=1 WHERE id=?", (aid,))
    conn.commit()
    conn.close()


def count_appts() -> int:
    conn = db()
    n = conn.execute("SELECT COUNT(*) FROM appointments").fetchone()[0]
    conn.close()
    return n


# ======================================================================
# Клавіатури й тексти
# ======================================================================
def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("📅 Записатися онлайн", callback_data="book")],
            [InlineKeyboardButton("💅 Послуги і ціни", callback_data="services")],
            [InlineKeyboardButton("📍 Контакти", callback_data="contacts")],
        ]
    )


def back_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Меню", callback_data="menu")]])


def greeting() -> str:
    return f"✨ {BUSINESS_NAME}\n{BUSINESS_TAGLINE}\n\nЩо бажаєте зробити?"


def services_text() -> str:
    lines = [f"💅 Послуги «{BUSINESS_NAME}»:\n"]
    for name, price, mins in SERVICES:
        lines.append(f"• {name} — {price} грн ({mins} хв)")
    lines.append("\nНатисніть «📅 Записатися онлайн», щоб обрати час.")
    return "\n".join(lines)


def service_keyboard() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(f"{name} · {price} грн", callback_data=f"svc_{i}")]
        for i, (name, price, mins) in enumerate(SERVICES)
    ]
    rows.append([InlineKeyboardButton("⬅️ Меню", callback_data="menu")])
    return InlineKeyboardMarkup(rows)


def date_keyboard() -> InlineKeyboardMarkup:
    today = datetime.now(KYIV_TZ).date()
    rows = []
    for i in range(DAYS_AHEAD):
        d = today + timedelta(days=i)
        label = "Сьогодні" if i == 0 else "Завтра" if i == 1 else WEEKDAYS_UA[d.weekday()]
        rows.append(
            [InlineKeyboardButton(f"{label} {d.strftime('%d.%m')}",
                                  callback_data=f"d_{d.isoformat()}")]
        )
    rows.append([InlineKeyboardButton("⬅️ Меню", callback_data="menu")])
    return InlineKeyboardMarkup(rows)


def time_keyboard(date_iso: str) -> InlineKeyboardMarkup:
    """Вільні слоти на дату (зайняті прибираємо; для сьогодні — тільки майбутні)."""
    taken = booked_times(date_iso)
    now = datetime.now(KYIV_TZ)
    is_today = date_iso == now.date().isoformat()
    btns = []
    for h in range(WORK_START, WORK_END):
        hm = f"{h:02d}:00"
        if hm in taken:
            continue
        if is_today and h <= now.hour:
            continue
        btns.append(InlineKeyboardButton(hm, callback_data=f"t_{hm}"))
    rows = [btns[i:i + 3] for i in range(0, len(btns), 3)]
    rows.append([InlineKeyboardButton("⬅️ Обрати іншу дату", callback_data="book")])
    return InlineKeyboardMarkup(rows)


# ======================================================================
# Головні хендлери
# ======================================================================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if update.message:
        await update.message.reply_text(
            greeting(),
            reply_markup=ReplyKeyboardMarkup(
                [[MENU_BTN]], resize_keyboard=True, is_persistent=True
            ),
        )
        await update.message.reply_text("Оберіть 👇", reply_markup=main_menu())
    elif update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(greeting(), reply_markup=main_menu())
    return ConversationHandler.END


async def back_to_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    q = update.callback_query
    await q.answer()
    await q.edit_message_text(greeting(), reply_markup=main_menu())
    return ConversationHandler.END


async def menu_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    await update.message.reply_text("Меню:", reply_markup=main_menu())
    return ConversationHandler.END


async def show_services(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    await q.edit_message_text(services_text(), reply_markup=back_menu())


async def show_contacts(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    await q.edit_message_text(f"📍 {BUSINESS_NAME}\n\n{CONTACTS}", reply_markup=back_menu())


# ======================================================================
# Сценарій запису (5 простих кроків)
# ======================================================================
async def book_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    q = update.callback_query
    await q.answer()
    await q.edit_message_text("Крок 1/5 — оберіть послугу:", reply_markup=service_keyboard())
    return S_SERVICE


async def pick_service(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    q = update.callback_query
    await q.answer()
    idx = int(q.data.split("_")[1])
    name, price, mins = SERVICES[idx]
    context.user_data["service"] = name
    context.user_data["price"] = price
    await q.edit_message_text(
        f"✅ {name} — {price} грн\n\nКрок 2/5 — оберіть день:",
        reply_markup=date_keyboard(),
    )
    return S_DATE


async def pick_date(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    q = update.callback_query
    await q.answer()
    date_iso = q.data.split("_", 1)[1]
    context.user_data["date_iso"] = date_iso
    d = datetime.fromisoformat(date_iso).date()
    kb = time_keyboard(date_iso)
    if len(kb.inline_keyboard) <= 1:
        await q.edit_message_text(
            f"На {d.strftime('%d.%m')} вільних годин немає 😔 Оберіть іншу дату:",
            reply_markup=date_keyboard(),
        )
        return S_DATE
    await q.edit_message_text(
        f"📅 {d.strftime('%d.%m')}\n\nКрок 3/5 — оберіть час:", reply_markup=kb
    )
    return S_TIME


async def pick_time(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    q = update.callback_query
    await q.answer()
    context.user_data["time_hm"] = q.data.split("_", 1)[1]
    await q.edit_message_text("Крок 4/5 — напишіть ваше ім'я:", reply_markup=back_menu())
    return S_NAME


async def get_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    name = (update.message.text or "").strip()
    if len(name) < 2 or any(c.isdigit() for c in name):
        await update.message.reply_text("Напишіть, будь ласка, справжнє ім'я 🙂")
        return S_NAME
    context.user_data["name"] = name[:50]
    await update.message.reply_text("Крок 5/5 — напишіть номер телефону (для підтвердження):")
    return S_PHONE


async def get_phone(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    phone = (update.message.text or "").strip()
    digits = re.sub(r"\D", "", phone)
    if not (9 <= len(digits) <= 13):
        await update.message.reply_text("Схоже, номер невірний. Напишіть ще раз 📱")
        return S_PHONE

    d = context.user_data
    d["phone"] = phone[:20]
    d["user_id"] = update.effective_user.id
    save_appointment(d)

    date_h = datetime.fromisoformat(d["date_iso"]).strftime("%d.%m")
    summary = (
        f"✅ Запис підтверджено!\n\n"
        f"💅 Послуга: {d['service']} ({d['price']} грн)\n"
        f"📅 Дата: {date_h}, {d['time_hm']}\n"
        f"👤 Ім'я: {d['name']}\n"
        f"📱 Телефон: {d['phone']}\n\n"
        f"Ми нагадаємо вам напередодні. До зустрічі! 💛"
    )
    await update.message.reply_text(summary, reply_markup=main_menu())

    if ADMIN_USER_ID:
        try:
            await context.bot.send_message(
                ADMIN_USER_ID,
                f"🔔 НОВИЙ ЗАПИС!\n\n"
                f"💅 {d['service']} ({d['price']} грн)\n"
                f"📅 {date_h} о {d['time_hm']}\n"
                f"👤 {d['name']}\n"
                f"📱 {d['phone']}\n"
                f"Клієнт: @{update.effective_user.username or 'без_username'}",
            )
        except Exception as e:
            logger.warning("Заявка адміну: %s", e)

    context.user_data.clear()
    return ConversationHandler.END


# ======================================================================
# Автонагадування напередодні + адмін-команди
# ======================================================================
async def daily_reminder_job(context: ContextTypes.DEFAULT_TYPE):
    rows = appts_tomorrow_unnotified()
    logger.info("Нагадування: %d записів на завтра", len(rows))
    for r in rows:
        try:
            await context.bot.send_message(
                chat_id=r["user_id"],
                text=(
                    f"🔔 Нагадування!\n\n"
                    f"Завтра о {r['time_hm']} у вас запис: {r['service']}.\n"
                    f"Чекаємо на вас у «{BUSINESS_NAME}» 💛\n\n"
                    f"Якщо плани змінились — дайте, будь ласка, знати."
                ),
            )
            mark_notified(r["id"])
        except Exception as e:
            logger.warning("Нагадування user %s: %s", r["user_id"], e)


async def today_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_USER_ID:
        return
    today_iso = datetime.now(KYIV_TZ).date().isoformat()
    rows = appts_for_date(today_iso)
    if not rows:
        await update.message.reply_text("На сьогодні записів немає.")
        return
    text = "📋 Записи на сьогодні:\n\n" + "\n".join(
        f"{r['time_hm']} — {r['service']} — {r['name']} ({r['phone']})" for r in rows
    )
    await update.message.reply_text(text)


async def stats_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_USER_ID:
        return
    await update.message.reply_text(f"📊 Всього записів у базі: {count_appts()}")


async def checkreminders_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Тест нагадувань негайно (тільки адмін)."""
    if update.effective_user.id != ADMIN_USER_ID:
        return
    await daily_reminder_job(context)
    await update.message.reply_text("✅ Перевірку нагадувань запущено.")


# ======================================================================
# Запуск
# ======================================================================
def main() -> None:
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError(
            "Не задано TELEGRAM_BOT_TOKEN! Створи бота у @BotFather і додай токен "
            "у Variables на Railway."
        )

    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    init_db()

    TXT = filters.TEXT & ~filters.COMMAND & ~filters.Regex(f"^{MENU_BTN}$")

    conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(book_start, pattern="^book$")],
        states={
            S_SERVICE: [CallbackQueryHandler(pick_service, pattern="^svc_")],
            S_DATE: [
                CallbackQueryHandler(pick_date, pattern="^d_"),
                CallbackQueryHandler(book_start, pattern="^book$"),
            ],
            S_TIME: [
                CallbackQueryHandler(pick_time, pattern="^t_"),
                CallbackQueryHandler(book_start, pattern="^book$"),
            ],
            S_NAME: [MessageHandler(TXT, get_name)],
            S_PHONE: [MessageHandler(TXT, get_phone)],
        },
        fallbacks=[
            MessageHandler(filters.Regex(f"^{MENU_BTN}$"), menu_button),
            CallbackQueryHandler(back_to_menu, pattern="^menu$"),
            CommandHandler("start", start),
        ],
        allow_reentry=True,
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("today", today_cmd))
    app.add_handler(CommandHandler("stats", stats_cmd))
    app.add_handler(CommandHandler("checkreminders", checkreminders_cmd))
    app.add_handler(conv)
    app.add_handler(MessageHandler(filters.Regex(f"^{MENU_BTN}$"), menu_button))
    app.add_handler(CallbackQueryHandler(back_to_menu, pattern="^menu$"))
    app.add_handler(CallbackQueryHandler(show_services, pattern="^services$"))
    app.add_handler(CallbackQueryHandler(show_contacts, pattern="^contacts$"))

    if app.job_queue:
        app.job_queue.run_daily(
            daily_reminder_job, time=dtime(hour=REMIND_HOUR, minute=0, tzinfo=KYIV_TZ)
        )
        logger.info("Нагадування заплановано на %02d:00 ✅", REMIND_HOUR)
    else:
        logger.warning("JobQueue недоступний — встанови python-telegram-bot[job-queue]")

    logger.info("Бот запису запущено ✅")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
