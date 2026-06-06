import re
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from database import *
from card_utils import *
from setting import DAILY_BONUS, REFERRAL_BONUS, MAX_BULK

# ------------------- Emojis -------------------
def emoji(name):
    emojis = {
        "wcat": "🐱", "bcat": "🐈", "tg": "🔧", "fcar": "💳",
        "ebat": "❌", "sig": "✨", "fairy": "🪄", "wbat": "💰",
        "bfire": "🔥", "wfire": "🔥", "hfire": "⭐", "home": "🏠",
        "back": "🔙", "check": "✅", "cross": "❌", "star": "⭐",
        "daily": "📅", "refer": "👥", "leader": "🏆", "profile": "👤"
    }
    return emojis.get(name, "🔹")

# ------------------- Main Menu -------------------
async def show_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE, edit: bool = False):
    user_id = update.effective_user.id
    get_user(user_id, update.effective_user.username, update.effective_user.first_name)
    intro = (
        f"{emoji('wcat')} <b>Ultimate Card Generator Bot</b> {emoji('bcat')}\n\n"
        f"<i>Generate Mod10‑valid test cards for payment testing.</i>\n\n"
        f"{emoji('fcar')} Use buttons below.\n\n"
        f"<b>Dev - @lessfame</b>"
    )
    keyboard = [
        [InlineKeyboardButton(f"{emoji('sig')} BIN → CC", callback_data="menu_bin2cc"),
         InlineKeyboardButton(f"{emoji('fairy')} Random CC", callback_data="menu_random_brand")],
        [InlineKeyboardButton(f"{emoji('bfire')} Generate BINs", callback_data="menu_gen_bins"),
         InlineKeyboardButton(f"{emoji('wbat')} Credits", callback_data="menu_credits")],
        [InlineKeyboardButton(f"{emoji('star')} Premium", callback_data="menu_premium"),
         InlineKeyboardButton(f"{emoji('daily')} Daily Bonus", callback_data="menu_daily")],
        [InlineKeyboardButton(f"{emoji('refer')} Referral", callback_data="menu_referral"),
         InlineKeyboardButton(f"{emoji('leader')} Leaderboard", callback_data="menu_leaderboard")],
        [InlineKeyboardButton(f"{emoji('profile')} Profile", callback_data="menu_profile"),
         InlineKeyboardButton(f"{emoji('sig')} Redeem", callback_data="menu_redeem")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    if edit and update.callback_query:
        await update.callback_query.edit_message_text(intro, reply_markup=reply_markup, parse_mode='HTML')
    else:
        await update.message.reply_text(intro, reply_markup=reply_markup, parse_mode='HTML')

# ------------------- Credits, Premium, Redeem -------------------
async def show_credits(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user = get_user(user_id)
    premium_status = "✅ Yes" if user["premium"] else "❌ No"
    msg = f"{emoji('wbat')} <b>Your Balance</b>\n\n💰 Credits: <code>{user['credits']}</code>\n⭐ Premium: {premium_status}\n\nEach generation = 1 credit.\nPremium = Unlimited free generations."
    keyboard = [
        [InlineKeyboardButton(f"{emoji('back')} Back", callback_data="go_home")],
        [InlineKeyboardButton("🎁 Redeem Credits", callback_data="menu_redeem_credits")]
    ]
    await update.callback_query.edit_message_text(msg, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')

async def show_premium(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = f"{emoji('star')} <b>Premium Benefits</b>\n\n✅ Unlimited card generation\n✅ No credit deduction\n✅ Priority support\n\n<b>Redeem Premium:</b>\n<code>/redeem KEY</code>\n\nKeys: PREMIUM2025, GOLD123"
    keyboard = [[InlineKeyboardButton(f"{emoji('back')} Back", callback_data="go_home")]]
    await update.callback_query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')

async def redeem_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        f"{emoji('sig')} <b>Redeem Codes</b>\n\n"
        "<b>Premium Access (Unlimited):</b>\n"
        "<code>/redeem PREMIUM2025</code>\n"
        "<code>/redeem GOLD123</code>\n\n"
        "<b>Credit Codes (Add Credits):</b>\n"
        "<code>/redeemcredits CREDITS10</code> → +10 credits\n"
        "<code>/redeemcredits CREDITS25</code> → +25 credits\n"
        "<code>/redeemcredits CREDITS50</code> → +50 credits\n"
        "<code>/redeemcredits FREECREDITS</code> → +100 credits\n\n"
        "Keys are case-sensitive."
    )
    keyboard = [[InlineKeyboardButton(f"{emoji('back')} Back", callback_data="go_home")]]
    await update.callback_query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')

async def redeem_credits_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        f"{emoji('wbat')} <b>Redeem Credits</b>\n\n"
        "Use: <code>/redeemcredits &lt;key&gt;</code>\n\n"
        "<b>Available Keys:</b>\n"
        "• CREDITS10 → 10 credits\n"
        "• CREDITS25 → 25 credits\n"
        "• CREDITS50 → 50 credits\n"
        "• FREECREDITS → 100 credits\n\n"
        "Example: /redeemcredits CREDITS10"
    )
    keyboard = [[InlineKeyboardButton(f"{emoji('back')} Back", callback_data="menu_credits")]]
    await update.callback_query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')

# ------------------- Daily Bonus -------------------
async def daily_bonus(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    success, msg, amount = claim_daily_bonus(user_id)
    if success:
        new_credits = get_user(user_id)['credits']
        await update.callback_query.edit_message_text(f"{emoji('daily')} <b>Daily Bonus</b>\n\n{msg}\n\n💰 New balance: {new_credits} credits", parse_mode='HTML')
    else:
        keyboard = [[InlineKeyboardButton(f"{emoji('back')} Back", callback_data="go_home")]]
        await update.callback_query.edit_message_text(f"{emoji('daily')} <b>Daily Bonus</b>\n\n{msg}", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')

# ------------------- Referral -------------------
async def referral_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user = get_user(user_id)
    bot_username = context.bot.username
    link = f"https://t.me/{bot_username}?start=ref_{user_id}"
    msg = (
        f"{emoji('refer')} <b>Referral System</b>\n\n"
        f"Invite friends – earn {REFERRAL_BONUS} credits per referral!\n\n"
        f"<b>Your Link:</b>\n<code>{link}</code>\n\n"
        f"<b>Referred By:</b> {user['referred_by'] if user['referred_by'] else 'None'}"
    )
    keyboard = [[InlineKeyboardButton(f"{emoji('back')} Back", callback_data="go_home")]]
    await update.callback_query.edit_message_text(msg, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')

async def handle_referral(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.args and len(context.args) > 0:
        arg = context.args[0]
        if arg.startswith("ref_"):
            referrer_id = int(arg.split("_")[1])
            user_id = update.effective_user.id
            if user_id != referrer_id:
                success, msg = add_referral(user_id, referrer_id)
                if success:
                    await update.message.reply_text(f"{emoji('check')} {msg}", parse_mode='HTML')

# ------------------- Leaderboard -------------------
async def leaderboard_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    top = get_leaderboard(10)
    if not top:
        msg = f"{emoji('leader')} <b>Leaderboard</b>\n\nNo data yet. Start generating!"
    else:
        lines = []
        for i, (uid, uname, fname, gen, cred) in enumerate(top, 1):
            name = uname or fname or str(uid)
            medal = "🥇" if i==1 else "🥈" if i==2 else "🥉" if i==3 else "📌"
            lines.append(f"{medal} {i}. <b>{name[:15]}</b> | Generated: {gen} | 💰 {cred}")
        msg = f"{emoji('leader')} <b>Top 10 Users</b>\n\n" + "\n".join(lines)
    keyboard = [[InlineKeyboardButton(f"{emoji('back')} Back", callback_data="go_home")]]
    await update.callback_query.edit_message_text(msg, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')

# ------------------- Profile -------------------
async def profile_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    prof = get_user_profile(user_id)
    premium = "✅ Yes" if prof["premium"] else "❌ No"
    msg = (
        f"{emoji('profile')} <b>Your Profile</b>\n\n"
        f"🆔 User ID: <code>{user_id}</code>\n"
        f"💰 Credits: {prof['credits']}\n"
        f"⭐ Premium: {premium}\n"
        f"📊 Total Generated: {prof['total_generated']}\n"
        f"📅 Joined: {prof['join_date'][:10] if prof['join_date'] else 'N/A'}\n\n"
        f"Each generation = 1 credit | Premium = unlimited"
    )
    keyboard = [[InlineKeyboardButton(f"{emoji('back')} Back", callback_data="go_home")]]
    await update.callback_query.edit_message_text(msg, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')

# ------------------- BIN → CC -------------------
async def bin2cc_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [[InlineKeyboardButton(f"{emoji('back')} Back", callback_data="go_home")]]
    await update.callback_query.edit_message_text("Send me the BIN (first 6-8 digits):", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
    context.user_data['awaiting_bin'] = True

async def bin2cc_receive_bin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get('awaiting_bin'):
        return
    user_id = update.effective_user.id
    bin_text = update.message.text.strip()
    bin_clean = re.sub(r'\D', '', bin_text)
    if len(bin_clean) < 6:
        await update.message.reply_text(f"{emoji('ebat')} Invalid BIN. Must be at least 6 digits.", parse_mode='HTML')
        context.user_data['awaiting_bin'] = False
        return
    if not use_credits(user_id, 1):
        await update.message.reply_text(f"{emoji('ebat')} Insufficient credits! Need 1 credit.", parse_mode='HTML')
        context.user_data['awaiting_bin'] = False
        return
    try:
        card = generate_card_from_bin(bin_clean)
        increment_generated(user_id)
        log_generation(user_id, f"bin2cc_{bin_clean[:6]}")
        msg = (
            f"{emoji('sig')} <b>Generated Card</b>\n\n"
            f"💳 <code>{format_card_number(card['number'])}</code>\n"
            f"📅 Exp: <code>{card['expiry']}</code>\n"
            f"🔑 CVV: <code>{card['cvv']}</code>\n"
            f"🏷️ Brand: {card['brand']}\n\n"
            f"⚠️ Test only | 🔹 1 credit deducted"
        )
    except Exception as e:
        msg = f"{emoji('ebat')} Error: {str(e)}"
    keyboard = [[InlineKeyboardButton(f"{emoji('home')} Main Menu", callback_data="go_home")]]
    await update.message.reply_text(msg, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
    context.user_data['awaiting_bin'] = False

# ------------------- Random CC -------------------
async def random_brand_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("Visa", callback_data="randombrand|Visa"),
         InlineKeyboardButton("Mastercard", callback_data="randombrand|Mastercard")],
        [InlineKeyboardButton("Amex", callback_data="randombrand|Amex"),
         InlineKeyboardButton("Discover", callback_data="randombrand|Discover"),
         InlineKeyboardButton("RuPay", callback_data="randombrand|RuPay")],
        [InlineKeyboardButton(f"{emoji('back')} Back", callback_data="go_home")]
    ]
    await update.callback_query.edit_message_text("Select brand for random cards:", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')

async def random_quantity_selection(update: Update, context: ContextTypes.DEFAULT_TYPE, brand: str):
    context.user_data['random_brand'] = brand
    keyboard = [
        [InlineKeyboardButton("1", callback_data="randomqty|1"), InlineKeyboardButton("2", callback_data="randomqty|2"), InlineKeyboardButton("3", callback_data="randomqty|3")],
        [InlineKeyboardButton("4", callback_data="randomqty|4"), InlineKeyboardButton("5", callback_data="randomqty|5"), InlineKeyboardButton("6", callback_data="randomqty|6")],
        [InlineKeyboardButton("7", callback_data="randomqty|7"), InlineKeyboardButton("8", callback_data="randomqty|8"), InlineKeyboardButton("9", callback_data="randomqty|9")],
        [InlineKeyboardButton("10", callback_data="randomqty|10"), InlineKeyboardButton("15", callback_data="randomqty|15"), InlineKeyboardButton("20", callback_data="randomqty|20")],
        [InlineKeyboardButton(f"{emoji('back')} Back", callback_data="back_to_random_brand")]
    ]
    await update.callback_query.edit_message_text(f"Brand: <b>{brand}</b>\n\nHow many cards? (Max {MAX_BULK})", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')

async def generate_random_cards(update: Update, context: ContextTypes.DEFAULT_TYPE, quantity: int):
    user_id = update.effective_user.id
    brand = context.user_data.get('random_brand')
    if not brand:
        await update.callback_query.edit_message_text("Session expired. Start over.")
        return
    if quantity > MAX_BULK:
        await update.callback_query.edit_message_text(f"Max {MAX_BULK} cards per generation.")
        return
    if not use_credits(user_id, quantity):
        await update.callback_query.edit_message_text(f"Insufficient credits! Need {quantity} credits.")
        return
    cards = [generate_test_card(brand) for _ in range(quantity)]
    for _ in range(quantity):
        increment_generated(user_id)
        log_generation(user_id, f"random_{brand}")
    lines = []
    for i, c in enumerate(cards, 1):
        lines.append(f"{i}. <code>{format_card_number(c['number'])}</code> | Exp: <code>{c['expiry']}</code> | CVV: <code>{c['cvv']}</code>")
    msg = f"{emoji('fairy')} <b>{quantity} Random Card(s) for {brand}</b>\n\n" + "\n".join(lines) + "\n\n⚠️ Test only"
    keyboard = [[InlineKeyboardButton(f"{emoji('home')} Main Menu", callback_data="go_home")]]
    await update.callback_query.edit_message_text(msg, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
    context.user_data.pop('random_brand', None)

# ------------------- Generate BINs -------------------
async def bin_generation_flow(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("Visa", callback_data="binbrand|Visa"),
         InlineKeyboardButton("Mastercard", callback_data="binbrand|Mastercard")],
        [InlineKeyboardButton("Amex", callback_data="binbrand|Amex"),
         InlineKeyboardButton("Discover", callback_data="binbrand|Discover"),
         InlineKeyboardButton("RuPay", callback_data="binbrand|RuPay")],
        [InlineKeyboardButton(f"{emoji('back')} Back", callback_data="go_home")]
    ]
    await update.callback_query.edit_message_text("Select brand to generate BINs:", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')

async def bin_brand_selected(update: Update, context: ContextTypes.DEFAULT_TYPE, brand: str):
    context.user_data['bin_gen_brand'] = brand
    keyboard = [
        [InlineKeyboardButton("1", callback_data="binqty|1"), InlineKeyboardButton("2", callback_data="binqty|2"), InlineKeyboardButton("3", callback_data="binqty|3")],
        [InlineKeyboardButton("4", callback_data="binqty|4"), InlineKeyboardButton("5", callback_data="binqty|5"), InlineKeyboardButton("6", callback_data="binqty|6")],
        [InlineKeyboardButton("7", callback_data="binqty|7"), InlineKeyboardButton("8", callback_data="binqty|8"), InlineKeyboardButton("9", callback_data="binqty|9")],
        [InlineKeyboardButton("10", callback_data="binqty|10"), InlineKeyboardButton("15", callback_data="binqty|15"), InlineKeyboardButton("20", callback_data="binqty|20")],
        [InlineKeyboardButton(f"{emoji('back')} Back", callback_data="back_to_bin_brand")]
    ]
    await update.callback_query.edit_message_text(f"Brand: <b>{brand}</b>\n\nHow many BINs? (Max {MAX_BULK})", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')

async def generate_bins_result(update: Update, context: ContextTypes.DEFAULT_TYPE, quantity: int):
    user_id = update.effective_user.id
    brand = context.user_data.get('bin_gen_brand')
    if not brand:
        await update.callback_query.edit_message_text("Session expired.")
        return
    if quantity > MAX_BULK:
        await update.callback_query.edit_message_text(f"Max {MAX_BULK} BINs.")
        return
    if not use_credits(user_id, quantity):
        await update.callback_query.edit_message_text(f"Insufficient credits! Need {quantity} credits.")
        return
    bins = [generate_bin(brand) for _ in range(quantity)]
    for _ in range(quantity):
        increment_generated(user_id)
        log_generation(user_id, f"bin_gen_{brand}")
    result_lines = []
    for i, b in enumerate(bins, 1):
        result_lines.append(f"{i}. <code>{b}</code>")
    msg = f"{emoji('bfire')} <b>{quantity} BIN(s) for {brand}</b>\n\n" + "\n".join(result_lines) + "\n\n⚠️ Test only"
    keyboard = [[InlineKeyboardButton(f"{emoji('home')} Main Menu", callback_data="go_home")]]
    await update.callback_query.edit_message_text(msg, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='HTML')
    context.user_data.pop('bin_gen_brand', None)

async def back_to_random_brand(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await random_brand_selection(update, context)

async def back_to_bin_brand(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await bin_generation_flow(update, context)