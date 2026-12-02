import os
import json
import random
import string
import asyncio
from datetime import datetime, timedelta
from flask import Flask
from threading import Thread
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, ContextTypes, filters

BOT_TOKEN = os.environ.get("BOT_TOKEN")
OWNER_ID = 1234567890
OWNER_USERNAME = "@YouKnowLight"
DATA_FILE = "data.json"

try:
    OWNER_ID = int(os.environ.get("ADMIN_ID", OWNER_ID))
except:
    pass

def is_owner(user_id):
    try:
        return int(user_id) == int(OWNER_ID)
    except:
        return False

GAMES = ["ML", "CODM", "COC", "GMAIL", "GLOBAL-CODM", "SPOTIFY", "BLOODSTRIKE", "ROBLOX"]
GAME_NAME = {"ML": "ML", "CODM": "CODM", "COC": "COC", "GMAIL": "GMAIL", "GLOBAL-CODM": "GLOBAL-CODM", "SPOTIFY": "SPOTIFY", "BLOODSTRIKE": "BLOODSTRIKE", "ROBLOX": "ROBLOX"}

def load_data():
    if not os.path.exists(DATA_FILE):
        return {"keys": {}, "users": {}, "stock_files": {}}
    try:
        with open(DATA_FILE, "r") as f:
            d = json.load(f)
            if "stock_files" not in d:
                d["stock_files"] = {}
            for g in GAMES:
                if g not in d["stock_files"]:
                    d["stock_files"][g] = []
                else:
                    new_list = []
                    for x in d["stock_files"][g]:
                        if isinstance(x, str):
                            new_list.append({"name": x, "lines": 0})
                        else:
                            if "lines" not in x:
                                x["lines"] = 0
                            new_list.append(x)
                    d["stock_files"][g] = new_list
            return d
    except:
        return {"keys": {}, "users": {}, "stock_files": {}}

def save_data(d):
    with open(DATA_FILE, "w") as f:
        json.dump(d, f, indent=2)

DATA = load_data()
keys_db = DATA["keys"]
users_db = DATA["users"]
stock_files = DATA["stock_files"]

waiting_redeem = set()
waiting_upload = {}
waiting_announce = set()

async def count_lines(context, file_id):
    try:
        f = await context.bot.get_file(file_id)
        data = await f.download_as_bytearray()
        text = bytes(data).decode('utf-8', errors='ignore')
        lines = [l for l in text.splitlines() if l.strip()]
        return lines
    except Exception as e:
        print(f"count error: {e}")
        return []

def get_db_stats():
    total_lines = 0
    per_game = {}
    for g in GAMES:
        s = sum(int(f.get("lines", 0)) if isinstance(f, dict) else 0 for f in stock_files.get(g, []))
        per_game[g] = s
        total_lines += s
    return total_lines, per_game

def is_authorized(user_id):
    if is_owner(user_id):
        return True
    u = users_db.get(str(user_id))
    if not u:
        return False
    exp = u.get("expire", "")
    if exp == "LIFETIME":
        return True
    try:
        return datetime.fromisoformat(exp) > datetime.now()
    except:
        return False

def gen_key():
    return "YAGAMI-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=12))

# --- MENUS ---
def main_menu(user_id=None):
    keyboard = [
        [InlineKeyboardButton("🎮 GENERATE 10 DAYS", callback_data="gen_10")],
        [InlineKeyboardButton("🎮 GENERATE 20 DAYS", callback_data="gen_20")],
        [InlineKeyboardButton("🎮 GENERATE 50 DAYS", callback_data="gen_50")],
        [InlineKeyboardButton("🎮 GENERATE LIFETIME", callback_data="gen_9999")],
        [InlineKeyboardButton("🔑 REDEEM KEY", callback_data="redeem")],
        [InlineKeyboardButton("📁 ML TXT", callback_data="ml_txt"), InlineKeyboardButton("📁 CODM TXT", callback_data="codm_txt")],
        [InlineKeyboardButton("📁 COC TXT", callback_data="coc_txt"), InlineKeyboardButton("📁 GLOBAL-CODM TXT", callback_data="global-codm_txt")],
        [InlineKeyboardButton("📁 GMAIL TXT", callback_data="gmail_txt"), InlineKeyboardButton("📁 SPOTIFY TXT", callback_data="spotify_txt")],
        [InlineKeyboardButton("📁 BLOODSTRIKE TXT", callback_data="bloodstrike_txt"), InlineKeyboardButton("📁 ROBLOX TXT", callback_data="roblox_txt")],
        [InlineKeyboardButton("📊 STATS", callback_data="stats")],
        [InlineKeyboardButton("📂 UPLOAD ML", callback_data="upload_ml"), InlineKeyboardButton("📂 UPLOAD CODM", callback_data="upload_codm")],
        [InlineKeyboardButton("📂 UPLOAD COC", callback_data="upload_coc"), InlineKeyboardButton("📂 UPLOAD GMAIL", callback_data="upload_gmail")],
        [InlineKeyboardButton("📂 UPLOAD GLOBAL-CODM", callback_data="upload_global-codm"), InlineKeyboardButton("📂 UPLOAD SPOTIFY", callback_data="upload_spotify")],
        [InlineKeyboardButton("📂 UPLOAD BLOODSTRIKE", callback_data="upload_bloodstrike"), InlineKeyboardButton("📂 UPLOAD ROBLOX", callback_data="upload_roblox")],
        [InlineKeyboardButton("🗑 REMOVE FILES", callback_data="remove_menu")],
        [InlineKeyboardButton("👤 MY STATUS", callback_data="status")],
    ]
    if user_id is not None and is_owner(user_id):
        keyboard.append([InlineKeyboardButton("📣 ANNOUNCE", callback_data="announce_menu")])
    return InlineKeyboardMarkup(keyboard)

def user_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔑 REDEEM KEY", callback_data="redeem")],
        [InlineKeyboardButton("📁 ML TXT", callback_data="ml_txt"), InlineKeyboardButton("📁 CODM TXT", callback_data="codm_txt")],
        [InlineKeyboardButton("📁 COC TXT", callback_data="coc_txt"), InlineKeyboardButton("📁 GLOBAL-CODM TXT", callback_data="global-codm_txt")],
        [InlineKeyboardButton("📁 GMAIL TXT", callback_data="gmail_txt"), InlineKeyboardButton("📁 SPOTIFY TXT", callback_data="spotify_txt")],
        [InlineKeyboardButton("📁 BLOODSTRIKE TXT", callback_data="bloodstrike_txt"), InlineKeyboardButton("📁 ROBLOX TXT", callback_data="roblox_txt")],
        [InlineKeyboardButton("👤 MY STATUS", callback_data="status")],
    ])

def redeem_only_menu():
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔑 REDEEM KEY", callback_data="redeem")]])

def remove_menu():
    kb = []
    for g in GAMES:
        kb.append([InlineKeyboardButton(f"🗑 REMOVE {g}", callback_data=f"remove_{g}")])
    kb.append([InlineKeyboardButton("🗑 REMOVE ALL", callback_data="remove_all")])
    kb.append([InlineKeyboardButton("⬅ BACK", callback_data="back")])
    return InlineKeyboardMarkup(kb)

# --- START ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = None
    if update.message:
        uid = update.message.from_user.id
    elif update.callback_query:
        uid = update.callback_query.from_user.id
    if uid is not None and is_owner(uid):
        text = "👑 YAGAMI BOT 👑\n\n✨ WELCOME TO YAGAMI BOT ✨"
        menu = main_menu(uid)
    elif uid is not None and not is_authorized(uid):
        text = "👋 HI, WELCOME TO YAGAMI BOT!\n\n🔑 Please redeem a key first to get access."
        menu = redeem_only_menu()
    else:
        text = "👋 YAGAMI BOT 👑\n\n✨ WELCOME TO YAGAMI BOT ✨"
        menu = user_menu()
    if update.message:
        await update.message.reply_text(text, reply_markup=menu)
    elif update.callback_query:
        try:
            await update.callback_query.edit_message_text(text, reply_markup=menu)
        except:
            await update.callback_query.message.reply_text(text, reply_markup=menu)

# --- ANNOUNCE ---
async def announce(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_owner(user_id):
        await update.message.reply_text("❌ Only the owner can send announcements!")
        return
    text = update.message.text.replace("/announce", "").strip()
    if not text:
        await update.message.reply_text("Usage: /announce <your message>\nExample: /announce Maintenance at 10 PM")
        return
    msg = f"📣 ANNOUNCEMENT FROM YAGAMI BOT\n\n{text}\n\n👑 Owner: {OWNER_USERNAME}"
    sent = 0
    failed = 0
    for uid in list(users_db.keys()):
        try:
            await context.bot.send_message(chat_id=int(uid), text=msg)
            sent += 1
        except:
            failed += 1
    await update.message.reply_text(f"✅ Announcement sent!\n✔ Sent: {sent}\n✖ Failed: {failed}\n👥 Total: {len(users_db)}")

# --- BUTTON HANDLER ---
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user_id = query.from_user.id

    if data == "back":
        await start(update, context)
        return

    if data == "done_upload":
        if user_id in waiting_upload:
            del waiting_upload[user_id]
        await start(update, context)
        return

    if data == "remove_menu":
        if not is_owner(user_id):
            await query.edit_message_text("❌ Only owner!")
            return
        await query.edit_message_text("🗑 REMOVE MENU:", reply_markup=remove_menu())
        return

    if data.startswith("remove_"):
        if not is_owner(user_id):
            await query.edit_message_text("❌ Only owner!")
            return
        if data == "remove_all":
            for g in GAMES:
                stock_files[g] = []
            save_data({"keys": keys_db, "users": users_db, "stock_files": stock_files})
            await query.edit_message_text("✅ All files removed!", reply_markup=main_menu(user_id))
            return
        game = data.replace("remove_", "").upper()
        if "GLOBAL" in data.upper():
            game = "GLOBAL-CODM"
        if game not in GAMES:
            await query.edit_message_text("Invalid game!")
            return
        files = stock_files.get(game, [])
        if not files:
            await query.edit_message_text(f"No files in {game}", reply_markup=remove_menu())
            return
        kb = []
        for idx, f in enumerate(files):
            name = f.get("name", "File") if isinstance(f, dict) else str(f)
            lines = f.get("lines", 0) if isinstance(f, dict) else 0
            label = f"❌ {name} ({lines} lines)"
            kb.append([InlineKeyboardButton(label, callback_data=f"del_{game}_{idx}")])
        kb.append([InlineKeyboardButton("⬅ BACK", callback_data="remove_menu")])
        await query.edit_message_text(f"🗑 Select file to delete in {game}:", reply_markup=InlineKeyboardMarkup(kb))
        return

    if data.startswith("del_"):
        if not is_owner(user_id):
            return
        try:
            parts = data.split("_")
            game = parts[1]
            if game == "GLOBAL":
                game = "GLOBAL-CODM"
                idx = int(parts[3])
            else:
                idx = int(parts[2])
            removed = stock_files[game].pop(idx)
            save_data({"keys": keys_db, "users": users_db, "stock_files": stock_files})
            name = removed.get("name", "File") if isinstance(removed, dict) else str(removed)
            await query.edit_message_text(f"✅ Removed {name}", reply_markup=main_menu(user_id))
        except Exception as e:
            await query.edit_message_text(f"Error: {e}")
        return

    if data == "status":
        u = users_db.get(str(user_id), {})
        exp = u.get("expire", "You have no VIP")
        auth = "✅ AUTHORIZED" if is_authorized(user_id) else "❌ NOT AUTHORIZED"
        txt = f"👤 YOUR STATUS\n\n{auth}\n⏳ Expire: {exp}\n🆔 ID: {user_id}"
        await query.edit_message_text(txt, reply_markup=main_menu(user_id) if is_owner(user_id) else user_menu())
        return

    if data == "stats":
        if not is_owner(user_id):
            await query.edit_message_text("❌ Only owner!")
            return
        total_lines, per_game = get_db_stats()
        txt = f"📊 DATABASE LINES\n\nTotal: {total_lines}\n\n"
        for g in GAMES:
            txt += f"{GAME_NAME[g]}: {per_game[g]} lines | Files: {len(stock_files.get(g, []))}\n"
        txt += f"\nTotal Keys: {len(keys_db)}\nTotal Users: {len(users_db)}"
        await query.edit_message_text(txt, reply_markup=main_menu(user_id))
        return

    txt_map = {"ml_txt": "ML", "codm_txt": "CODM", "coc_txt": "COC", "gmail_txt": "GMAIL", "global-codm_txt": "GLOBAL-CODM", "spotify_txt": "SPOTIFY", "bloodstrike_txt": "BLOODSTRIKE", "roblox_txt": "ROBLOX"}
    if data in txt_map:
        if not is_authorized(user_id):
            await query.edit_message_text("❌ You are not authorized! Please redeem a key first.", reply_markup=redeem_only_menu())
            return
        game = txt_map[data]
        files = stock_files.get(game, [])
        if not files:
            await query.edit_message_text(f"❌ No stock in {GAME_NAME[game]}!", reply_markup=main_menu(user_id) if is_owner(user_id) else user_menu())
            return
        kb = []
        for idx, f in enumerate(files):
            name = f.get("name", "File") if isinstance(f, dict) else str(f)
            lines = f.get("lines", 0) if isinstance(f, dict) else 0
            label = f"{name} ({lines} lines)"
            kb.append([InlineKeyboardButton(label, callback_data=f"dl_{game}_{idx}")])
        kb.append([InlineKeyboardButton("⬅ BACK", callback_data="back")])
        total = sum(int(f.get("lines", 0)) if isinstance(f, dict) else 0 for f in files)
        await query.edit_message_text(f"📁 CHOOSE {GAME_NAME[game]} FILE:\nTotal lines: {total}", reply_markup=InlineKeyboardMarkup(kb))
        return

    if data.startswith("dl_"):
        if not is_authorized(user_id):
            await query.edit_message_text("❌ You are not authorized!")
            return
        try:
            parts = data.split("_")
            if "GLOBAL" in data.upper():
                game = "GLOBAL-CODM"
                idx = int(parts[3])
            else:
                game = parts[1]
                idx = int(parts[2])
            f = stock_files[game][idx]
            file_id = f.get("file_id") if isinstance(f, dict) else None
            name = f.get("name", "File") if isinstance(f, dict) else str(f)
            lines = f.get("lines", 0) if isinstance(f, dict) else 0
            if not file_id:
                await query.edit_message_text("❌ File not found / old file, please re-upload.")
                return
            await query.message.reply_document(document=file_id, caption=f"📁 {name}\n📊 {lines} lines")
            await query.edit_message_text("✅ Sending file...", reply_markup=main_menu(user_id) if is_owner(user_id) else user_menu())
        except Exception as e:
            await query.edit_message_text(f"Error: {e}")
        return

    upload_map = {"upload_ml": "ML", "upload_codm": "CODM", "upload_coc": "COC", "upload_gmail": "GMAIL", "upload_global-codm": "GLOBAL-CODM", "upload_spotify": "SPOTIFY", "upload_bloodstrike": "BLOODSTRIKE", "upload_roblox": "ROBLOX"}
    if data in upload_map:
        if not is_owner(user_id):
            await query.edit_message_text("❌ Only owner!")
            return
        game = upload_map[data]
        waiting_upload[user_id] = game
        kb = [[InlineKeyboardButton("✅ DONE UPLOAD", callback_data="done_upload")]]
        await query.edit_message_text(f"📤 UPLOAD {game}\n\nPlease send your .txt file here.", reply_markup=InlineKeyboardMarkup(kb))
        return

    if data == "redeem":
        waiting_redeem.add(user_id)
        await query.edit_message_text("🔑 REDEEM KEY\n\nPlease send your key here:")
        return

    if data.startswith("gen_"):
        if not is_owner(user_id):
            await query.edit_message_text("❌ Only owner!")
            return
        days_map = {"gen_10": 10, "gen_20": 20, "gen_50": 50, "gen_9999": 9999}
        days = days_map.get(data, 10)
        key = gen_key()
        keys_db[key] = {"days": days, "created": str(datetime.now()), "used": False}
        save_data({"keys": keys_db, "users": users_db, "stock_files": stock_files})
        label = "LIFETIME" if days == 9999 else f"{days} DAYS"
        total_lines, per_game = get_db_stats()
        txt = f"✅ KEY GENERATED\n\n🔑 Key: `{key}`\n⏳ Duration: {label}\n\n📊 DATABASE LINES\nTotal: {total_lines}\n"
        for g in GAMES:
            txt += f"{GAME_NAME[g]}: {per_game[g]}\n"
        await query.edit_message_text(txt, reply_markup=main_menu(user_id))
        return

    if data == "announce_menu":
        if not is_owner(user_id):
            await query.edit_message_text("❌ Only the owner can send announcements!")
            return
        waiting_announce.add(user_id)
        await query.edit_message_text(
            "📣 ANNOUNCE MODE\n\nSend the message you want to broadcast to all users.\n\nType it here:",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅ Cancel", callback_data="back")]])
        )
        return

# --- MESSAGE HANDLER ---
async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    if not msg:
        return
    user_id = msg.from_user.id
    text = (msg.text or "").strip()

    if user_id in waiting_announce:
        waiting_announce.discard(user_id)
        announce_msg = f"📣 ANNOUNCEMENT FROM YAGAMI BOT\n\n{text}\n\n👑 Owner: {OWNER_USERNAME}"
        sent = 0
        failed = 0
        for uid in list(users_db.keys()):
            try:
                await context.bot.send_message(chat_id=int(uid), text=announce_msg)
                sent += 1
            except:
                failed += 1
        await msg.reply_text(f"✅ Announcement sent!\n✔ Sent: {sent}\n✖ Failed: {failed}", reply_markup=main_menu(user_id))
        return

    if user_id in waiting_redeem:
        waiting_redeem.discard(user_id)
        key = text.upper()
        if key in keys_db and not keys_db[key].get("used"):
            days = keys_db[key].get("days", 10)
            keys_db[key]["used"] = True
            if days == 9999:
                expire = "LIFETIME"
            else:
                expire = str(datetime.now() + timedelta(days=days))
            users_db[str(user_id)] = {"expire": expire}
            save_data({"keys": keys_db, "users": users_db, "stock_files": stock_files})
            await msg.reply_text(f"✅ REDEEM SUCCESS!\n\n⏳ Expire: {expire}\n👑 Welcome to YAGAMI BOT!", reply_markup=user_menu())
        else:
            await msg.reply_text("❌ Invalid or already used key!")
        return

    if user_id in waiting_upload:
        if not is_owner(user_id):
            await msg.reply_text(f"Only {OWNER_USERNAME} can upload!")
            return
        if not msg.document:
            await msg.reply_text("❌ Please send a .txt file!")
            return
        game = waiting_upload[user_id]
        fname = msg.document.file_name
        fid = msg.document.file_id
        if game not in stock_files:
            stock_files[game] = []
        lines = await count_lines(context, fid)
        stock_files[game].append({"name": fname, "file_id": fid, "lines": len(lines)})
        save_data({"keys": keys_db, "users": users_db, "stock_files": stock_files})
        count = len(stock_files[game])
        total_g = sum(int(f.get("lines", 0)) for f in stock_files[game])
        total_all, _ = get_db_stats()
        kb = [[InlineKeyboardButton("✅ DONE UPLOAD", callback_data="done_upload")]]
        await msg.reply_text(f"✅ UPLOADED to {game}!\n\n📁 {fname}\n📊 {len(lines)} lines\n📁 Files in {game}: {count}\n📊 Total in {game}: {total_g}\n📊 Total All: {total_all}\n\nSend more or press DONE.", reply_markup=InlineKeyboardMarkup(kb))
        return

    await msg.reply_text("Please use the menu below:", reply_markup=main_menu(user_id) if is_owner(user_id) else user_menu())

# --- MAIN / KEEP ALIVE ---
def main():
    if not BOT_TOKEN:
        print("ERROR: No BOT_TOKEN in Render!")
        return
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("announce", announce))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message_handler))
    app.add_handler(MessageHandler(filters.Document.ALL, message_handler))
    print("YAGAMI Bot is running...")
    app.run_polling()

web_app = Flask(__name__)

@web_app.route("/")
def home():
    return "YAGAMI Bot is Alive!"

def run_web():
    port = int(os.environ.get("PORT", 10000))
    web_app.run(host="0.0.0.0", port=port)

def keep_alive():
    t = Thread(target=run_web)
    t.daemon = True
    t.start()

if __name__ == "__main__":
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    except Exception:
        pass
    keep_alive()
    main()
