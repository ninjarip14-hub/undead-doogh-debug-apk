import html
import re
from datetime import datetime, timedelta

_MAP = str.maketrans({
    "ي": "ی", "ك": "ک", "ة": "ه", "ۀ": "ه", "أ": "ا", "إ": "ا", "ؤ": "و",
    "۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4", "۵": "5", "۶": "6", "۷": "7", "۸": "8", "۹": "9",
    "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4", "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
})


def norm(text: str) -> str:
    text = text.translate(_MAP).replace("\u200c", " ")
    text = re.sub(r"[\u200d\u200e\u200f\u064b-\u0652]", "", text)
    text = re.sub(r"\s+", " ", text).strip(" .!؟?،,")
    return text.lower()


def esc(s) -> str:
    return html.escape(str(s or ""))


def fmt(n) -> str:
    return f"{int(n):,}"


def bar(cur, mx, n=10) -> str:
    mx = max(1, mx)
    f = max(0, min(n, round(n * cur / mx)))
    return "▰" * f + "▱" * (n - f)


def dur(sec) -> str:
    sec = max(0, int(sec))
    h, r = divmod(sec, 3600)
    m, s = divmod(r, 60)
    parts = []
    if h:
        parts.append(f"{h} ساعت")
    if m:
        parts.append(f"{m} دقیقه")
    if s and not h:
        parts.append(f"{s} ثانیه")
    return " و ".join(parts) or "۰ ثانیه"


def _tehran_now():
    return datetime.utcnow() + timedelta(hours=3, minutes=30)


def today() -> str:
    return _tehran_now().strftime("%Y-%m-%d")


def yesterday() -> str:
    return (_tehran_now() - timedelta(days=1)).strftime("%Y-%m-%d")


def mention(row) -> str:
    return f'<a href="tg://user?id={row["user_id"]}">{esc(row["name"])}</a>'
