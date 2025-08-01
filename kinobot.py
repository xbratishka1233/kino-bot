import telebot
import json
import os
import random
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from apscheduler.schedulers.background import BackgroundScheduler

TOKEN = '7572119413:AAHNXVqjMfKHNEpObdMNofvh5k-PG6-mMfw'
bot = telebot.TeleBot(TOKEN)

KINOLAR_FILE = "kinolar.json"
USERS_FILE = "users.json"

KANALLAR = [
    {"name": "1 - kanal", "url": "https://t.me/time_dennni"},
    {"name": "2 - kanal", "url": "https://t.me/time_dennni"},
    {"name": "3 - kanal", "url": "https://t.me/time_dennni"},
    {"name": "4 - kanal", "url": "https://t.me/time_dennni"},
    {"name": "5 - kanal", "url": "https://t.me/time_dennni"},
    {"name": "6 - kanal", "url": "https://t.me/time_dennni"},
    {"name": "7 - kanal", "url": "https://t.me/time_dennni"},
]

# Reklama xabarlar ro'yxati (matn ko'rinishida)
REKLAMA_XABARLAR = [
    "🎉 Bugungi maxsus taklif! Foydalaning!",
    "🔥 Yangiliklar! Kanalimizga obuna bo‘ling!",
    "🎬 Yangi kinolar tez orada! Kanalimizni kuzating!",
    "📢 Bizni do‘stlaringizga tavsiya qiling!",
    "🎁 Maxsus chegirmalar faqat bugun!",
    "⚡ Cheklangan vaqt uchun aksiya!",
    "🎥 Eng so‘nggi kinolarni qo‘ldan boy bermang!",
    "⭐ Faqat bizda noyob kontent!",
    "🚀 Kanalimizni kuzatib boring, yangiliklardan xabardor bo‘ling!",
    "🆕 Har hafta yangi kino va seriallar!",
]

def load_json(file_path):
    if not os.path.exists(file_path):
        return {} if file_path != USERS_FILE else []
    with open(file_path, "r", encoding='utf-8') as f:
        return json.load(f)

def save_json(data, file_path):
    with open(file_path, "w", encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def load_kinolar():
    return load_json(KINOLAR_FILE)

def save_kinolar(data):
    save_json(data, KINOLAR_FILE)

def load_users():
    return load_json(USERS_FILE)

def save_users(users):
    save_json(users, USERS_FILE)

def add_user(user_id):
    users = load_users()
    if user_id not in users:
        users.append(user_id)
        save_users(users)

def obuna_tekshir(user_id):
    for kanal in KANALLAR:
        kanal_username = kanal["url"].split("/")[-1]
        try:
            azo = bot.get_chat_member(f"@{kanal_username}", user_id)
            if azo.status not in ['member', 'administrator', 'creator']:
                return False
        except Exception:
            return False
    return True

def obuna_xabar(chat_id):
    markup = InlineKeyboardMarkup(row_width=1)
    for kanal in KANALLAR:
        markup.add(InlineKeyboardButton(text=kanal["name"], url=kanal["url"]))
    markup.add(InlineKeyboardButton("✅ Tasdiqlash", callback_data="tasdiq"))
    bot.send_message(
        chat_id,
        "❌ Botdan foydalanishdan oldin quyidagi kanallarga obuna bo‘ling:",
        reply_markup=markup
    )

def generate_random_code(existing_keys):
    while True:
        code = str(random.randint(10000, 99999))
        if code not in existing_keys:
            return code

@bot.message_handler(commands=['start'])
def start(message):
    add_user(message.from_user.id)
    if not obuna_tekshir(message.from_user.id):
        obuna_xabar(message.chat.id)
    else:
        bot.send_message(
            message.chat.id,
            "🎥 Xush kelibsiz!\nKod kiriting."
        )

@bot.callback_query_handler(func=lambda call: call.data == "tasdiq")
def tasdiqlash(call):
    add_user(call.from_user.id)
    if obuna_tekshir(call.from_user.id):
        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except:
            pass
        bot.send_message(
            call.message.chat.id,
            "✅ Tabriklaymiz! Endi botdan foydalanishingiz mumkin.\nKodni kiriting."
        )
    else:
        bot.answer_callback_query(call.id, "❌ Hali barcha kanallarga obuna bo‘lmagansiz.", show_alert=True)

@bot.message_handler(content_types=['video'])
def handle_video(message):
    add_user(message.from_user.id)
    if not obuna_tekshir(message.from_user.id):
        obuna_xabar(message.chat.id)
        return

    kinolar = load_kinolar()
    code = generate_random_code(kinolar.keys())
    caption = message.caption or "Nomsiz kino"

    kinolar[code] = {
        "file_id": message.video.file_id,
        "caption": caption
    }
    save_kinolar(kinolar)

    bot.send_message(
        message.chat.id,
        f"✅ Kino saqlandi.\nID raqam: {code}\nNomi: {caption}"
    )

@bot.message_handler(func=lambda m: m.text and m.text.isdigit())
def send_video_by_id(message):
    add_user(message.from_user.id)
    if not obuna_tekshir(message.from_user.id):
        obuna_xabar(message.chat.id)
        return

    kinolar = load_kinolar()
    kino = kinolar.get(message.text)
    if kino:
        bot.send_video(message.chat.id, kino['file_id'], caption=kino['caption'])
    else:
        bot.send_message(message.chat.id, "❌ Bunday ID raqamli kino topilmadi.")

# --- Reklama uchun scheduler va funksiyalar ---

scheduler_started = False
scheduler = BackgroundScheduler()

def reklama_yubor():
    users = load_users()
    if not users:
        print("Foydalanuvchilar ro'yxati bo'sh.")
        return
    reklama = random.choice(REKLAMA_XABARLAR)
    print(f"[Reklama] Foydalanuvchilarga yuborilmoqda: {reklama}")
    for user_id in users:
        try:
            bot.send_message(user_id, f"📢 Reklama:\n\n{reklama}")
        except Exception as e:
            print(f"Xatolik {user_id} ga yuborishda: {e}")

def schedule_daily_reklama():
    global scheduler_started
    if scheduler_started:
        return
    scheduler_started = True

    times = []
    while len(times) < 10:
        hour = random.randint(0, 23)
        minute = random.randint(0, 59)
        t = (hour, minute)
        if t not in times:
            times.append(t)

    for hour, minute in times:
        scheduler.add_job(
            reklama_yubor,
            'cron',
            hour=hour,
            minute=minute,
            id=f"reklama_{hour}_{minute}"
        )
    scheduler.start()
    print("Reklama jadvali o'rnatildi:", sorted(times))

# Jadvalni ishga tushiramiz
schedule_daily_reklama()

bot.infinity_polling()
