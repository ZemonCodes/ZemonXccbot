import re
import logging
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

from setting import BOT_TOKEN, ADMIN_IDS
from database import init_db, is_blacklisted, use_credits, set_premium, get_user, claim_daily_bonus, add_referral, get_user_profile, increment_generated, log_generation
from card_utils import mod10_validate, format_card_number, generate_card_from_bin, generate_test_card, generate_bin
from features import *
from admin import *

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    handlers=[logging.FileHandler('bot.log'), logging.StreamHandler()])
logger = logging.getLogger(__name__)

# ------------------- User Commands -------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if is_blacklisted(user_id):
        await update.message.reply_text("🚫 You are blacklisted.", parse_mode='HTML')
        return
    await handle_referral(update, context)
    await show_main_menu(update, context, edit=False)
    logger.info(f"User {user_id} started bot")

async def credits_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if is_blacklisted(user_id):
        return
    user = get_user(user_id)
    await update.message.reply_text(f"💰 Credits: {user['credits']}\n⭐ Premium: {'Yes' if user['premium'] else 'No'}", parse_mode='HTML')

async def daily_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if is_blacklisted(user_id):
        return
    success, msg, _ = claim_daily_bonus(user_id)
    await update.message.reply_text(msg, parse_mode='HTML')

async def profile_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if is_blacklisted(user_id):
        return
    prof = get_user_profile(user_id)
    user = get_user(user_id)
    txt = f"👤 Profile\n🆔 {user_id}\n💰 Credits: {prof['credits']}\n⭐ Premium: {'Yes' if prof['premium'] else 'No'}\n📊 Total Generated: {prof['total_generated']}\n📅 Joined: {prof['join_date'][:10] if prof['join_date'] else 'N/A'}"
    await update.message.reply_text(txt, parse_mode='HTML')

async def leaderboard_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if is_blacklisted(user_id):
        return
    top = get_leaderboard(10)
    if not top:
        await update.message.reply_text("No data yet.", parse_mode='HTML')
        return
    lines = []
    for i, (uid, uname, fname, gen, cred) in enumerate(top, 1):
        name = uname or fname or str(uid)
        medal = "🥇" if i==1 else "🥈" if i==2 else "🥉" if i==3 else "📌"
        lines.append(f"{medal} {i}. {name[:15]} | Gen: {gen} | 💰 {cred}")
    await update.message.reply_text("🏆 Leaderboard\n" + "\n".join(lines), parse_mode='HTML')

async def redeem_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if is_blacklisted(user_id):
        return
    args = context.args
    if not args:
        await update.message.reply_text("Usage: /redeem <key>", parse_mode='HTML')
        return
    key = args[0].upper()
    import sqlite3
    from database import DB_NAME
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT used FROM premium_keys WHERE key_text = ?", (key,))
    row = c.fetchone()
    conn.close()
    if not row:
        await update.message.reply_text("❌ Invalid premium key.", parse_mode='HTML')
        return
    if row[0] == 1:
        await update.message.reply_text("❌ Key already used.", parse_mode='HTML')
        return
    set_premium(user_id, key)
    await update.message.reply_text("🎉 Premium activated! Unlimited free generations.", parse_mode='HTML')
    logger.info(f"User {user_id} redeemed premium key {key}")

async def redeemcredits_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if is_blacklisted(user_id):
        return
    args = context.args
    if not args:
        await update.message.reply_text("Usage: /redeemcredits <key>", parse_mode='HTML')
        return
    key = args[0].upper()
    from database import redeem_credits
    success, msg = redeem_credits(user_id, key)
    await update.message.reply_text(msg, parse_mode='HTML')

async def mod10_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if is_blacklisted(user_id):
        return
    args = context.args
    if not args:
        await update.message.reply_text("Usage: /mod10 <card_number>", parse_mode='HTML')
        return
    card = args[0]
    valid = mod10_validate(card)
    formatted = format_card_number(card)
    await update.message.reply_text(f"Card: {formatted}\nMod10: {'✅ VALID' if valid else '❌ INVALID'}", parse_mode='HTML')

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt = (
        "🤖 Commands:\n"
        "/start - Main menu\n/credits - Balance\n/daily - Claim bonus\n/profile - Your stats\n"
        "/leaderboard - Top users\n/mod10 <card> - Validate\n/redeem <key> - Premium\n"
        "/redeemcredits <key> - Add credits\n/help - This"
    )
    await update.message.reply_text(txt, parse_mode='HTML')

# ------------------- Callback Handler -------------------
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user_id = query.from_user.id
    if is_blacklisted(user_id):
        await query.edit_message_text("🚫 Blacklisted.", parse_mode='HTML')
        return
    # Home
    if data == "go_home":
        await show_main_menu(update, context, edit=True)
        return
    # Credits, Premium, Redeem
    if data == "menu_credits":
        await show_credits(update, context)
        return
    if data == "menu_premium":
        await show_premium(update, context)
        return
    if data == "menu_redeem":
        await redeem_prompt(update, context)
        return
    if data == "menu_redeem_credits":
        await redeem_credits_prompt(update, context)
        return
    # Daily, Referral, Leaderboard, Profile
    if data == "menu_daily":
        await daily_bonus(update, context)
        return
    if data == "menu_referral":
        await referral_menu(update, context)
        return
    if data == "menu_leaderboard":
        await leaderboard_menu(update, context)
        return
    if data == "menu_profile":
        await profile_menu(update, context)
        return
    # BIN → CC
    if data == "menu_bin2cc":
        await bin2cc_start(update, context)
        return
    # Random CC
    if data == "menu_random_brand":
        await random_brand_selection(update, context)
        return
    if data.startswith("randombrand|"):
        brand = data.split("|")[1]
        await random_quantity_selection(update, context, brand)
        return
    if data.startswith("randomqty|"):
        qty = int(data.split("|")[1])
        await generate_random_cards(update, context, qty)
        return
    if data == "back_to_random_brand":
        await back_to_random_brand(update, context)
        return
    # Generate BINs
    if data == "menu_gen_bins":
        await bin_generation_flow(update, context)
        return
    if data.startswith("binbrand|"):
        brand = data.split("|")[1]
        await bin_brand_selected(update, context, brand)
        return
    if data.startswith("binqty|"):
        qty = int(data.split("|")[1])
        await generate_bins_result(update, context, qty)
        return
    if data == "back_to_bin_brand":
        await back_to_bin_brand(update, context)
        return
    # Fallback
    await query.edit_message_text("Unknown option. Use /start")

# ------------------- Message Handler -------------------
async def handle_text_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if is_blacklisted(user_id):
        await update.message.reply_text("🚫 Blacklisted.", parse_mode='HTML')
        return
    if context.user_data.get('awaiting_bin'):
        await bin2cc_receive_bin(update, context)
        return
    await show_main_menu(update, context, edit=False)

# ------------------- Error Handler -------------------
async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.error(f"Update {update} caused error {context.error}")
    try:
        if update and update.effective_user:
            await update.message.reply_text("⚠️ An error occurred. Please try again later.", parse_mode='HTML')
    except:
        pass

# ------------------- Admin Command Wrappers -------------------
async def admin_stats_handler(update, context): await admin_stats(update, context)
async def admin_genkey_handler(update, context): await admin_genkey(update, context)
async def admin_broadcast_handler(update, context): await admin_broadcast(update, context)
async def admin_ban_handler(update, context): await admin_ban(update, context)
async def admin_unban_handler(update, context): await admin_unban(update, context)
async def admin_addcredits_handler(update, context): await admin_addcredits(update, context)
async def admin_addpremium_handler(update, context): await admin_addpremium(update, context)

# ------------------- Main -------------------
def main():
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()
    # User commands
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("credits", credits_command))
    app.add_handler(CommandHandler("daily", daily_command))
    app.add_handler(CommandHandler("profile", profile_command))
    app.add_handler(CommandHandler("leaderboard", leaderboard_command))
    app.add_handler(CommandHandler("redeem", redeem_command))
    app.add_handler(CommandHandler("redeemcredits", redeemcredits_command))
    app.add_handler(CommandHandler("mod10", mod10_command))
    # Admin commands
    app.add_handler(CommandHandler("admin", admin_panel))
    app.add_handler(CommandHandler("stats", admin_stats_handler))
    app.add_handler(CommandHandler("genkey", admin_genkey_handler))
    app.add_handler(CommandHandler("broadcast", admin_broadcast_handler))
    app.add_handler(CommandHandler("ban", admin_ban_handler))
    app.add_handler(CommandHandler("unban", admin_unban_handler))
    app.add_handler(CommandHandler("addcredits", admin_addcredits_handler))
    app.add_handler(CommandHandler("addpremium", admin_addpremium_handler))
    # Handlers
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_input))
    app.add_error_handler(error_handler)

    print("="*50)
    print("🤖 Bot is running perfectly!")
    print("✅ All features except BIN Lookup are integrated")
    print("✅ BIN→CC, Random CC, Generate BINs working")
    print("✅ Premium, Credits, Referral, Leaderboard, Profile")
    print("✅ BIN Lookup removed as requested")
    print("="*50)
    app.run_polling()

if __name__ == "__main__":
    main()