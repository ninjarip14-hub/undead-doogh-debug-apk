import time

from config import *
from handlers.doogh import level_title
from handlers.router import route, say, reply_target
from services import db, economy as eco
from services.utils import bar, dur, esc, fmt, mention


def profile_text(u):
    cap = eco.capacity(u)
    used = u["liters"] + u["dirty"]
    now = time.time()
    status = []
    if eco.shielded(u):
        status.append(f"🛡️ سپر ({dur(u['shield_until'] - now)})")
    if eco.boosted(u):
        status.append(f"🐄 گاو طلایی ({dur(u['boost_until'] - now)})")
    uname = f"@{esc(u['username'])}" if u["username"] else "—"
    return (f"🪪🥛 <b>دبه دوغ {esc(u['name'])}</b>\n━━━━━━━━━━━━━━\n"
            f"🏷️ {uname}\n"
            f"{level_title(u)} (سطح {u['level']})\n"
            f"🪣 {bar(used, cap)} <b>{used}/{cap}</b>\n"
            f"🥛 دوغ تمیز: <b>{u['liters']}</b>  |  🕳️ کثیف: <b>{u['dirty']}</b>\n"
            f"💰 دوغ پوینت: <b>{fmt(u['points'])}</b>\n"
            f"🏆 رتبه: <b>{eco.rank_of(u)}</b>\n"
            f"🏦 حساب: {'<code>' + u['account'] + '</code>' if u['account'] else 'ندارد'}\n"
            f"🎒 🥷×{u['masks']}  🔨×{u['hammers']}  🚚×{u['machine']}\n"
            f"📊 برد: {u['wins']} | باخت: {u['losses']} | دزدی موفق: {u['steals']}\n"
            f"🥛 مجموع دوغ گرفته‌شده: {fmt(u['total_collected'])}"
            + (f"\n✨ {' • '.join(status)}" if status else ""))


async def send_profile(update, context, tg_user):
    u = eco.ensure_user(tg_user)
    text = profile_text(u)
    try:
        photos = await context.bot.get_user_profile_photos(tg_user.id, limit=1)
        if photos.total_count > 0:
            await update.effective_message.reply_photo(photos.photos[0][-1].file_id,
                                                       caption=text, parse_mode="HTML")
            return
    except Exception:
        pass
    await say(update, text)


@route(r"دبه دوغ")
async def profile_reply(update, context, m):
    eco.ensure_user(update.effective_user)
    await send_profile(update, context, reply_target(update) or update.effective_user)


@route(r"دبه دوغم|دبه من|پروفایل|پروفایل من")
async def profile_me(update, context, m):
    await send_profile(update, context, update.effective_user)


@route(r"رتبه بندی|برترین ها|جدول|لیدربورد")
async def top(update, context, m):
    eco.ensure_user(update.effective_user)
    rich = db.qa("SELECT * FROM users ORDER BY points DESC LIMIT 10")
    full = db.qa("SELECT * FROM users ORDER BY (liters+dirty) DESC LIMIT 5")
    medals = ["🥇", "🥈", "🥉"] + ["🔹"] * 7
    lines = ["🏆🥛 <b>برترین‌های دوغی</b>\n━━━━━━━━━━━━━━", "💰 <b>ثروتمندترین‌ها:</b>"]
    for i, r in enumerate(rich):
        lines.append(f"{medals[i]} {esc(r['name'])} — {fmt(r['points'])}💰")
    lines.append("\n🪣 <b>پردوغ‌ترین دبه‌ها:</b>")
    for i, r in enumerate(full):
        lines.append(f"{medals[i]} {esc(r['name'])} — {r['liters'] + r['dirty']} لیتر")
    await say(update, "\n".join(lines))
