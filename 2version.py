import telebot
import json
import os
import random
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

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

# 📢 Reklama kanali: faqat USERNAME yozing (https:// yoki @ YO'Q!)
# Masalan: 'my_ad_channel'. Agar private bo'lsa, raqamli ID (masalan: -1001234567890) yozing.
REKLAMA_CHANNEL = "https://t.me/time_dennni"

# Oxirgi reklama post ko'rsatkichlari (kanal_id, message_id) — faylga saqlanmaydi
LAST_AD_REF = None  # tuple: (from_chat_id, message_id)

def load_json(file_path):
    if not os.path.exists(file_path):
        if file_path == USERS_FILE:
            return []
        return {}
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

# 🎯 Reklama kanalidan yangi post tushsa — oxirgi post manzilini eslab qolamiz
@bot.channel_post_handler(func=lambda m: (
    (isinstance(REKLAMA_CHANNEL, str) and (m.chat.username or "").lower() == REKLAMA_CHANNEL.lower())
    or (isinstance(REKLAMA_CHANNEL, int) and m.chat.id == REKLAMA_CHANNEL)
))
def cache_last_ad(message):
    global LAST_AD_REF
    LAST_AD_REF = (message.chat.id, message.message_id)
    # Konsol uchun log:
    preview = message.text or message.caption or "[media]"
    print(f"✅ Reklama yangilandi: chat_id={message.chat.id}, msg_id={message.message_id} | {preview}")

def send_ad_after_movie(chat_id):
    """Kinodan so‘ng reklama yuborish: oxirgi postni kanalidan forward qiladi"""
    if not LAST_AD_REF:
        print("⚠️ Oxirgi reklama topilmadi (kanalga post tashlanmagan).")
        return
    try:
        from_chat_id, message_id = LAST_AD_REF
        bot.forward_message(chat_id, from_chat_id, message_id)
    except Exception as e:
        print(f"❌ Reklama yuborishda xatolik: {e}")

@bot.message_handler(func=lambda m: m.text and m.text.isdigit())
def send_video_by_id(message):
    add_user(message.from_user.id)
    if not obuna_tekshir(message.from_user.id):
        obuna_xabar(message.chat.id)
        return

    kinolar = load_kinolar()
    kino = kinolar.get(message.text)
    if kino:
        # 1) Kino
        bot.send_video(message.chat.id, kino['file_id'], caption=kino['caption'])
        # 2) Ketidan reklama (oxirgi post forward qilinadi)
        send_ad_after_movie(message.chat.id)
    else:
        bot.send_message(message.chat.id, "❌ Bunday ID raqamli kino topilmadi.")

bot.infinity_polling()
