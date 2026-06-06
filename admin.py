from telegram import Update
from telegram.ext import ContextTypes
from database import *
from setting import ADMIN_IDS
from features import emoji

def is_admin(user_id):
    return user_id in ADMIN_IDS

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("🚫 Unauthorized.")
        return
    text = (
        "👑 Admin Panel\n\n"
        "/stats - Bot statistics\n"
        "/genkey premium <key> - Create premium key\n"
        "/genkey credit <key> <amount> - Create credit key\n"
        "/broadcast <msg> - Send to all users\n"
        "/ban <user_id> <reason> - Ban user\n"
        "/unban <user_id> - Unban user\n"
        "/addcredits <user_id> <amount> - Add credits\n"
        "/addpremium <user_id> - Give premium"
    )
    await update.message.reply_text(text)

async def admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    stats = get_total_stats()
    msg = (
        f"📊 Bot Stats\n"
        f"👥 Users: {stats['total_users']}\n"
        f"⭐ Premium: {stats['premium_users']}\n"
        f"📇 Total generated: {stats['total_generated']}\n"
        f"📝 Logs: {stats['total_logs']}"
    )
    await update.message.reply_text(msg, parse_mode='HTML')

async def admin_genkey(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    args = context.args
    if len(args) < 2:
        await update.message.reply_text(
            "Usage:\n"
            "/genkey premium <key>  or  /genkey credit <key> <amount>"
        )
        return
    typ = args[0].lower()
    key = args[1].upper()
    if typ == "premium":
        ok = add_premium_key(key, update.effective_user.id)
        await update.message.reply_text(f"{'✅' if ok else '❌'} Premium key {key}")
    elif typ == "credit":
        if len(args) < 3:
            await update.message.reply_text("Usage: /genkey credit <key> <amount>")
            return
        amount = int(args[2])
        ok = add_credit_key(key, amount, update.effective_user.id)
        await update.message.reply_text(f"{'✅' if ok else '❌'} Credit key {key} for {amount} credits")
    else:
        await update.message.reply_text("Invalid type. Use 'premium' or 'credit'.")

async def admin_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    args = context.args
    if not args:
        await update.message.reply_text("Usage: /broadcast <message>")
        return
    msg = " ".join(args)
    await update.message.reply_text("Sending...")
    success, fail = broadcast_message_to_all_users(msg, context.bot)
    await update.message.reply_text(f"✅ Sent to {success} users, ❌ Failed: {fail}")

async def admin_ban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    args = context.args
    if len(args) < 2:
        await update.message.reply_text("Usage: /ban <user_id> <reason>")
        return
    target = int(args[0])
    reason = " ".join(args[1:])
    add_to_blacklist(target, reason, update.effective_user.id)
    await update.message.reply_text(f"✅ Banned {target}\nReason: {reason}")

async def admin_unban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    args = context.args
    if not args:
        await update.message.reply_text("Usage: /unban <user_id>")
        return
    target = int(args[0])
    remove_from_blacklist(target)
    await update.message.reply_text(f"✅ Unbanned {target}")

async def admin_addcredits(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    args = context.args
    if len(args) < 2:
        await update.message.reply_text("Usage: /addcredits <user_id> <amount>")
        return
    target = int(args[0])
    amount = int(args[1])
    update_credits(target, amount)
    await update.message.reply_text(f"✅ Added {amount} credits to {target}")

async def admin_addpremium(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    args = context.args
    if not args:
        await update.message.reply_text("Usage: /addpremium <user_id>")
        return
    target = int(args[0])
    set_premium(target, "admin_granted", update.effective_user.id)
    await update.message.reply_text(f"✅ User {target} is now premium.")