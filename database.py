from datetime import datetime
import sqlite3
from setting import DAILY_BONUS, REFERRAL_BONUS

DB_NAME = "bot_data.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        first_name TEXT,
        credits INTEGER DEFAULT 10,
        premium INTEGER DEFAULT 0,
        redeemed_key TEXT,
        total_generated INTEGER DEFAULT 0,
        join_date TEXT,
        last_daily TEXT,
        referred_by INTEGER DEFAULT NULL
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS premium_keys (
        key_text TEXT PRIMARY KEY,
        used INTEGER DEFAULT 0,
        used_by INTEGER DEFAULT NULL,
        created_by INTEGER DEFAULT NULL,
        created_date TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS credit_keys (
        key_text TEXT PRIMARY KEY,
        credits INTEGER DEFAULT 0,
        used INTEGER DEFAULT 0,
        used_by INTEGER DEFAULT NULL,
        created_by INTEGER DEFAULT NULL,
        created_date TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS blacklist (
        user_id INTEGER PRIMARY KEY,
        reason TEXT,
        banned_by INTEGER,
        banned_date TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS generation_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        type TEXT,
        timestamp TEXT
    )''')
    for key in ["PREMIUM2025", "GOLD123", "TESTKEY99"]:
        c.execute("INSERT OR IGNORE INTO premium_keys (key_text) VALUES (?)", (key,))
    credit_keys = [("CREDITS10", 10), ("CREDITS25", 25), ("CREDITS50", 50), ("FREECREDITS", 100)]
    for key, amt in credit_keys:
        c.execute("INSERT OR IGNORE INTO credit_keys (key_text, credits) VALUES (?, ?)", (key, amt))
    conn.commit()
    conn.close()

def get_user(user_id, username=None, first_name=None):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT credits, premium, total_generated, join_date, last_daily, referred_by FROM users WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    if row is None:
        join_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        c.execute("INSERT INTO users (user_id, username, first_name, credits, premium, join_date) VALUES (?, ?, ?, 10, 0, ?)",
                  (user_id, username, first_name, join_date))
        conn.commit()
        c.execute("SELECT credits, premium, total_generated, join_date, last_daily, referred_by FROM users WHERE user_id = ?", (user_id,))
        row = c.fetchone()
    conn.close()
    return {
        "credits": row[0],
        "premium": row[1],
        "total_generated": row[2],
        "join_date": row[3],
        "last_daily": row[4],
        "referred_by": row[5]
    }

def update_user(user_id, **kwargs):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    for key, value in kwargs.items():
        c.execute(f"UPDATE users SET {key} = ? WHERE user_id = ?", (value, user_id))
    conn.commit()
    conn.close()

def update_credits(user_id, delta):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE users SET credits = credits + ? WHERE user_id = ?", (delta, user_id))
    conn.commit()
    conn.close()

def increment_generated(user_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE users SET total_generated = total_generated + 1 WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

def log_generation(user_id, gen_type):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("INSERT INTO generation_logs (user_id, type, timestamp) VALUES (?, ?, ?)", (user_id, gen_type, timestamp))
    conn.commit()
    conn.close()

def is_premium(user_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT premium FROM users WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    conn.close()
    return row and row[0] == 1

def use_credits(user_id, amount=1):
    if is_premium(user_id):
        return True
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT credits FROM users WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    if row and row[0] >= amount:
        c.execute("UPDATE users SET credits = credits - ? WHERE user_id = ?", (amount, user_id))
        conn.commit()
        conn.close()
        return True
    conn.close()
    return False

def set_premium(user_id, key_text, admin_id=None):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE users SET premium = 1, redeemed_key = ? WHERE user_id = ?", (key_text, user_id))
    c.execute("UPDATE premium_keys SET used = 1, used_by = ? WHERE key_text = ?", (user_id, key_text))
    if admin_id:
        c.execute("UPDATE premium_keys SET created_by = ? WHERE key_text = ?", (admin_id, key_text))
    conn.commit()
    conn.close()

def add_premium_key(key_text, admin_id=None):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    created_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("INSERT OR IGNORE INTO premium_keys (key_text, created_by, created_date) VALUES (?, ?, ?)",
              (key_text, admin_id, created_date))
    conn.commit()
    conn.close()
    return c.rowcount > 0

def add_credit_key(key_text, credits, admin_id=None):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    created_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("INSERT OR IGNORE INTO credit_keys (key_text, credits, created_by, created_date) VALUES (?, ?, ?, ?)",
              (key_text, credits, admin_id, created_date))
    conn.commit()
    conn.close()
    return c.rowcount > 0

def redeem_credits(user_id, key_text):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT credits, used FROM credit_keys WHERE key_text = ?", (key_text,))
    row = c.fetchone()
    if not row:
        conn.close()
        return False, "Invalid credit key."
    if row[1] == 1:
        conn.close()
        return False, "Key already used."
    credits_amount = row[0]
    c.execute("UPDATE credit_keys SET used = 1, used_by = ? WHERE key_text = ?", (user_id, key_text))
    update_credits(user_id, credits_amount)
    conn.commit()
    conn.close()
    return True, f"Successfully redeemed {credits_amount} credits!"

def claim_daily_bonus(user_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT last_daily FROM users WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    if row and row[0]:
        last_date = datetime.strptime(row[0], "%Y-%m-%d").date()
        today = datetime.now().date()
        if last_date == today:
            conn.close()
            return False, "You already claimed today's bonus. Come back tomorrow!", 0
    today_str = datetime.now().strftime("%Y-%m-%d")
    c.execute("UPDATE users SET credits = credits + ?, last_daily = ? WHERE user_id = ?", (DAILY_BONUS, today_str, user_id))
    conn.commit()
    conn.close()
    return True, f"You received {DAILY_BONUS} credits!", DAILY_BONUS

def add_referral(user_id, referrer_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT referred_by FROM users WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    if row and row[0] is None:
        c.execute("UPDATE users SET referred_by = ? WHERE user_id = ?", (referrer_id, user_id))
        c.execute("UPDATE users SET credits = credits + ? WHERE user_id = ?", (REFERRAL_BONUS, referrer_id))
        conn.commit()
        conn.close()
        return True, f"Referrer got {REFERRAL_BONUS} credits!"
    conn.close()
    return False, "User already has a referrer."

def get_leaderboard(limit=10):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT user_id, username, first_name, total_generated, credits FROM users ORDER BY total_generated DESC LIMIT ?", (limit,))
    rows = c.fetchall()
    conn.close()
    return rows

def get_user_profile(user_id):
    user = get_user(user_id)
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM generation_logs WHERE user_id = ?", (user_id,))
    total_logs = c.fetchone()[0]
    conn.close()
    return {
        "credits": user["credits"],
        "premium": user["premium"],
        "total_generated": user["total_generated"],
        "join_date": user["join_date"],
        "total_logs": total_logs
    }

def get_total_stats():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM users")
    total_users = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM users WHERE premium = 1")
    premium_users = c.fetchone()[0]
    c.execute("SELECT SUM(total_generated) FROM users")
    total_generated = c.fetchone()[0] or 0
    c.execute("SELECT COUNT(*) FROM generation_logs")
    total_logs = c.fetchone()[0]
    conn.close()
    return {
        "total_users": total_users,
        "premium_users": premium_users,
        "total_generated": total_generated,
        "total_logs": total_logs
    }

def is_blacklisted(user_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT user_id FROM blacklist WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    conn.close()
    return row is not None

def add_to_blacklist(user_id, reason, admin_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    banned_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("INSERT OR REPLACE INTO blacklist (user_id, reason, banned_by, banned_date) VALUES (?, ?, ?, ?)",
              (user_id, reason, admin_id, banned_date))
    conn.commit()
    conn.close()

def remove_from_blacklist(user_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM blacklist WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

def broadcast_message_to_all_users(message, bot):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT user_id FROM users")
    users = c.fetchall()
    conn.close()
    success = 0
    fail = 0
    for user in users:
        try:
            # Remove parse_mode='HTML' – send as plain text
            bot.send_message(chat_id=user[0], text=message)
            success += 1
        except Exception as e:
            print(f"Failed to send to {user[0]}: {e}")
            fail += 1
    return success, fail