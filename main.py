import os
import asyncio
import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")

def main_menu():
    keyboard = [
        [InlineKeyboardButton("🛒 BUY", callback_data="buy"),
         InlineKeyboardButton("🛠️ TOOLS", callback_data="tools")],
        [InlineKeyboardButton("🎁 GENERATE", callback_data="generate")],
        [InlineKeyboardButton("🎮 GEN CODM", callback_data="gen_codm"),
         InlineKeyboardButton("🧱 GEN ROBLOX", callback_data="gen_roblox")],
        [InlineKeyboardButton("🎟️ REDEEM", callback_data="redeem")],
    ]
    return InlineKeyboardMarkup(keyboard)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = "🎁 *PREMIUM GENERATOR*\n\nWelcome to Yagami Bot!\nPili ka sa baba:"
    await update.message.reply_text(text, parse_mode="Markdown", reply_markup=main_menu())

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "buy":
        text = "🛒 *BUY PREMIUM*\n\nPrice: 50 GCash - 1 Month Premium\nPM @yagami para bumili."
        kb = [[InlineKeyboardButton("⬅️ BACK", callback_data="back")]]
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb))

    elif data == "tools":
        text = "🛠️ *TOOLS*\n\n1. Account Checker\n2. Proxy Checker\n3. ID Generator"
        kb = [[InlineKeyboardButton("⬅️ BACK", callback_data="back")]]
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb))

    elif data == "generate":
        text = "🎁 *ACCOUNT GENERATOR*\n\nPili ka ng gusto mo i-generate:"
        kb = [
            [InlineKeyboardButton("🎮 CODM", callback_data="gen_codm")],
            [InlineKeyboardButton("🧱 ROBLOX", callback_data="gen_roblox")],
            [InlineKeyboardButton("⬅️ BACK", callback_data="back")],
        ]
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb))

    elif data == "gen_codm":
        user = f"yagami{random.randint(1000,9999)}"
        pw = f"pass{random.randint(1000,9999)}"
        text = f"🎮 *CODM ACCOUNT*\n\nUser: `{user}`\nPass: `{pw}`\n\nEnjoy!"
        kb = [[InlineKeyboardButton("🔁 GENERATE ULIT", callback_data="gen_codm")],
              [InlineKeyboardButton("⬅️ BACK", callback_data="back")]]
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb))

    elif data == "gen_roblox":
        user = f"roblox{random.randint(1000,9999)}"
        pw = f"pass{random.randint(1000,9999)}"
        text = f"🧱 *ROBLOX ACCOUNT*\n\nUser: `{user}`\nPass: `{pw}`"
        kb = [[InlineKeyboardButton("🔁 GENERATE ULIT", callback_data="gen_roblox")],
              [InlineKeyboardButton("⬅️ BACK", callback_data="back")]]
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb))

    elif data == "redeem":
        text = "🎟️ *REDEEM*\n\nSend mo yung code mo dito, example: `/redeem ABC123`"
        kb = [[InlineKeyboardButton("⬅️ BACK", callback_data="back")]]
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb))

    elif data == "back":
        text = "🎁 *PREMIUM GENERATOR*\n\nWelcome to Yagami Bot!\nPili ka sa baba:"
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=main_menu())

if __name__ == "__main__":
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler))
    print("[BOOT] Starting bot...")
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    app.run_polling()
