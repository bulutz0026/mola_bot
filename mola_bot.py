import telebot
from telebot import types
import os
import time
from datetime import datetime, timedelta

# === AYARLAR ===
BOT_TOKEN = os.getenv("BOT_TOKEN") or "7891074354:AAEnh1-zIeliZpQva_18k2zSguf9D2rDw_Q"
ADMIN_ID = 7230905494  # Yönetici Telegram ID
MAX_PEOPLE = 2          # Aynı anda molada olabilecek kişi sayısı
MAX_SINGLE_BREAK = 20    # Dakika
MAX_DAILY_BREAK = 50     # Dakika

bot = telebot.TeleBot(BOT_TOKEN)

# === VERİLER ===
away_users = {}  # {user_id: {"name": str, "start": float, "total": int}}
logs = []

def save_log(text):
    with open("log.txt", "a", encoding="utf-8") as f:
        f.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {text}\n")

def send_admin_log(text):
    try:
        bot.send_message(ADMIN_ID, f"📝 Log Kaydı:\n{text}")
    except:
        pass

# === YARDIMCI FONKSİYONLAR ===
def get_buttons(user_id):
    markup = types.InlineKeyboardMarkup(row_width=2)
    if user_id not in away_users:
        markup.add(
            types.InlineKeyboardButton("☕ Molaya Çık", callback_data="away"),
            types.InlineKeyboardButton("🪑 Molada Yer Var mı?", callback_data="space"),
            types.InlineKeyboardButton("👥 Kim Molada?", callback_data="list")
        )
    else:
        markup.add(
            types.InlineKeyboardButton("🔙 Moladan Dön", callback_data="back"),
            types.InlineKeyboardButton("🪑 Molada Yer Var mı?", callback_data="space"),
            types.InlineKeyboardButton("👥 Kim Molada?", callback_data="list")
        )
    return markup

# === KOMUTLAR ===
@bot.message_handler(commands=['start'])
def start(message):
    bot.send_message(message.chat.id, "👋 Selam kanka! Ne yapmak istersin?", reply_markup=get_buttons(message.from_user.id))

@bot.message_handler(commands=['log'])
def get_logs(message):
    if message.from_user.id == ADMIN_ID:
        try:
            with open("log.txt", "r", encoding="utf-8") as f:
                data = f.read()[-2000:] or "Henüz log yok kanka."
            bot.send_message(ADMIN_ID, f"🧾 Son Loglar:\n{data}")
        except:
            bot.send_message(ADMIN_ID, "Henüz log dosyası oluşturulmadı kanka.")
    else:
        bot.send_message(message.chat.id, "Bu komut sadece yöneticiler içindir 👑")

# === BUTONLAR ===
@bot.callback_query_handler(func=lambda call: True)
def callback_query(call):
    user_id = call.from_user.id
    username = call.from_user.first_name

    if call.data == "away":
        if user_id in away_users:
            bot.answer_callback_query(call.id, "Zaten moladasın kanka ☕")
            return

        if len(away_users) >= MAX_PEOPLE:
            bot.answer_callback_query(call.id, "❌ Şu anda yer yok, biraz bekle kanka.")
            return

        user_info = away_users.get(user_id, {"total": 0})
        if user_info["total"] >= MAX_DAILY_BREAK:
            bot.answer_callback_query(call.id, "⚠️ Günlük 50 dakikalık mola hakkını doldurdun kanka.")
            return

        away_users[user_id] = {
            "name": username,
            "start": time.time(),
            "total": user_info["total"]
        }

        msg = f"☕ {username} molaya çıktı!\nMaksimum {MAX_SINGLE_BREAK} dakika sürebilir."
        bot.edit_message_text(msg, call.message.chat.id, call.message.message_id, reply_markup=get_buttons(user_id))
        log_text = f"{username} molaya çıktı."
        save_log(log_text)
        send_admin_log(log_text)

    elif call.data == "back":
        if user_id not in away_users:
            bot.answer_callback_query(call.id, "Zaten molada değilsin kanka 😎")
            return

        start_time = away_users[user_id]["start"]
        elapsed = int((time.time() - start_time) / 60)
        elapsed = min(elapsed, MAX_SINGLE_BREAK)
        total = away_users[user_id]["total"] + elapsed
        away_users[user_id]["total"] = total

        if total >= MAX_DAILY_BREAK:
            status_msg = f"🔚 {username}, toplam {total} dakika molanı tamamladın. Bugünlük hakkın bitti ☀️"
        else:
            remaining = MAX_DAILY_BREAK - total
            status_msg = f"✅ {username}, {elapsed} dakika mola yaptın.\nKalan günlük hakkın: {remaining} dk."

        del away_users[user_id]
        bot.edit_message_text(status_msg, call.message.chat.id, call.message.message_id, reply_markup=get_buttons(user_id))

        log_text = f"{username} moladan döndü. {elapsed} dakika sürdü. (Toplam: {total} dk)"
        save_log(log_text)
        send_admin_log(log_text)

    elif call.data == "space":
        remaining = MAX_PEOPLE - len(away_users)
        msg = f"🪑 Şu anda {len(away_users)}/{MAX_PEOPLE} kişi molada.\nKalan yer: {remaining}"
        bot.answer_callback_query(call.id, msg)

    elif call.data == "list":
        if away_users:
            text = "👥 Moladakiler:\n"
            for u in away_users.values():
                mins = int((time.time() - u["start"]) / 60)
                text += f"- {u['name']} ({mins} dk)\n"
        else:
            text = "👥 Şu anda kimse molada değil."
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id, text, reply_markup=get_buttons(user_id))

print("🔥 Mola Botu vFinal çalışıyor...")
bot.polling()
