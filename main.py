# -*- coding: utf-8 -*-
"""
Бот онлайн-запису для салону краси.
Налаштування клієнта — ТІЛЬКИ в цьому блоці. Далі йде двигун, його чіпати не треба.
"""

BRAND = "Beauty Studio"

BTN_BOOK   = "📅 Записатися"
BTN_MY     = "🗓 Мої записи"
BTN_PRICE  = "💰 Ціни"
BTN_INFO   = "📍 Контакти"
BTN_URGENT = "🔥 Терміново"          # не використовується в салоні

URGENT_ENABLED = False
URGENT_TEXT = ""

WORK_START = 9          # відкриття, година
WORK_END   = 20         # закриття, година
SLOT_STEP  = 30         # крок сітки, хвилин
CLOSED_WEEKDAYS = {6}   # 0=Пн … 6=Нд. {6} = неділя вихідний

ADDRESS = "📍 вул. Хрещатик, 1, Київ\n☎️ +380 50 000 00 00"

WELCOME = (
    f"Вітаємо в <b>{BRAND}</b>! 💅\n\n"
    "Тут можна записатися за 30 секунд — без дзвінків і очікування.\n"
    "Оберіть, що вас цікавить 👇"
)

INFO_TEXT = (
    f"<b>{BRAND}</b>\n\n"
    f"{ADDRESS}\n\n"
    "🕐 Пн–Сб: 9:00–20:00\nНд: вихідний\n\n"
    "Instagram: instagram.com/your_salon\n\n"
    "Скасувати або перенести запис можна в розділі «🗓 Мої записи»."
)

PRICE_TITLE = "💰 Наші послуги та ціни"

CONFIRM_TAIL = ("Ми надішлемо нагадування за добу та за 2 години до візиту.\n"
                "Якщо плани зміняться — скасуйте в «🗓 Мої записи».")

REVIEW_ASK = ("Будемо дуже вдячні за відгук в Instagram або Google — "
              "це найкраща підтримка для нас 💛\ninstagram.com/your_salon")

SERVICES = {
    "hair": {"title": "💇 Волосся", "items": [
        {"id": "h1", "name": "Жіноча стрижка",            "price": 500, "dur": 60},
        {"id": "h2", "name": "Чоловіча стрижка",          "price": 350, "dur": 45},
        {"id": "h3", "name": "Дитяча стрижка",            "price": 250, "dur": 30},
        {"id": "h4", "name": "Укладка",                   "price": 400, "dur": 45},
        {"id": "h5", "name": "Фарбування в один тон",     "price": 1200, "dur": 120},
        {"id": "h6", "name": "Складне фарбування / бліки","price": 2500, "dur": 180},
        {"id": "h7", "name": "Тонування",                 "price": 900, "dur": 90},
        {"id": "h8", "name": "Кератин / ботокс",          "price": 1800, "dur": 150},
    ]},
    "nails": {"title": "💅 Нігті", "items": [
        {"id": "n1", "name": "Манікюр",                   "price": 350, "dur": 60},
        {"id": "n2", "name": "Манікюр + покриття",        "price": 550, "dur": 90},
        {"id": "n3", "name": "Педикюр",                   "price": 550, "dur": 75},
        {"id": "n4", "name": "Педикюр + покриття",        "price": 750, "dur": 105},
        {"id": "n5", "name": "Нарощення нігтів",          "price": 900, "dur": 150},
        {"id": "n6", "name": "Зняття покриття",           "price": 150, "dur": 30},
    ]},
    "brows": {"title": "👁 Брови та вії", "items": [
        {"id": "b1", "name": "Корекція брів",             "price": 250, "dur": 30},
        {"id": "b2", "name": "Корекція + фарбування",     "price": 400, "dur": 45},
        {"id": "b3", "name": "Ламінування брів",          "price": 650, "dur": 60},
        {"id": "b4", "name": "Нарощення вій (класика)",   "price": 800, "dur": 120},
        {"id": "b5", "name": "Нарощення вій (об'єм)",     "price": 1100, "dur": 150},
        {"id": "b6", "name": "Ламінування вій",           "price": 700, "dur": 90},
    ]},
    "face": {"title": "✨ Обличчя", "items": [
        {"id": "f1", "name": "Чистка обличчя",            "price": 900, "dur": 90},
        {"id": "f2", "name": "Пілінг",                    "price": 800, "dur": 60},
        {"id": "f3", "name": "Масаж обличчя",             "price": 600, "dur": 45},
        {"id": "f4", "name": "Догляд за типом шкіри",     "price": 1000, "dur": 75},
    ]},
    "depil": {"title": "🪶 Депіляція", "items": [
        {"id": "d1", "name": "Ноги повністю",             "price": 700, "dur": 60},
        {"id": "d2", "name": "Руки повністю",             "price": 450, "dur": 40},
        {"id": "d3", "name": "Зона бікіні",               "price": 750, "dur": 45},
        {"id": "d4", "name": "Пахви",                     "price": 250, "dur": 20},
    ]},
}

# --- ІІ-консультант: роль і запобіжники (текст під цей бізнес) ---
AI_PERSONA = "адміністратор салону краси"
AI_EXTRA_RULES = ("Ти не лікар — не давай медичних порад щодо шкіри, алергій чи протипоказань. "
                  "За такими деталями запрошуй на консультацію до майстра.")

# ============================================================
#  ДВИГУН БОТА  (не редагуй, якщо не впевнений)
# ============================================================
import os, re, sqlite3, logging
from datetime import datetime, timedelta, date, time as dtime

from telegram import (Update, InlineKeyboardButton, InlineKeyboardMarkup,
                      ReplyKeyboardMarkup, ReplyKeyboardRemove, KeyboardButton)
from telegram.constants import ParseMode
from telegram.ext import (Application, CommandHandler, MessageHandler, filters,
                          ContextTypes, ConversationHandler, CallbackQueryHandler)

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                    level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)   # щоб токен не світився в логах
log = logging.getLogger(__name__)

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
ADMIN_ID = int(os.getenv("ADMIN_USER_ID", "0") or 0)
DB_PATH = os.getenv("DB_PATH", "bot.db")

# --- ІІ-КОНСУЛЬТАНТ (преміум-опція; вмикається наявністю ключа) ---
AI_API_KEY  = os.getenv("AI_API_KEY", "").strip()
AI_BASE_URL = os.getenv("AI_BASE_URL", "https://api.groq.com/openai/v1").strip()
AI_MODEL    = os.getenv("AI_MODEL", "llama-3.1-8b-instant").strip()
AI_DAILY_LIMIT = int(os.getenv("AI_DAILY_LIMIT", "15") or 15)
AI_ENABLED  = bool(AI_API_KEY)
BTN_AI = "💬 Консультант"
AI_INTRO = ("💬 <b>Консультант</b>\n\n"
            "Запитайте будь-що про наші послуги, ціни чи догляд — відповім одразу \U0001F642\n"
            "<i>Напишіть питання одним повідомленням.</i>")

CAT, SERVICE, DATE_S, TIME_S, NAME_S, PHONE_S, CONFIRM_S = range(7)

# ------------------------- БАЗА -------------------------
def db():
    d = os.path.dirname(DB_PATH)
    if d:
        os.makedirs(d, exist_ok=True)          # рятує від "unable to open database file"
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = db(); c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS clients(
        user_id INTEGER PRIMARY KEY, name TEXT, phone TEXT,
        first_seen TEXT, visits INTEGER DEFAULT 0)""")
    c.execute("""CREATE TABLE IF NOT EXISTS bookings(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER, name TEXT, phone TEXT,
        service TEXT, price INTEGER, dur INTEGER,
        day TEXT, slot TEXT, status TEXT DEFAULT 'new',
        created TEXT, urgent INTEGER DEFAULT 0)""")
    c.execute("""CREATE TABLE IF NOT EXISTS reviews(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        booking_id INTEGER, user_id INTEGER, stars INTEGER, text TEXT, created TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS ai_usage(
        user_id INTEGER, day TEXT, count INTEGER DEFAULT 0,
        PRIMARY KEY(user_id, day))""")
    conn.commit(); conn.close()

def save_client(uid, name, phone):
    conn = db(); c = conn.cursor()
    c.execute("""INSERT INTO clients(user_id,name,phone,first_seen,visits) VALUES(?,?,?,?,0)
                 ON CONFLICT(user_id) DO UPDATE SET name=excluded.name, phone=excluded.phone""",
              (uid, name, phone, datetime.now().isoformat(timespec="seconds")))
    conn.commit(); conn.close()

def all_services():
    out = {}
    for cat in SERVICES.values():
        for it in cat["items"]:
            out[it["id"]] = it
    return out

# ------------------------- ВАЛІДАЦІЯ -------------------------
NAME_RE = re.compile(r"^[A-Za-zА-Яа-яЁёІіЇїЄєҐґ][A-Za-zА-Яа-яЁёІіЇїЄєҐґ'’\- ]{1,39}$")

def clean_name(raw: str):
    """Повертає (ім'я, None) або (None, причина помилки)."""
    s = " ".join((raw or "").strip().split())
    if len(s) < 2:
        return None, "Ім'я замортке. Напишіть повне ім'я, наприклад: <b>Олена</b>"
    if len(s) > 40:
        return None, "Ім'я задовге. Напишіть коротше, наприклад: <b>Олена</b>"
    if any(ch.isdigit() for ch in s):
        return None, "В імені не може бути цифр. Напишіть тільки ім'я, наприклад: <b>Олена</b>"
    if not NAME_RE.match(s):
        return None, ("Схоже, тут зайві символи. Дозволені лише літери, дефіс і апостроф.\n"
                      "Приклад: <b>Олена</b> або <b>Анна-Марія</b>")
    letters = [ch for ch in s if ch.isalpha()]
    if len(letters) < 2:
        return None, "Замало літер. Напишіть ім'я повністю, наприклад: <b>Олена</b>"
    low = s.lower()
    for i in range(len(low) - 3):
        if low[i] == low[i+1] == low[i+2] == low[i+3]:
            return None, "Це не схоже на справжнє ім'я. Напишіть, будь ласка, як вас звати."
    pretty = re.sub(r"(^|[\s\-’'])([a-zа-яёіїєґ])",
                    lambda m: m.group(1) + m.group(2).upper(), s.lower())
    return pretty, None

VALID_CODES = {"39","50","63","66","67","68","73","91","92","93","94","95","96","97","98","99"}

def clean_phone(raw: str):
    """Повертає (+380XXXXXXXXX, None) або (None, причина)."""
    s = (raw or "")
    if re.search(r"[A-Za-zА-Яа-яЁёІіЇїЄєҐґ]", s):
        return None, "У номері не може бути літер. Введіть лише цифри, наприклад: <b>0501234567</b>"
    d = re.sub(r"\D", "", s)
    if not d:
        return None, "Не бачу цифр. Введіть номер, наприклад: <b>0501234567</b>"
    if len(d) == 9:              d = "380" + d
    elif len(d) == 10 and d.startswith("0"):  d = "38" + d
    elif len(d) == 11 and d.startswith("80"): d = "3" + d
    elif len(d) == 12 and d.startswith("380"): pass
    else:
        return None, ("Номер має бути український, 10 цифр після нуля.\n"
                      "Приклад: <b>0501234567</b> або <b>+380501234567</b>")
    if len(d) != 12 or not d.startswith("380"):
        return None, "Номер неповний. Приклад: <b>0501234567</b>"
    if d[3:5] not in VALID_CODES:
        return None, ("Такого коду оператора не існує. Перевірте номер.\n"
                      "Приклад: <b>0501234567</b>")
    return "+" + d, None

# ------------------------- СЛОТИ -------------------------
def day_list(n=14):
    WD = ["Пн","Вт","Ср","Чт","Пт","Сб","Нд"]
    MN = ["січ","лют","бер","кві","тра","чер","лип","сер","вер","жов","лис","гру"]
    out = []
    d = date.today()
    while len(out) < n:
        if d.weekday() not in CLOSED_WEEKDAYS:
            label = f"{WD[d.weekday()]}, {d.day} {MN[d.month-1]}"
            if d == date.today(): label = "Сьогодні"
            elif d == date.today() + timedelta(days=1): label = "Завтра"
            out.append((d.isoformat(), label))
        d += timedelta(days=1)
    return out

def taken_slots(day):
    conn = db()
    rows = conn.execute("SELECT slot,dur FROM bookings WHERE day=? AND status!='cancelled'",
                        (day,)).fetchall()
    conn.close()
    busy = set()
    for r in rows:
        h, m = map(int, r["slot"].split(":"))
        start = h*60 + m
        for t in range(start, start + (r["dur"] or 60), SLOT_STEP):
            busy.add(t)
    return busy

def free_slots(day, dur):
    busy = taken_slots(day)
    out = []
    start = WORK_START*60
    end = WORK_END*60
    now = datetime.now()
    t = start
    while t + dur <= end:
        block = range(t, t + dur, SLOT_STEP)
        if not any(x in busy for x in block):
            if day != date.today().isoformat() or t > now.hour*60 + now.minute + 60:
                out.append(f"{t//60:02d}:{t%60:02d}")
        t += SLOT_STEP
    return out

# ------------------------- КЛАВІАТУРИ -------------------------
def main_menu():
    rows = [[KeyboardButton(BTN_BOOK)], [KeyboardButton(BTN_MY), KeyboardButton(BTN_PRICE)],
            [KeyboardButton(BTN_INFO)]]
    if URGENT_ENABLED:
        rows.insert(0, [KeyboardButton(BTN_URGENT)])
    if AI_ENABLED:
        rows.insert(1 if not URGENT_ENABLED else 2, [KeyboardButton(BTN_AI)])
    return ReplyKeyboardMarkup(rows, resize_keyboard=True)

def back_row(target="cancel"):
    return [InlineKeyboardButton("❌ Скасувати", callback_data="cancel")]

def step(n):
    return f"<i>Крок {n} з 6</i>\n\n"

# ------------------------- СТАРТ -------------------------
async def start(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data.pop("ai_mode", None)
    await u.message.reply_text(WELCOME, parse_mode=ParseMode.HTML, reply_markup=main_menu())

async def info(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await u.message.reply_text(INFO_TEXT, parse_mode=ParseMode.HTML,
                               reply_markup=main_menu(), disable_web_page_preview=True)

async def price(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    lines = [f"<b>{PRICE_TITLE}</b>", ""]
    for cat in SERVICES.values():
        lines.append(f"<b>{cat['title']}</b>")
        for it in cat["items"]:
            lines.append(f"· {it['name']} — <b>{it['price']} грн</b> · {it['dur']} хв")
        lines.append("")
    lines.append("<i>Точну ціну підтвердить адміністратор після огляду.</i>")
    await u.message.reply_text("\n".join(lines), parse_mode=ParseMode.HTML,
                               reply_markup=main_menu())

async def urgent(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["urgent"] = True
    await u.message.reply_text(URGENT_TEXT, parse_mode=ParseMode.HTML)
    if ADMIN_ID:
        who = u.effective_user
        tag = f"@{who.username}" if who.username else who.full_name
        await ctx.bot.send_message(ADMIN_ID,
            f"🚨 <b>ГОСТРИЙ БІЛЬ</b>\nКлієнт: {tag} (id {who.id})\nЧекає дзвінка!",
            parse_mode=ParseMode.HTML)

# ------------------------- ЗАПИС -------------------------
async def book(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data.clear()
    kb = [[InlineKeyboardButton(c["title"], callback_data=f"cat:{k}")]
          for k, c in SERVICES.items()]
    kb.append(back_row())
    await u.message.reply_text(step(1) + "Оберіть напрям:", parse_mode=ParseMode.HTML,
                               reply_markup=InlineKeyboardMarkup(kb))
    return CAT

async def pick_cat(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = u.callback_query; await q.answer()
    key = q.data.split(":")[1]
    ctx.user_data["cat"] = key
    kb = [[InlineKeyboardButton(f"{it['name']} · {it['price']} грн", callback_data=f"srv:{it['id']}")]
          for it in SERVICES[key]["items"]]
    kb.append([InlineKeyboardButton("⬅️ Назад", callback_data="back:cat")])
    kb.append(back_row())
    await q.edit_message_text(step(2) + f"<b>{SERVICES[key]['title']}</b>\nОберіть послугу:",
                              parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(kb))
    return SERVICE

async def back_cat(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = u.callback_query; await q.answer()
    kb = [[InlineKeyboardButton(c["title"], callback_data=f"cat:{k}")]
          for k, c in SERVICES.items()]
    kb.append(back_row())
    await q.edit_message_text(step(1) + "Оберіть напрям:", parse_mode=ParseMode.HTML,
                              reply_markup=InlineKeyboardMarkup(kb))
    return CAT

async def pick_service(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = u.callback_query; await q.answer()
    sid = q.data.split(":")[1]
    it = all_services()[sid]
    ctx.user_data["srv"] = it
    kb = [[InlineKeyboardButton(lbl, callback_data=f"day:{iso}")] for iso, lbl in day_list()]
    kb.append([InlineKeyboardButton("⬅️ Назад", callback_data=f"cat:{ctx.user_data['cat']}")])
    kb.append(back_row())
    await q.edit_message_text(
        step(3) + f"Послуга: <b>{it['name']}</b> · {it['price']} грн · {it['dur']} хв\n\nОберіть день:",
        parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(kb))
    return DATE_S

async def pick_day(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = u.callback_query; await q.answer()
    day = q.data.split(":")[1]
    ctx.user_data["day"] = day
    slots = free_slots(day, ctx.user_data["srv"]["dur"])
    if not slots:
        kb = [[InlineKeyboardButton("⬅️ Обрати інший день", callback_data=f"srv:{ctx.user_data['srv']['id']}")],
              back_row()]
        await q.edit_message_text("😔 На цей день вільних місць немає.\nОберіть, будь ласка, інший день.",
                                  reply_markup=InlineKeyboardMarkup(kb))
        return DATE_S
    kb, row = [], []
    for s in slots:
        row.append(InlineKeyboardButton(s, callback_data=f"time:{s}"))
        if len(row) == 4: kb.append(row); row = []
    if row: kb.append(row)
    kb.append([InlineKeyboardButton("⬅️ Назад", callback_data=f"srv:{ctx.user_data['srv']['id']}")])
    kb.append(back_row())
    await q.edit_message_text(step(4) + "Оберіть час:", parse_mode=ParseMode.HTML,
                              reply_markup=InlineKeyboardMarkup(kb))
    return TIME_S

async def pick_time(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = u.callback_query; await q.answer()
    ctx.user_data["slot"] = q.data.split(":", 1)[1]
    conn = db()
    row = conn.execute("SELECT name,phone FROM clients WHERE user_id=?",
                       (u.effective_user.id,)).fetchone()
    conn.close()
    if row and row["name"] and row["phone"]:
        ctx.user_data["name"], ctx.user_data["phone"] = row["name"], row["phone"]
        kb = [[InlineKeyboardButton(f"✅ Так, це я — {row['name']}", callback_data="same")],
              [InlineKeyboardButton("✏️ Записати на іншу людину", callback_data="other")]]
        await q.edit_message_text(step(5) + f"Записуємо на <b>{row['name']}</b>, {row['phone']}?",
                                  parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(kb))
        return NAME_S
    await q.edit_message_text(step(5) + "Як вас звати? Напишіть <b>ім'я</b> одним словом.",
                              parse_mode=ParseMode.HTML)
    return NAME_S

async def same_client(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = u.callback_query; await q.answer()
    return await show_confirm(q.message, ctx, edit=True)

async def other_client(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = u.callback_query; await q.answer()
    ctx.user_data.pop("name", None); ctx.user_data.pop("phone", None)
    await q.edit_message_text(step(5) + "Як звати клієнта? Напишіть <b>ім'я</b>.",
                              parse_mode=ParseMode.HTML)
    return NAME_S

async def got_name(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    name, err = clean_name(u.message.text)
    if err:
        await u.message.reply_text("⚠️ " + err, parse_mode=ParseMode.HTML)
        return NAME_S
    ctx.user_data["name"] = name
    kb = ReplyKeyboardMarkup([[KeyboardButton("📱 Надіслати мій номер", request_contact=True)]],
                             resize_keyboard=True, one_time_keyboard=True)
    await u.message.reply_text(
        step(6) + f"Приємно, {name}!\nТепер номер телефону — натисніть кнопку нижче "
                  "або введіть цифрами:\n<i>приклад: 0501234567</i>",
        parse_mode=ParseMode.HTML, reply_markup=kb)
    return PHONE_S

async def got_phone(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if u.message.contact:
        phone, err = clean_phone(u.message.contact.phone_number)
        if err: phone = "+" + re.sub(r"\D", "", u.message.contact.phone_number); err = None
    else:
        phone, err = clean_phone(u.message.text)
    if err:
        await u.message.reply_text("⚠️ " + err, parse_mode=ParseMode.HTML)
        return PHONE_S
    ctx.user_data["phone"] = phone
    await u.message.reply_text("Дякую!", reply_markup=ReplyKeyboardRemove())
    return await show_confirm(u.message, ctx)

async def show_confirm(msg, ctx, edit=False):
    d = ctx.user_data
    txt = (f"<b>Перевірте запис:</b>\n\n"
           f"Послуга: <b>{d['srv']['name']}</b>\n"
           f"Ціна: <b>{d['srv']['price']} грн</b> · {d['srv']['dur']} хв\n"
           f"Дата: <b>{d['day']}</b>, час: <b>{d['slot']}</b>\n"
           f"Ім'я: <b>{d['name']}</b>\n"
           f"Телефон: <b>{d['phone']}</b>")
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("✅ Підтвердити запис", callback_data="ok")],
                               [InlineKeyboardButton("❌ Скасувати", callback_data="cancel")]])
    if edit: await msg.edit_text(txt, parse_mode=ParseMode.HTML, reply_markup=kb)
    else:    await msg.reply_text(txt, parse_mode=ParseMode.HTML, reply_markup=kb)
    return CONFIRM_S

async def confirm(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = u.callback_query; await q.answer()
    d = ctx.user_data; uid = u.effective_user.id
    if not free_slots(d["day"], d["srv"]["dur"]).count(d["slot"]):
        await q.edit_message_text("😔 Цей час щойно зайняли. Оберіть інший, будь ласка — /start")
        return ConversationHandler.END
    conn = db(); c = conn.cursor()
    c.execute("""INSERT INTO bookings(user_id,name,phone,service,price,dur,day,slot,status,created,urgent)
                 VALUES(?,?,?,?,?,?,?,?,'new',?,0)""",
              (uid, d["name"], d["phone"], d["srv"]["name"], d["srv"]["price"], d["srv"]["dur"],
               d["day"], d["slot"], datetime.now().isoformat(timespec="seconds")))
    bid = c.lastrowid
    c.execute("UPDATE clients SET visits=visits+1 WHERE user_id=?", (uid,))
    conn.commit(); conn.close()
    save_client(uid, d["name"], d["phone"])

    await q.edit_message_text(
        f"✅ <b>Записали!</b>\n\n{d['srv']['name']}\n{d['day']} о {d['slot']}\n\n"
        f"{CONFIRM_TAIL}", parse_mode=ParseMode.HTML)
    await ctx.bot.send_message(uid, "Гарного дня! 🌿", reply_markup=main_menu())

    if ADMIN_ID:
        kb = InlineKeyboardMarkup([[
            InlineKeyboardButton("✅ Підтвердити", callback_data=f"adm_ok:{bid}"),
            InlineKeyboardButton("❌ Відхилити", callback_data=f"adm_no:{bid}")]])
        await ctx.bot.send_message(ADMIN_ID,
            f"🆕 <b>Новий запис #{bid}</b>\n\n{d['name']} · {d['phone']}\n"
            f"{d['srv']['name']} — {d['srv']['price']} грн\n{d['day']} о {d['slot']}",
            parse_mode=ParseMode.HTML, reply_markup=kb)

    when = datetime.fromisoformat(f"{d['day']}T{d['slot']}:00")
    jq = ctx.application.job_queue
    if jq:
        r1 = when - timedelta(hours=24)
        if r1 > datetime.now():
            jq.run_once(remind, r1, data={"uid": uid, "bid": bid, "h": 24}, name=f"r24_{bid}")
        r2 = when - timedelta(hours=2)
        if r2 > datetime.now():
            jq.run_once(remind, r2, data={"uid": uid, "bid": bid, "h": 2}, name=f"r2_{bid}")
        jq.run_once(ask_review, when + timedelta(hours=3),
                    data={"uid": uid, "bid": bid}, name=f"rv_{bid}")
    ctx.user_data.clear()
    return ConversationHandler.END

async def cancel(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if u.callback_query:
        await u.callback_query.answer()
        await u.callback_query.edit_message_text("Скасовано. Якщо що — я тут 🙂")
        await ctx.bot.send_message(u.effective_user.id, "Головне меню:", reply_markup=main_menu())
    else:
        await u.message.reply_text("Скасовано.", reply_markup=main_menu())
    ctx.user_data.clear()
    return ConversationHandler.END

# ------------------------- МОЇ ЗАПИСИ -------------------------
async def my_bookings(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    conn = db()
    rows = conn.execute("""SELECT * FROM bookings WHERE user_id=? AND status!='cancelled'
                           AND day>=? ORDER BY day,slot""",
                        (u.effective_user.id, date.today().isoformat())).fetchall()
    conn.close()
    if not rows:
        await u.message.reply_text("У вас немає активних записів.\nНатисніть «" + BTN_BOOK + "» 🙂",
                                   reply_markup=main_menu())
        return
    for r in rows:
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("❌ Скасувати запис",
                                                        callback_data=f"cx:{r['id']}")]])
        st = {"new": "очікує підтвердження", "ok": "підтверджено"}.get(r["status"], r["status"])
        await u.message.reply_text(
            f"<b>{r['service']}</b>\n{r['day']} о {r['slot']}\n{r['price']} грн\nСтатус: {st}",
            parse_mode=ParseMode.HTML, reply_markup=kb)

async def client_cancel(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = u.callback_query; await q.answer()
    bid = int(q.data.split(":")[1])
    conn = db(); c = conn.cursor()
    row = c.execute("SELECT * FROM bookings WHERE id=? AND user_id=?",
                    (bid, u.effective_user.id)).fetchone()
    if row:
        c.execute("UPDATE bookings SET status='cancelled' WHERE id=?", (bid,))
        conn.commit()
    conn.close()
    await q.edit_message_text("Запис скасовано. Будемо раді бачити вас іншим разом 🌿")
    if ADMIN_ID and row:
        await ctx.bot.send_message(ADMIN_ID,
            f"❌ Клієнт скасував запис #{bid}\n{row['name']} · {row['day']} {row['slot']}")

# ------------------------- ВЛАСНИК -------------------------
def is_admin(u: Update):
    return ADMIN_ID and u.effective_user.id == ADMIN_ID

async def admin_action(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = u.callback_query; await q.answer()
    act, bid = q.data.split(":"); bid = int(bid)
    conn = db(); c = conn.cursor()
    row = c.execute("SELECT * FROM bookings WHERE id=?", (bid,)).fetchone()
    if not row:
        conn.close(); return
    if act == "adm_ok":
        c.execute("UPDATE bookings SET status='ok' WHERE id=?", (bid,)); conn.commit()
        await q.edit_message_text(q.message.text_html + "\n\n✅ <b>Підтверджено</b>",
                                  parse_mode=ParseMode.HTML)
        await ctx.bot.send_message(row["user_id"],
            f"✅ Ваш запис підтверджено!\n{row['service']}\n{row['day']} о {row['slot']}\n\nЧекаємо 🌿")
    else:
        c.execute("UPDATE bookings SET status='cancelled' WHERE id=?", (bid,)); conn.commit()
        await q.edit_message_text(q.message.text_html + "\n\n❌ <b>Відхилено</b>",
                                  parse_mode=ParseMode.HTML)
        await ctx.bot.send_message(row["user_id"],
            f"На жаль, час {row['day']} о {row['slot']} звільнити не вдалося. "
            f"Оберіть інший, будь ласка: /start")
    conn.close()

async def today(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(u): return
    conn = db()
    rows = conn.execute("SELECT * FROM bookings WHERE day=? AND status!='cancelled' ORDER BY slot",
                        (date.today().isoformat(),)).fetchall()
    conn.close()
    if not rows:
        await u.message.reply_text("На сьогодні записів немає."); return
    total = sum(r["price"] for r in rows)
    txt = [f"<b>Записи на сьогодні ({len(rows)})</b>", ""]
    for r in rows:
        txt.append(f"{r['slot']} — {r['name']} · {r['service']} · {r['price']} грн\n"
                   f"        {r['phone']}")
    txt.append(f"\n<b>Разом: {total} грн</b>")
    await u.message.reply_text("\n".join(txt), parse_mode=ParseMode.HTML)

async def week(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(u): return
    end = (date.today() + timedelta(days=7)).isoformat()
    conn = db()
    rows = conn.execute("""SELECT * FROM bookings WHERE day BETWEEN ? AND ?
                           AND status!='cancelled' ORDER BY day,slot""",
                        (date.today().isoformat(), end)).fetchall()
    conn.close()
    if not rows:
        await u.message.reply_text("На тиждень записів немає."); return
    txt, cur = ["<b>Записи на 7 днів</b>", ""], None
    for r in rows:
        if r["day"] != cur:
            cur = r["day"]; txt.append(f"\n<b>{cur}</b>")
        txt.append(f"{r['slot']} — {r['name']} · {r['service']} · {r['price']} грн")
    txt.append(f"\n<b>Разом: {sum(r['price'] for r in rows)} грн</b>")
    await u.message.reply_text("\n".join(txt), parse_mode=ParseMode.HTML)

async def stats(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(u): return
    conn = db(); c = conn.cursor()
    clients = c.execute("SELECT COUNT(*) n FROM clients").fetchone()["n"]
    total = c.execute("SELECT COUNT(*) n FROM bookings WHERE status!='cancelled'").fetchone()["n"]
    canc = c.execute("SELECT COUNT(*) n FROM bookings WHERE status='cancelled'").fetchone()["n"]
    m0 = date.today().replace(day=1).isoformat()
    mon = c.execute("""SELECT COUNT(*) n, COALESCE(SUM(price),0) s FROM bookings
                       WHERE day>=? AND status!='cancelled'""", (m0,)).fetchone()
    avg = c.execute("""SELECT COALESCE(AVG(price),0) a FROM bookings
                       WHERE status!='cancelled'""").fetchone()["a"]
    rv = c.execute("SELECT COALESCE(AVG(stars),0) a, COUNT(*) n FROM reviews").fetchone()
    top = c.execute("""SELECT service, COUNT(*) n FROM bookings WHERE status!='cancelled'
                       GROUP BY service ORDER BY n DESC LIMIT 5""").fetchall()
    conn.close()
    txt = [f"<b>📊 Статистика</b>", "",
           f"Клієнтів у базі: <b>{clients}</b>",
           f"Записів усього: <b>{total}</b> (скасовано {canc})",
           f"Цього місяця: <b>{mon['n']}</b> записів на <b>{mon['s']} грн</b>",
           f"Середній чек: <b>{int(avg)} грн</b>",
           f"Оцінка: <b>{rv['a']:.1f}</b> ⭐ ({rv['n']} відгуків)", "",
           "<b>Топ послуг:</b>"]
    for t in top: txt.append(f"· {t['service']} — {t['n']}")
    await u.message.reply_text("\n".join(txt), parse_mode=ParseMode.HTML)

async def export(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(u): return
    conn = db()
    rows = conn.execute("SELECT name,phone,visits,first_seen FROM clients ORDER BY visits DESC").fetchall()
    conn.close()
    if not rows:
        await u.message.reply_text("База поки порожня."); return
    path = "/tmp/clients.csv"
    with open(path, "w", encoding="utf-8-sig") as f:
        f.write("Ім'я;Телефон;Візитів;Перший раз\n")
        for r in rows:
            f.write(f"{r['name']};{r['phone']};{r['visits']};{r['first_seen']}\n")
    await u.message.reply_document(open(path, "rb"), filename="clients.csv",
                                   caption=f"База клієнтів: {len(rows)} контактів")

async def admin_help(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(u):
        await u.message.reply_text("Ця команда лише для власника."); return
    await u.message.reply_text(
        "<b>Панель власника</b>\n\n"
        "/today — записи на сьогодні\n"
        "/week — записи на 7 днів\n"
        "/stats — статистика й середній чек\n"
        "/export — вивантажити базу клієнтів у CSV\n"
        "/broadcast текст — розсилка всім клієнтам", parse_mode=ParseMode.HTML)

async def broadcast(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(u): return
    msg = " ".join(ctx.args)
    if not msg:
        await u.message.reply_text("Напишіть так: /broadcast Текст повідомлення"); return
    conn = db()
    ids = [r["user_id"] for r in conn.execute("SELECT user_id FROM clients").fetchall()]
    conn.close()
    ok = 0
    for i in ids:
        try:
            await ctx.bot.send_message(i, msg); ok += 1
        except Exception:
            pass
    await u.message.reply_text(f"Надіслано: {ok} з {len(ids)}")

# ------------------------- НАГАДУВАННЯ -------------------------
async def remind(ctx: ContextTypes.DEFAULT_TYPE):
    d = ctx.job.data
    conn = db()
    r = conn.execute("SELECT * FROM bookings WHERE id=?", (d["bid"],)).fetchone()
    conn.close()
    if not r or r["status"] == "cancelled": return
    when = "завтра" if d["h"] == 24 else "через 2 години"
    try:
        await ctx.bot.send_message(d["uid"],
            f"⏰ Нагадування: {when} у вас <b>{r['service']}</b>\n{r['day']} о {r['slot']}\n\n{ADDRESS}",
            parse_mode=ParseMode.HTML)
    except Exception:
        pass

async def ask_review(ctx: ContextTypes.DEFAULT_TYPE):
    d = ctx.job.data
    conn = db()
    r = conn.execute("SELECT * FROM bookings WHERE id=?", (d["bid"],)).fetchone()
    conn.close()
    if not r or r["status"] == "cancelled": return
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("⭐"*i, callback_data=f"st:{d['bid']}:{i}")]
                               for i in (5, 4, 3)])
    try:
        await ctx.bot.send_message(d["uid"], "Як вам візит? Оцініть, будь ласка 🙏", reply_markup=kb)
    except Exception:
        pass

async def got_stars(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = u.callback_query; await q.answer()
    _, bid, stars = q.data.split(":")
    conn = db(); c = conn.cursor()
    c.execute("INSERT INTO reviews(booking_id,user_id,stars,created) VALUES(?,?,?,?)",
              (int(bid), u.effective_user.id, int(stars),
               datetime.now().isoformat(timespec="seconds")))
    conn.commit(); conn.close()
    if int(stars) >= 5:
        await q.edit_message_text(f"Дякуємо! ⭐⭐⭐⭐⭐\n\n{REVIEW_ASK}", parse_mode=ParseMode.HTML,
                                  disable_web_page_preview=True)
    else:
        await q.edit_message_text("Дякуємо за чесність. Ми передамо це адміністратору — "
                                  "нам важливо стати кращими 🙏")
    if ADMIN_ID:
        await ctx.bot.send_message(ADMIN_ID, f"⭐ Оцінка {stars} за запис #{bid}")

# ------------------------- ІІ-КОНСУЛЬТАНТ -------------------------
def _ai_prices_text():
    parts = []
    for cat in SERVICES.values():
        parts.append(cat["title"])
        for it in cat["items"]:
            parts.append(f"- {it['name']}: {it['price']} грн, {it['dur']} хв")
    return "\n".join(parts)

def _ai_system_prompt():
    persona = globals().get("AI_PERSONA", f"адміністратор {BRAND}")
    extra   = globals().get("AI_EXTRA_RULES", "")
    return (
        f"Ти — {persona} «{BRAND}». Спілкуйся українською, тепло і коротко (2–4 речення).\n"
        "Відповідай ЛИШЕ про наші послуги, ціни, догляд і запис. На сторонні теми чемно повертай до запису.\n"
        "Не вигадуй послуг чи цін, яких немає у списку нижче. Точну ціну підтверджує адміністратор після огляду.\n"
        "Коли доречно — запропонуй натиснути кнопку запису.\n"
        f"{extra}\n\n"
        f"НАШІ ПОСЛУГИ ТА ЦІНИ:\n{_ai_prices_text()}\n\n"
        f"Контакти: {ADDRESS}"
    )

_AI_CLIENT = None
def _ai_client():
    global _AI_CLIENT
    if _AI_CLIENT is None:
        from openai import OpenAI
        _AI_CLIENT = OpenAI(api_key=AI_API_KEY, base_url=AI_BASE_URL, timeout=20.0)
    return _AI_CLIENT

def _ai_usage(uid):
    conn = db()
    row = conn.execute("SELECT count FROM ai_usage WHERE user_id=? AND day=?",
                       (uid, date.today().isoformat())).fetchone()
    conn.close()
    return row["count"] if row else 0

def _ai_usage_inc(uid):
    conn = db(); c = conn.cursor()
    c.execute("""INSERT INTO ai_usage(user_id,day,count) VALUES(?,?,1)
                 ON CONFLICT(user_id,day) DO UPDATE SET count=count+1""",
              (uid, date.today().isoformat()))
    conn.commit(); conn.close()

def _ai_generate(question):
    r = _ai_client().chat.completions.create(
        model=AI_MODEL,
        messages=[{"role": "system", "content": _ai_system_prompt()},
                  {"role": "user", "content": question[:600]}],
        max_tokens=350, temperature=0.4)
    return (r.choices[0].message.content or "").strip()

def _ai_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📅 Записатися", callback_data="ai_book")],
        [InlineKeyboardButton("✖️ Вийти", callback_data="ai_exit")]])

async def ai_start(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["ai_mode"] = True
    await u.message.reply_text(AI_INTRO, parse_mode=ParseMode.HTML, reply_markup=_ai_kb())

async def ai_router(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.user_data.get("ai_mode"):
        return
    uid = u.effective_user.id
    if _ai_usage(uid) >= AI_DAILY_LIMIT:
        ctx.user_data.pop("ai_mode", None)
        await u.message.reply_text(
            "На сьогодні ліміт запитань вичерпано 🙏 Приходьте завтра або тисніть «Записатися».",
            reply_markup=main_menu())
        return
    try:
        await ctx.bot.send_chat_action(uid, "typing")
    except Exception:
        pass
    try:
        ans = _ai_generate(u.message.text)
        if not ans:
            raise ValueError("empty")
    except Exception as e:
        log.warning("AI error: %s", e)
        await u.message.reply_text(
            "Вибачте, консультант зараз недоступний. Спробуйте трохи пізніше "
            "або тисніть «Записатися» — адміністратор усе підкаже 🙏",
            reply_markup=main_menu())
        return
    _ai_usage_inc(uid)
    await u.message.reply_text(ans + "\n\n<i>Можна запитати ще або записатися 👇</i>",
                               parse_mode=ParseMode.HTML, reply_markup=_ai_kb())

async def ai_exit(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = u.callback_query; await q.answer()
    ctx.user_data.pop("ai_mode", None)
    try:
        await q.edit_message_reply_markup(None)
    except Exception:
        pass
    await ctx.bot.send_message(u.effective_user.id, "Гарного дня! 🌿", reply_markup=main_menu())

async def book_cb(u: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = u.callback_query; await q.answer()
    ctx.user_data.clear()
    kb = [[InlineKeyboardButton(c["title"], callback_data=f"cat:{k}")]
          for k, c in SERVICES.items()]
    kb.append(back_row())
    await q.message.reply_text(step(1) + "Оберіть напрям:", parse_mode=ParseMode.HTML,
                              reply_markup=InlineKeyboardMarkup(kb))
    return CAT

# ------------------------- MAIN -------------------------
def main():
    if not TOKEN:
        raise SystemExit("Немає TELEGRAM_BOT_TOKEN")
    init_db()
    app = Application.builder().token(TOKEN).build()

    conv = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex(f"^{re.escape(BTN_BOOK)}$"), book),
                      CommandHandler("book", book),
                      CallbackQueryHandler(book_cb, pattern="^ai_book$")],
        states={
            CAT:     [CallbackQueryHandler(pick_cat, pattern="^cat:")],
            SERVICE: [CallbackQueryHandler(pick_service, pattern="^srv:"),
                      CallbackQueryHandler(back_cat, pattern="^back:cat$")],
            DATE_S:  [CallbackQueryHandler(pick_day, pattern="^day:"),
                      CallbackQueryHandler(pick_cat, pattern="^cat:"),
                      CallbackQueryHandler(pick_service, pattern="^srv:")],
            TIME_S:  [CallbackQueryHandler(pick_time, pattern="^time:"),
                      CallbackQueryHandler(pick_service, pattern="^srv:")],
            NAME_S:  [CallbackQueryHandler(same_client, pattern="^same$"),
                      CallbackQueryHandler(other_client, pattern="^other$"),
                      MessageHandler(filters.TEXT & ~filters.COMMAND, got_name)],
            PHONE_S: [MessageHandler(filters.CONTACT, got_phone),
                      MessageHandler(filters.TEXT & ~filters.COMMAND, got_phone)],
            CONFIRM_S:[CallbackQueryHandler(confirm, pattern="^ok$")],
        },
        fallbacks=[CallbackQueryHandler(cancel, pattern="^cancel$"),
                   CommandHandler("cancel", cancel), CommandHandler("start", start)],
        allow_reentry=True)

    app.add_handler(conv)
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin_help))
    app.add_handler(CommandHandler("today", today))
    app.add_handler(CommandHandler("week", week))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("export", export))
    app.add_handler(CommandHandler("broadcast", broadcast))
    app.add_handler(MessageHandler(filters.Regex(f"^{re.escape(BTN_MY)}$"), my_bookings))
    app.add_handler(MessageHandler(filters.Regex(f"^{re.escape(BTN_PRICE)}$"), price))
    app.add_handler(MessageHandler(filters.Regex(f"^{re.escape(BTN_INFO)}$"), info))
    if URGENT_ENABLED:
        app.add_handler(MessageHandler(filters.Regex(f"^{re.escape(BTN_URGENT)}$"), urgent))
    app.add_handler(CallbackQueryHandler(admin_action, pattern="^adm_"))
    app.add_handler(CallbackQueryHandler(client_cancel, pattern="^cx:"))
    app.add_handler(CallbackQueryHandler(got_stars, pattern="^st:"))

    if AI_ENABLED:
        app.add_handler(MessageHandler(filters.Regex(f"^{re.escape(BTN_AI)}$"), ai_start))
        app.add_handler(CallbackQueryHandler(ai_exit, pattern="^ai_exit$"))
        app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, ai_router), group=1)
        log.info("ІІ-консультант увімкнено: model=%s", AI_MODEL)

    log.info("Бот запису запущено ✅  DB=%s", DB_PATH)
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
