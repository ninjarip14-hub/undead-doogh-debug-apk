import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("DOOGH_DB_PATH", str(BASE_DIR / "data" / "doogh.db")))
ENV_PATH = BASE_DIR / ".env"

# ---------- دبه و جمع‌آوری ----------
COLLECT_COOLDOWN = 300            # هر ۵ دقیقه
COLLECT_RANGE = (8, 25)           # لیتر
BASE_CAPACITY = 50
CAPACITY_STEP = 50
START_POINTS = 100


def upgrade_cost(level: int) -> int:
    return int(200 * (1.6 ** level))


# ---------- خرید دوغ ----------
DAILY_BUY_LIMIT = 40              # لیتر در روز
BUY_PRICE = 8                     # دوغ پوینت برای هر لیتر

# ---------- دزدی و حمله ----------
STEAL_COOLDOWN = 1200
STEAL_CHANCE = 0.6
STEAL_FINE = 30
STEAL_MIN_VICTIM = 10
ATTACK_DAILY_LIMIT = 3
LAUNDER_RATE = 0.55
LAUNDER_BUST = 0.15

# ---------- بانک ----------
ACCOUNT_FEE = 500
TRANSFER_FEE_PCT = 2
MIN_TRANSFER = 10
LITER_TRANSFER_LOSS_PCT = 5

# ---------- بازی ----------
BET_MIN = 10
BET_MAX = 1000

# ---------- وسایل ----------
ITEMS = {
    "mask":    dict(name="نقاب دزدی", emoji="🥷", price=120,
                    desc="برای هر بار دزدی لازمه و بعد از استفاده مصرف میشه"),
    "hammer":  dict(name="سوراخ‌کن دبه", emoji="🔨", price=150,
                    desc="برای حمله به دبه بقیه؛ هر بار مصرف میشه"),
    "shield":  dict(name="سپر دبه", emoji="🛡️", price=200,
                    desc="۶ ساعت دبه‌ت از دزدی و حمله امنه"),
    "cow":     dict(name="گاو طلایی", emoji="🐄", price=250,
                    desc="۲۴ ساعت دوغ‌گیری‌هات ۵۰٪ بیشتر میشه"),
    "machine": dict(name="ماشین انتقال دوغ", emoji="🚚", price=600,
                    desc="یک‌بار بخر، همیشه بتونی دوغ بدی به بقیه"),
}
SHIELD_HOURS = 6
COW_HOURS = 24

# ---------- تسک‌ها: کلید: (متن، هدف، جایزه) ----------
TASKS = {
    "collect": ("🥛 ۵ بار دوغ بگیر", 5, 40),
    "sell":    ("💰 یک بار دوغ بفروش", 1, 25),
    "game":    ("🎮 ۳ بار مینی‌گیم بازی کن", 3, 50),
    "steal":   ("🥷 یک بار دوغ بدزد (حتی ناموفق)", 1, 60),
    "buy":     ("🛒 یک بار دوغ بخر", 1, 20),
}
ALL_TASKS_BONUS = 100

LEVEL_TITLES = ["🪣 دبه حلبی", "🛢️ دبه پلاستیکی", "🏺 خمره سفالی", "🛢️ بشکه فلزی",
                "🚰 مخزن دوغ", "🏭 کارخانه دوغ", "👑 امپراطور دوغ"]


def get_token() -> str:
    """Android build: token is supplied securely by the Android foreground service."""
    token = os.environ.get("BOT_TOKEN", "").strip()
    if not token or ":" not in token:
        raise RuntimeError("توکن ربات تنظیم نشده است.")
    return token
