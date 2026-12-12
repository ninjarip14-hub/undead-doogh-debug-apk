import json
import random
import re

from config import BASE_DIR
from services.utils import norm

ROUTES = []
CALLBACKS = {}

ALIASES = {
    "start": "شروع", "help": "راهنمای دبه دوغ", "doogh": "دوغ", "me": "دبه دوغ",
    "shop": "فروشگاه", "market": "بازار", "bank": "بانک", "tasks": "تسک",
    "top": "رتبه بندی", "games": "مینی گیم", "daily": "جایزه روزانه",
}


def route(pattern):
    rx = re.compile(pattern)

    def deco(fn):
        ROUTES.append((rx, fn))
        return fn
    return deco


def callback(prefix):
    def deco(fn):
        CALLBACKS[prefix] = fn
        return fn
    return deco


async def dispatch_text(update, context, text):
    t = norm(text)
    for rx, fn in ROUTES:
        m = rx.fullmatch(t)
        if m:
            await fn(update, context, m)
            return True
    return False


async def guard(update, parts, idx=2):
    q = update.callback_query
    try:
        ok = int(parts[idx]) == q.from_user.id
    except (IndexError, ValueError):
        ok = False
    if not ok:
        await q.answer("این دکمه مال تو نیست 😅", show_alert=True)
    return ok


async def say(update, text, **kw):
    return await update.effective_message.reply_html(text, disable_web_page_preview=True, **kw)


def reply_target(update):
    r = update.effective_message.reply_to_message
    if r and r.from_user and not r.from_user.is_bot:
        return r.from_user
    return None


def _stickers():
    try:
        return json.loads((BASE_DIR / "stickers.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


async def sticker(context, chat_id, key):
    ids = _stickers().get(key) or []
    if ids:
        try:
            await context.bot.send_sticker(chat_id, random.choice(ids))
        except Exception:
            pass
