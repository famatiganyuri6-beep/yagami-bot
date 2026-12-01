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

GAMES = ["ML", "CODM", "COC", "GMAIL", "GLOBAL-CODM", "BLOODSTRIKE", "ROBLOX"]
GAME_NAME = {"ML": "ML", "CODM": "CODM", "COC": "COC", "GMAIL": "GMAIL", "GLOBAL-CODM": "GLOBAL-CODM", "BLOODSTRIKE": "BLOODSTRIKE", "ROBLOX": "ROBLOX"}

def load_data():
    if not os.path.exists(DATA_FILE):
        return {"keys": {}, "users": {}, "stock_files": {}, "proofs": [], "redeems": {}}
    try:
        with open(DATA_FILE) as f:
            d = json.load(f)
        if "keys" not in d: d["keys"] = {}
        if "users" not in d: d["users"] = {}
        if "stock_files" not in d: d["stock_files"] = {}
        if "proofs" not in d: d["proofs"] = []
        if "redeems" not in d: d["redeems"] = {}
        for g in GAMES:
            if g not in d["stock_files"]:
                d["stock_files"][g] = []
            else:
                new_list = []
                for x in d["stock_files"][g]:
                    if isinstance(x, str):
                        if "lines" not in x:
                            new_list.append(x)
                    else:
                        if "lines" not in x:
                            new_list.append(x)
                d["stock_files"][g] = new_list
        return d
    except:
        return {"keys": {}, "users": {}, "stock_files": {}, "proofs": [], "redeems": {}}

def save_data(d):
    with open(DATA_FILE, "w") as f:
        json.dump(d, f, indent=2)

waiting_upload = {}
waiting_announce = {}
waiting_redeem = set()
upload_map = {}

async def count_lines(context, file_id):
    try:
        f = await context.bot.get_file(file_id)
        data = await f.download_as_bytearray()
        text = bytes(data).decode("utf-8", errors="ignore")
        lines = [l for l in text.splitlines() if l.strip()]
        return len(lines)
    except Exception as e:
        print(f"count error: {e}")
        return 0

def get_db_stats():
    data = load_data()
    keys_db = data["keys"]
    users_db = data["users"]
    stock_files = data["stock_files"]
    total = 0
    per_game = {}
    for g in GAMES:
        s = 0
        for f in stock_files.get(g, []):
            if isinstance(f, dict):
                s += f.get("lines", 0)
            else:
                s += 1
        per_game[g] = s
        total += s
    return total, per_game, keys_db, users_db, stock_files

def is_authorized(user_id):
    if is_owner(user_id):
        return True
    data = load_data()
    u = data["users"].get(str(user_id))
    if not u:
        return False
    try:
        exp = datetime.fromisoformat(u.get("expire", ""))
        return datetime.now() < exp
    except:
        return False

def gen_key():
    return "YAGAMI-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=8))

# --- MENUS ---
def main_menu(uid):
    kb = [
        [InlineKeyboardButton("🎮 GENERATE 50 DAYS", callback_data="gen_50")],
        [InlineKeyboardButton("🎮 GENERATE LIFETIME", callback_data="gen_lifetime")],
        [InlineKeyboardButton("🔑 REDEEM KEY", callback_data="redeem")],
        [InlineKeyboardButton("📁 ML TXT", callback_data="txt_ML"), InlineKeyboardButton("📁 CODM TXT", callback_data="txt_CODM")],
        [InlineKeyboardButton("📁 COC TXT", callback_data="txt_COC"), InlineKeyboardButton("📁 GLOBAL-CODM TXT", callback_data="txt_GLOBAL-CODM")],
        [InlineKeyboardButton("📁 GMAIL TXT", callback_data="txt_GMAIL"), InlineKeyboardButton("📁 BLOODSTRIKE TXT", callback_data="txt_BLOODSTRIKE")],
        [InlineKeyboardButton("📁 ROBLOX TXT", callback_data="txt_ROBLOX")],
        [InlineKeyboardButton("📊 STATS", callback_data="stats")],
        [InlineKeyboardButton("📤 UPLOAD ML", callback_data="upload_ML"), InlineKeyboardButton("📤 UPLOAD CODM", callback_data="upload_CODM")],
        [InlineKeyboardButton("📤 UPLOAD COC", callback_data="upload_COC"), InlineKeyboardButton("📤 UPLOAD GMAIL", callback_data="upload_GMAIL")],
        [InlineKeyboardButton("📤 UPLOAD GLOBAL-CODM", callback_data="upload_GLOBAL-CODM")],
        [InlineKeyboardButton("🧾 PROOFS", callback_data="proofs")],
        [InlineKeyboardButton("🗑 REMOVE FILES", callback_data="remove_menu")],
        [InlineKeyboardButton("📣 ANNOUNCE", callback_data="announce_menu")],
    ]
    return InlineKeyboardMarkup(kb)

def user_menu():
    kb = [
        [InlineKeyboardButton("🔑 REDEEM KEY", callback_data="redeem")],
        [InlineKeyboardButton("📁 ML TXT", callback_data="txt_ML"), InlineKeyboardButton("📁 CODM TXT", callback_data="txt_CODM")],
        [InlineKeyboardButton("📁 COC TXT", callback_data="txt_COC"), InlineKeyboardButton("📁 GLOBAL-CODM TXT", callback_data="txt_GLOBAL-CODM")],
        [InlineKeyboardButton("📁 GMAIL TXT", callback_data="txt_GMAIL"), InlineKeyboardButton("📁 BLOODSTRIKE TXT", callback_data="txt_BLOODSTRIKE")],
        [InlineKeyboardButton("📁 ROBLOX TXT", callback_data="txt_ROBLOX")],
        [InlineKeyboardButton("👤 MY STATUS", callback_data="status")],
    ]
    return InlineKeyboardMarkup(kb)

def redeem_menu():
    kb = []
    for g in GAMES:
        kb.append([InlineKeyboardButton(f"REDEEM {g}", callback_data=f"redeem_{g}")])
    kb.append([InlineKeyboardButton("⬅ BACK", callback_data="back")])
    return InlineKeyboardMarkup(kb)

# --- START ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.message.from_user.id
    if is_owner(uid):
        text = "👑 WELCOME TO YAGAMI BOT\n\nOwner Panel - Choose:"
        menu = main_menu(uid)
    else:
        text = "👋 WELCOME TO YAGAMI BOT\n\nChoose below:"
        menu = user_menu()
    await update.message.reply_text(text, reply_markup=menu)

# --- ANNOUNCE ---
async def announce(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_owner(user_id):
        await update.message.reply_text("❌ Owner only!")
        return
    text = update.message.text.replace("/announce", "").strip()
    if not text:
        await update.message.reply_text("Usage: /announce <message>")
        return
    data = load_data()
    users_db = data["users"]
    msg = f"📣 ANNOUNCEMENT FROM YAGAMI BOT\n\n{text}"
    sent = 0
    failed = 0
    for uid in list(users_db.keys()):
        try:
            await context.bot.send_message(chat_id=int(uid), text=msg)
            sent += 1
        except:
            failed += 1
    await update.message.reply_text(f"✅ Announcement sent!\n✔️ Sent: {sent}\n❌ Failed: {failed}")

# --- EXPIRE REMINDER - NEW ---
async def check_expiry(context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    today = datetime.now().strftime("%Y-%m-%d")
    changed = False
    for uid, info in list(data.get("redeems", {}).items()):
        if info.get("expiry_date") == today and not info.get("notified"):
            try:
                await context.bot.send_message(
                    chat_id=int(uid),
                    text=f"⏰ YAGAMI BOT REMINDER\n\nYour {info.get('game','KEY')} will expire today ({today})!\n\nWant to renew? Message {OWNER_USERNAME}"
                )
                data["redeems"][uid]["notified"] = True
                changed = True
            except:
                pass
        try:
            exp = datetime.strptime(info.get("expiry_date",""), "%Y-%m-%d")
            if (exp - datetime.now()).days == 1 and not info.get("notified_1day"):
                try:
                    await context.bot.send_message(chat_id=int(uid), text=f"⏰ REMINDER: Your {info.get('game','KEY')} will expire tomorrow! Renew now at {OWNER_USERNAME}")
                    data["redeems"][uid]["notified_1day"] = True
                    changed = True
                except:
                    pass
        except:
            pass
    if changed:
        save_data(data)

# --- BUTTON HANDLER ---
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data_cb = query.data
    user_id = query.from_user.id
    data = load_data()
    keys_db = data["keys"]
    users_db = data["users"]
    stock_files = data["stock_files"]

    if data_cb == "back":
        if is_owner(user_id):
            await query.edit_message_text("👑 WELCOME TO YAGAMI BOT", reply_markup=main_menu(user_id))
        else:
            await query.edit_message_text("👋 WELCOME TO YAGAMI BOT", reply_markup=user_menu())
        return

    if data_cb == "proofs":
        if not is_owner(user_id):
            await query.edit_message_text("❌ Owner only!", reply_markup=user_menu())
            return
        proofs = data.get("proofs", [])[-10:]
        if not proofs:
            await query.edit_message_text("🧾 No proofs yet.", reply_markup=main_menu(user_id))
            return
        txt = "🧾 LAST 10 PROOFS:\n\n"
        for p in reversed(proofs):
            txt += f"👤 {p.get('user')} {p.get('username')}\n🎮 {p.get('game')} | 🔑 {p.get('key')}\n🕒 {p.get('time')} | ⏰ Exp: {p.get('expiry')}\n\n"
        await query.edit_message_text(txt, reply_markup=main_menu(user_id))
        return

    if data_cb == "status":
        u = users_db.get(str(user_id), {})
        exp = u.get("expire", "You have no key")
        txt = f"👤 YOUR STATUS\n\nExpire: {exp}"
        await query.edit_message_text(txt, reply_markup=user_menu())
        return

    if data_cb == "stats":
        if not is_owner(user_id):
            return
        total, per_game, _, _, _ = get_db_stats()
        txt = f"📊 STATS\n\nTotal Keys: {len(keys_db)}\nTotal Users: {len(users_db)}\nTotal Lines: {total}\n\n"
        for g in GAMES:
            txt += f"{GAME_NAME[g]}: {per_game[g]} lines\n"
        await query.edit_message_text(txt, reply_markup=main_menu(user_id))
        return

    if data_cb == "remove_menu":
        if not is_owner(user_id):
            return
        kb = []
        for g in GAMES:
            kb.append([InlineKeyboardButton(f"🗑 REMOVE {g}", callback_data=f"remove_{g}")])
        kb.append([InlineKeyboardButton("🗑 REMOVE ALL", callback_data="remove_all")])
        kb.append([InlineKeyboardButton("⬅ BACK", callback_data="back")])
        await query.edit_message_text("🗑 Choose what to delete:", reply_markup=InlineKeyboardMarkup(kb))
        return

    if data_cb.startswith("remove_"):
        if not is_owner(user_id):
            return
        game = data_cb.replace("remove_", "")
        if game == "all":
            for g in GAMES:
                stock_files[g] = []
            save_data(data)
            await query.edit_message_text("✅ All files removed.", reply_markup=main_menu(user_id))
            return
        if game in GAMES:
            stock_files[game] = []
            save_data(data)
            await query.edit_message_text(f"✅ {game} files removed.", reply_markup=main_menu(user_id))
        return

    if data_cb.startswith("txt_"):
        game = data_cb.replace("txt_", "")
        if game == "GLOBAL-CODM":
            game = "GLOBAL-CODM"
        if not is_authorized(user_id) and not is_owner(user_id):
            await query.edit_message_text("❌ You have no key. Please redeem first.", reply_markup=user_menu())
            return
        files = stock_files.get(game, [])
        if not files:
            await query.edit_message_text(f"❌ No {game} files.", reply_markup=user_menu() if not is_owner(user_id) else main_menu(user_id))
            return
        kb = []
        for idx, f in enumerate(files):
            name = f.get("name", "File") if isinstance(f, dict) else "File"
            lines = f.get("lines", 0) if isinstance(f, dict) else 0
            kb.append([InlineKeyboardButton(f"{name} ({lines} lines)", callback_data=f"get_{game}_{idx}")])
        kb.append([InlineKeyboardButton("⬅ BACK", callback_data="back")])
        await query.edit_message_text(f"📁 {game} FILES:", reply_markup=InlineKeyboardMarkup(kb))
        return

    if data_cb.startswith("get_"):
        parts = data_cb.split("_")
        try:
            idx = int(parts[-1])
            game = "_".join(parts[1:-1])
            if game == "GLOBAL":
                game = "GLOBAL-CODM"
        except:
            return
        if not is_authorized(user_id) and not is_owner(user_id):
            await query.edit_message_text("❌ You have no key.", reply_markup=user_menu())
            return
        try:
            f = stock_files[game][idx]
            file_id = f.get("file_id") if isinstance(f, dict) else None
            if file_id:
                await context.bot.send_document(chat_id=user_id, document=file_id, caption=f"📁 {game} - YAGAMI BOT")
                await query.edit_message_text("✅ Sent! Check your DM.", reply_markup=user_menu() if not is_owner(user_id) else main_menu(user_id))
            else:
                await query.edit_message_text("❌ File not found.", reply_markup=user_menu())
        except Exception as e:
            await query.edit_message_text(f"❌ Error: {e}")
        return

    if data_cb.startswith("upload_"):
        if not is_owner(user_id):
            return
        game = data_cb.replace("upload_", "")
        waiting_upload[user_id] = game
        await query.edit_message_text(f"📤 Send your .txt file for {game}:")
        return

    if data_cb == "redeem":
        waiting_redeem.add(user_id)
        await query.edit_message_text("🔑 Send your KEY:", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅ BACK", callback_data="back")]]))
        return

    if data_cb.startswith("gen_"):
        if not is_owner(user_id):
            await query.edit_message_text("❌ Owner only can generate!", reply_markup=user_menu())
            return
        days_map = {"gen_10": 10, "gen_20": 20, "gen_50": 50, "gen_lifetime": 9999}
        days = days_map.get(data_cb, 50)
        key = gen_key()
        keys_db[key] = {"days": days, "used": False, "created": datetime.now().isoformat()}
        save_data(data)
        label = "LIFETIME" if days == 9999 else f"{days} DAYS"
        txt = f"✅ KEY GENERATED\n\nKey: `{key}`\nType: {label}"
        await query.edit_message_text(txt, reply_markup=main_menu(user_id), parse_mode="Markdown")
        return

    if data_cb == "announce_menu":
        if not is_owner(user_id):
            return
        waiting_announce[user_id] = True
        await query.edit_message_text("📣 ANNOUNCE MODE\n\nSend the message you want to broadcast:", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅ Cancel", callback_data="back")]]))
        return

# --- MESSAGE HANDLER ---
async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    user = msg.from_user
    user_id = user.id
    text = msg.text or ""

    if user_id in waiting_announce:
        del waiting_announce[user_id]
        data = load_data()
        users_db = data["users"]
        sent = 0
        failed = 0
        for uid in list(users_db.keys()):
            try:
                await context.bot.send_message(chat_id=int(uid), text=f"📣 ANNOUNCEMENT FROM YAGAMI BOT\n\n{text}")
                sent += 1
            except:
                failed += 1
        await msg.reply_text(f"✅ Announcement sent!\n✔️ Sent: {sent}\n❌ Failed: {failed}", reply_markup=main_menu(user_id))
        return

    if user_id in waiting_redeem:
        waiting_redeem.discard(user_id)
        key = text.strip()
        data = load_data()
        keys_db = data["keys"]
        users_db = data["users"]
        if key not in keys_db:
            await msg.reply_text("❌ Invalid key!", reply_markup=user_menu())
            return
        if keys_db[key].get("used"):
            await msg.reply_text("❌ Key already used!", reply_markup=user_menu())
            return
        days = keys_db[key].get("days", 50)
        if days == 9999:
            expire = "LIFETIME"
            expire_date = "9999-12-31"
        else:
            exp_dt = datetime.now() + timedelta(days=days)
            expire = exp_dt.strftime("%Y-%m-%d %I:%M %p")
            expire_date = exp_dt.strftime("%Y-%m-%d")
        keys_db[key]["used"] = True
        keys_db[key]["user"] = user_id
        users_db[str(user_id)] = {"name": user.first_name, "username": user.username, "expire": expire}
        # --- PROOF + EXPIRE REMINDER - NEW ---
        now_str = datetime.now().strftime("%Y-%m-%d %I:%M %p")
        game_label = "ALL GAMES"
        data["proofs"].append({
            "user": user.first_name,
            "username": f"@{user.username}" if user.username else "No username",
            "uid": user_id,
            "game": game_label,
            "key": key,
            "time": now_str,
            "expiry": expire_date
        })
        data["redeems"][str(user_id)] = {"game": game_label, "expiry_date": expire_date, "notified": False, "notified_1day": False}
        save_data(data)
        # Send proof to OWNER only
        proof_msg = f"🧾 NEW REDEEM!\n\n👤 User: {user.first_name} (@{user.username})\n🎮 Game: {game_label}\n🔑 Key: {key}\n🕒 Time: {now_str}\n⏰ Expire: {expire_date}"
        try:
            await context.bot.send_message(chat_id=OWNER_ID, text=proof_msg)
        except:
            pass
        await msg.reply_text(f"✅ REDEEM SUCCESS!\n\nExpire: {expire}\n\nYou can now download!", reply_markup=user_menu())
        return

    # Upload file
    if msg.document:
        if user_id in waiting_upload:
            game = waiting_upload.pop(user_id)
            file_name = msg.document.file_name
            fid = msg.document.file_id
            if not file_name.lower().endswith(".txt"):
                await msg.reply_text("❌ Only .txt allowed!")
                return
            lines = await count_lines(context, fid)
            data = load_data()
            if game not in data["stock_files"]:
                data["stock_files"][game] = []
            data["stock_files"][game].append({"name": file_name, "file_id": fid, "lines": lines})
            save_data(data)
            total, per_game, _, _, _ = get_db_stats()
            await msg.reply_text(f"✅ UPLOADED {game}\n\nFile: {file_name}\nLines: {lines}\nTotal {game}: {per_game[game]}", reply_markup=main_menu(user_id))
            return
        else:
            await msg.reply_text("Please use the menu.", reply_markup=main_menu(user_id) if is_owner(user_id) else user_menu())
            return

    await msg.reply_text("Choose from the menu:", reply_markup=main_menu(user_id) if is_owner(user_id) else user_menu())

# --- MAIN / KEEP ALIVE ---
def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("announce", announce))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message_handler))
    app.add_handler(MessageHandler(filters.Document.ALL, message_handler))
    # --- EXPIRE REMINDER JOB - NEW ---
    if app.job_queue:
        app.job_queue.run_repeating(check_expiry, interval=3600, first=10)
    print("YAGAMI Bot is running...")
    app.run_polling()

web_app = Flask(__name__)

@web_app.route("/")
def home():
    return "YAGAMI Bot is Alive"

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
    except:
        pass
    keep_alive()
    main()
