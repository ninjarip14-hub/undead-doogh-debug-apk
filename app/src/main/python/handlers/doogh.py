import random
import time

from telegram import InlineKeyboardButton as B, InlineKeyboardMarkup as M

from config import *
from handlers.router import route, callback, guard, say, sticker
from services import economy as eco
from services.utils import bar, dur, esc, fmt, mention, today, yesterday


def level_title(u):
    return LEVEL_TITLES[min(u["level"], len(LEVEL_TITLES) - 1)]


# ---------------- دوغ گرفتن ----------------
@route(r"دوغ")
async def collect(update, context, m):
    u = eco.ensure_user(update.effective_user)
    now = int(time.time())
    left = u["last_collect"] + COLLECT_COOLDOWN - now
    if left > 0:
        await say(update, f"⏳🥛 {mention(u)} جان، دوغ هنوز نبسته!\n"
                          f"⌛ <b>{dur(left)}</b> دیگه صبر کن 😋")
        return
    free = eco.free_space(u)
    if free <= 0:
        await say(update, f"🪣💦 دبه‌ت <b>پره</b>! بنویس <b>فروش دوغ</b> یا <b>ارتقا دبه</b>.")
        return
    amt = random.randint(*COLLECT_RANGE)
    extra = ""
    if random.random() < 0.06:
        amt *= 2
        extra = "\n🌟 <b>دوغ ممتاز!</b> دو برابر شد ✨"
    if eco.boosted(u):
        amt = int(amt * 1.5)
        extra += "\n🐄 بونوس گاو طلایی ×1.5"
    amt = min(amt, free)
    eco.add(u["user_id"], liters=amt, total_collected=amt)
    eco.setf(u["user_id"], last_collect=now)
    eco.bump(u["user_id"], "collect")
    u = eco.get_user(u["user_id"])
    cap = eco.capacity(u)
    used = u["liters"] + u["dirty"]
    await say(update, f"🥛✨ <b>دوغ تازه!</b> ✨🥛\n━━━━━━━━━━━━━━\n"
                      f"{mention(u)} تونستی <b>{amt}</b> لیتر دوغ بگیری! 🎉{extra}\n\n"
                      f"🪣 دبه: {bar(used, cap)} <b>{used}/{cap}</b>\n"
                      f"⏰ دوغ بعدی: {COLLECT_COOLDOWN // 60} دقیقه دیگه")
    await sticker(context, update.effective_chat.id, "collect")


# ---------------- بازار ----------------
def market_text(u):
    price, prev = eco.market_price()
    diff = round(price - prev, 1)
    arrow = "📈" if diff > 0 else ("📉" if diff < 0 else "➖")
    now = int(time.time())
    next_change = 3600 - (now % 3600)
    return (f"🏪🥛 <b>بازار ساختگی دوغ</b>\n━━━━━━━━━━━━━━\n"
            f"💰 قیمت هر لیتر: <b>{price}</b> دوغ پوینت {arrow} ({diff:+})\n"
            f"🧼 بازار دوغ‌شویی: <b>{round(price * LAUNDER_RATE, 1)}</b> هر لیتر\n"
            f"⏰ تغییر قیمت: {dur(next_change)} دیگه\n\n"
            f"🥛 دوغ تمیز تو: <b>{u['liters']}</b> لیتر\n"
            f"🕳️ دوغ کثیف تو: <b>{u['dirty']}</b> لیتر\n"
            f"💰 دوغ پوینت: <b>{fmt(u['points'])}</b>")


def market_kb(uid):
    return M([[B("💰 فروش همه", callback_data=f"mk:all:{uid}"),
               B("½ فروش نصف", callback_data=f"mk:half:{uid}")],
              [B("🧼 دوغ‌شویی (فروش کثیف)", callback_data=f"mk:dirty:{uid}")],
              [B("🛍️ فروشگاه", callback_data=f"shop:open:{uid}")]])


@route(r"بازار|بازار دوغ")
async def market(update, context, m):
    u = eco.ensure_user(update.effective_user)
    await say(update, market_text(u), reply_markup=market_kb(u["user_id"]))


@route(r"بازار دوغ شویی|دوغ شویی")
async def launder_market(update, context, m):
    u = eco.ensure_user(update.effective_user)
    price, _ = eco.market_price()
    await say(update, f"🧼🕳️ <b>بازار دوغ‌شویی</b>\n━━━━━━━━━━━━━━\n"
                      f"اینجا دوغ‌های دزدی (کثیف) فروخته میشه، ولی...\n"
                      f"💸 قیمت: <b>{round(price * LAUNDER_RATE, 1)}</b> هر لیتر\n"
                      f"🚔 {int(LAUNDER_BUST * 100)}٪ خطر ریختن پلیس دوغ!\n\n"
                      f"🕳️ دوغ کثیف تو: <b>{u['dirty']}</b> لیتر",
              reply_markup=M([[B("🧼 فروش همه دوغ کثیف", callback_data=f"mk:dirty:{u['user_id']}")]]))


def sell_clean(uid, arg):
    u = eco.get_user(uid)
    clean = u["liters"]
    if clean <= 0:
        return "🪣 دبه‌ت دوغ تمیز نداره! اول بنویس <b>دوغ</b> 🥛"
    if arg in (None, "", "همه"):
        amt = clean
    elif arg == "نصف":
        amt = max(1, clean // 2)
    else:
        amt = min(int(arg), clean)
    if amt <= 0:
        return "❌ مقدار نامعتبره."
    price, _ = eco.market_price()
    earn = int(amt * price)
    eco.add(uid, liters=-amt, points=earn)
    eco.bump(uid, "sell")
    return (f"💰🥛 <b>فروش موفق!</b>\n━━━━━━━━━━━━━━\n"
            f"📦 {amt} لیتر × {price} = <b>{fmt(earn)}</b> دوغ پوینت 🤑\n"
            f"💳 موجودی: <b>{fmt(u['points'] + earn)}</b>")


def sell_dirty(uid, arg):
    u = eco.get_user(uid)
    if u["dirty"] <= 0:
        return "🕳️ دوغ کثیف نداری! برای دزدی: ریپلای + <b>دوغ دزدی</b> 🥷"
    amt = u["dirty"] if arg in (None, "", "همه") else min(int(arg), u["dirty"])
    if random.random() < LAUNDER_BUST:
        fine = min(u["points"], 40)
        eco.add(uid, dirty=-u["dirty"], points=-fine)
        return (f"🚔🚨 <b>پلیس دوغ ریخت!</b>\n━━━━━━━━━━━━━━\n"
                f"کل دوغ کثیفت ({u['dirty']} لیتر) ضبط شد و {fine} دوغ پوینت جریمه شدی 😭")
    price, _ = eco.market_price()
    earn = int(amt * price * LAUNDER_RATE)
    eco.add(uid, dirty=-amt, points=earn)
    eco.bump(uid, "sell")
    return (f"🧼💸 <b>دوغ‌شویی موفق!</b>\n━━━━━━━━━━━━━━\n"
            f"🕳️ {amt} لیتر کثیف → <b>{fmt(earn)}</b> دوغ پوینت تمیز ✨\n"
            f"💳 موجودی: <b>{fmt(u['points'] + earn)}</b>")


@route(r"فروش دوغ(?: (همه|نصف|\d+))?")
async def sell_cmd(update, context, m):
    u = eco.ensure_user(update.effective_user)
    await say(update, sell_clean(u["user_id"], m.group(1)))


@route(r"فروش دوغ کثیف(?: (همه|\d+))?")
async def sell_dirty_cmd(update, context, m):
    u = eco.ensure_user(update.effective_user)
    await say(update, sell_dirty(u["user_id"], m.group(1)))


@callback("mk")
async def market_cb(update, context, parts):
    if not await guard(update, parts):
        return
    q = update.callback_query
    eco.ensure_user(q.from_user)
    act = parts[1]
    if act == "all":
        text = sell_clean(q.from_user.id, "همه")
    elif act == "half":
        text = sell_clean(q.from_user.id, "نصف")
    else:
        text = sell_dirty(q.from_user.id, "همه")
    await q.answer()
    await q.message.reply_html(text)


# ---------------- خرید دوغ ----------------
def buy_doogh(uid, n):
    u = eco.get_user(uid)
    left = eco.buy_left(u)
    if left <= 0:
        return f"🚫 سهمیه خرید امروز تموم شده ({DAILY_BUY_LIMIT} لیتر). فردا بیا! 🌙"
    n = min(n, left, eco.free_space(u))
    if n <= 0:
        return "🪣 جا تو دبه‌ت نیست! اول ارتقا بده یا بفروش."
    cost = n * BUY_PRICE
    if u["points"] < cost:
        n = u["points"] // BUY_PRICE
        if n <= 0:
            return f"💸 دوغ پوینت کافی نداری! هر لیتر {BUY_PRICE}💰"
        cost = n * BUY_PRICE
    used = (u["bought"] if u["buy_day"] == today() else 0) + n
    eco.add(uid, liters=n, points=-cost)
    eco.setf(uid, buy_day=today(), bought=used)
    eco.bump(uid, "buy")
    return (f"🛒🥛 <b>خرید موفق!</b>\n━━━━━━━━━━━━━━\n"
            f"📦 {n} لیتر دوغ خریدی → -{cost}💰\n"
            f"📅 سهمیه باقی‌مانده امروز: <b>{DAILY_BUY_LIMIT - used}</b> لیتر")


@route(r"خرید دوغ(?: (\d+))?")
async def buy_cmd(update, context, m):
    u = eco.ensure_user(update.effective_user)
    await say(update, buy_doogh(u["user_id"], int(m.group(1) or 10)))


# ---------------- ارتقا و فروشگاه ----------------
def upgrade(uid):
    u = eco.get_user(uid)
    cost = upgrade_cost(u["level"])
    if u["points"] < cost:
        return f"💸 برای ارتقا <b>{fmt(cost)}</b> دوغ پوینت لازمه (داری {fmt(u['points'])})."
    eco.add(uid, points=-cost, level=1)
    u = eco.get_user(uid)
    return (f"⬆️🪣 <b>دبه ارتقا پیدا کرد!</b> 🎊\n━━━━━━━━━━━━━━\n"
            f"{level_title(u)}\n📦 ظرفیت جدید: <b>{eco.capacity(u)}</b> لیتر\n"
            f"💰 هزینه بعدی: {fmt(upgrade_cost(u['level']))}")


@route(r"ارتقا دبه|ارتقا|ارتقا دبه دوغ")
async def upgrade_cmd(update, context, m):
    u = eco.ensure_user(update.effective_user)
    await say(update, upgrade(u["user_id"]))


def buy_item(uid, key):
    it = ITEMS[key]
    u = eco.get_user(uid)
    if key == "machine" and u["machine"]:
        return "🚚 تو که قبلاً ماشین انتقال داری! 😅"
    if u["points"] < it["price"]:
        return f"💸 دوغ پوینت کافی نداری! {it['emoji']} {it['name']} = {it['price']}💰"
    eco.add(uid, points=-it["price"])
    now = int(time.time())
    if key == "mask":
        eco.add(uid, masks=1)
    elif key == "hammer":
        eco.add(uid, hammers=1)
    elif key == "machine":
        eco.setf(uid, machine=1)
    elif key == "shield":
        eco.setf(uid, shield_until=max(now, u["shield_until"]) + SHIELD_HOURS * 3600)
    elif key == "cow":
        eco.setf(uid, boost_until=max(now, u["boost_until"]) + COW_HOURS * 3600)
    return f"✅ {it['emoji']} <b>{it['name']}</b> خریداری شد! -{it['price']}💰"


def shop_text(u):
    lines = [f"🛍️🥛 <b>فروشگاه دبه دوغ</b>\n━━━━━━━━━━━━━━",
             f"💰 موجودی: <b>{fmt(u['points'])}</b> دوغ پوینت\n"]
    for it in ITEMS.values():
        lines.append(f"{it['emoji']} <b>{it['name']}</b> — {it['price']}💰\n   <i>{it['desc']}</i>")
    lines.append(f"\n⬆️ <b>ارتقا دبه</b> — {fmt(upgrade_cost(u['level']))}💰 (ظرفیت +{CAPACITY_STEP})")
    lines.append(f"🛒 <b>خرید دوغ</b> — {BUY_PRICE}💰 هر لیتر (سهمیه امروز: {eco.buy_left(u)} لیتر)")
    lines.append(f"\n🎒 داری: 🥷×{u['masks']}  🔨×{u['hammers']}  🚚×{u['machine']}")
    return "\n".join(lines)


def shop_kb(uid):
    rows = []
    items = list(ITEMS.items())
    for i in range(0, len(items), 2):
        rows.append([B(f"{it['emoji']} {it['name']}", callback_data=f"shop:buy:{uid}:{k}")
                     for k, it in items[i:i + 2]])
    rows.append([B("⬆️ ارتقا دبه", callback_data=f"shop:up:{uid}"),
                 B("🛒 خرید ۱۰ لیتر دوغ", callback_data=f"shop:doogh:{uid}")])
    return M(rows)


@route(r"فروشگاه|شاپ|مغازه")
async def shop(update, context, m):
    u = eco.ensure_user(update.effective_user)
    await say(update, shop_text(u), reply_markup=shop_kb(u["user_id"]))


@callback("shop")
async def shop_cb(update, context, parts):
    if not await guard(update, parts):
        return
    q = update.callback_query
    uid = q.from_user.id
    eco.ensure_user(q.from_user)
    act = parts[1]
    if act == "open":
        await q.answer()
        await q.message.reply_html(shop_text(eco.get_user(uid)), reply_markup=shop_kb(uid))
        return
    if act == "buy":
        text = buy_item(uid, parts[3])
    elif act == "up":
        text = upgrade(uid)
    else:
        text = buy_doogh(uid, 10)
    await q.answer()
    await q.message.reply_html(text)


# ---------------- جایزه روزانه ----------------
@route(r"جایزه روزانه|دوغ روزانه|روزانه")
async def daily(update, context, m):
    u = eco.ensure_user(update.effective_user)
    if u["last_daily"] == today():
        await say(update, "🎁⏳ جایزه امروزت رو گرفتی! فردا دوباره بیا 🌙")
        return
    streak = u["streak"] + 1 if u["last_daily"] == yesterday() else 1
    pts = 50 + min(streak, 7) * 15
    lit = min(20, eco.free_space(u))
    eco.add(u["user_id"], points=pts, liters=lit)
    eco.setf(u["user_id"], last_daily=today(), streak=streak)
    await say(update, f"🎁🥛 <b>جایزه روزانه!</b>\n━━━━━━━━━━━━━━\n"
                      f"🔥 روز پشت‌سرهم: <b>{streak}</b>\n"
                      f"💰 +{pts} دوغ پوینت" + (f"\n🥛 +{lit} لیتر دوغ" if lit else "") +
                      "\n\n(تا ۷ روز پشت‌سرهم جایزه بیشتر میشه!)")
    await sticker(context, update.effective_chat.id, "money")
