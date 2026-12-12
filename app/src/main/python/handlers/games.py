import asyncio
import random
import time
import uuid

from telegram import InlineKeyboardButton as B, InlineKeyboardMarkup as M

from config import *
from handlers.router import route, callback, guard, say, reply_target, sticker
from services import economy as eco
from services.utils import esc, fmt, mention


def bet_error(u, amt):
    if amt < BET_MIN or amt > BET_MAX:
        return f"🎰 شرط باید بین <b>{BET_MIN}</b> تا <b>{BET_MAX}</b> دوغ پوینت باشه."
    if u["points"] < amt:
        return f"💸 دوغ پوینت کافی نداری! (داری {fmt(u['points'])})"
    return None


def settle(uid, amt, mult):
    """شرط قبلاً کم شده؛ اینجا برد پرداخت و آمار ثبت میشه. خروجی: (سود خالص، متن)"""
    win = int(amt * mult)
    if win > 0:
        eco.add(uid, points=win)
    if mult > 1:
        eco.add(uid, wins=1)
    elif mult == 0:
        eco.add(uid, losses=1)
    return win - amt


def result_text(title, amt, mult, net):
    if mult > 1:
        return f"🎉 <b>بردی!</b> ×{mult} → +{fmt(net)}💰 🤑"
    if mult == 1:
        return "😐 پولت برگشت (مساوی)"
    return f"😭 <b>باختی!</b> -{fmt(amt)}💰"


@route(r"مینی گیم|بازی ها|بازی|قمار")
async def menu(update, context, m):
    eco.ensure_user(update.effective_user)
    await say(update, f"🎮🥛 <b>مینی‌گیم‌های دوغی</b> (شرط {BET_MIN} تا {BET_MAX}💰)\n━━━━━━━━━━━━━━\n"
                      "🪙 <code>سکه 50</code> — دوغ یا ماست؟\n"
                      "🎰 <code>اسلات 50</code> — ماشین قمار دوغی\n"
                      "🎯 <code>دارت 50</code> — تیراندازی به دبه\n"
                      "🏀 <code>بسکتبال 50</code> — پرتاب دبه به حلقه\n"
                      "⚽ <code>فوتبال 50</code> — شوت به دروازه\n"
                      "🎲 <code>تاس 50</code> (ریپلای) — دوئل با یه بازیکن\n\n"
                      "برای جزئیات: <b>راهنمای دبه دوغ</b> 📖")


# ---------- تک‌نفره با دایس تلگرام ----------
def slot_mult(v):
    if v == 64:
        return 10
    if v in (1, 22, 43):
        return 5
    return 0


def dart_mult(v):
    return {6: 3, 5: 1.5, 4: 1}.get(v, 0)


def basket_mult(v):
    return 2.2 if v in (4, 5) else 0


def foot_mult(v):
    return 1.5 if v in (3, 4, 5) else 0


async def dice_game(update, context, emoji, amt, mult_fn, title):
    u = eco.ensure_user(update.effective_user)
    err = bet_error(u, amt)
    if err:
        await say(update, err)
        return
    uid = u["user_id"]
    eco.add(uid, points=-amt)
    eco.bump(uid, "game")
    try:
        msg = await update.effective_message.reply_dice(emoji=emoji)
        await asyncio.sleep(4)
        mult = mult_fn(msg.dice.value)
    except Exception:
        eco.add(uid, points=amt)       # برگردوندن شرط اگه چیزی خراب شد
        raise
    net = settle(uid, amt, mult)
    bal = eco.get_user(uid)["points"]
    await say(update, f"{title}\n━━━━━━━━━━━━━━\n{result_text(title, amt, mult, net)}\n💳 موجودی: <b>{fmt(bal)}</b>")
    if mult >= 5:
        await sticker(context, update.effective_chat.id, "jackpot")
    elif mult > 1:
        await sticker(context, update.effective_chat.id, "win")
    elif mult == 0:
        await sticker(context, update.effective_chat.id, "lose")


@route(r"اسلات (\d+)")
async def slot(update, context, m):
    await dice_game(update, context, "🎰", int(m.group(1)), slot_mult, "🎰 <b>اسلات دوغی</b>")


@route(r"دارت (\d+)")
async def darts(update, context, m):
    await dice_game(update, context, "🎯", int(m.group(1)), dart_mult, "🎯 <b>دارت دبه‌ای</b>")


@route(r"بسکتبال (\d+)")
async def basket(update, context, m):
    await dice_game(update, context, "🏀", int(m.group(1)), basket_mult, "🏀 <b>بسکتبال دبه</b>")


@route(r"فوتبال (\d+)")
async def football(update, context, m):
    await dice_game(update, context, "⚽", int(m.group(1)), foot_mult, "⚽ <b>فوتبال دوغی</b>")


# ---------- سکه: دوغ یا ماست ----------
@route(r"سکه (\d+)")
async def coin(update, context, m):
    u = eco.ensure_user(update.effective_user)
    amt = int(m.group(1))
    err = bet_error(u, amt)
    if err:
        await say(update, err)
        return
    uid = u["user_id"]
    kb = M([[B("🥛 دوغ", callback_data=f"coin:dogh:{uid}:{amt}"),
             B("🧴 ماست", callback_data=f"coin:mast:{uid}:{amt}")]])
    await say(update, f"🪙 <b>سکه دوغی</b>\n━━━━━━━━━━━━━━\n{mention(u)}، شرط <b>{amt}</b>💰\n"
                      f"انتخاب کن: دوغ یا ماست؟ (برنده ×1.9)", reply_markup=kb)


@callback("coin")
async def coin_cb(update, context, parts):
    if not await guard(update, parts):
        return
    q = update.callback_query
    key = (q.message.chat_id, q.message.message_id)
    used = context.bot_data.setdefault("used", set())
    if key in used:
        await q.answer("این بازی تموم شده!")
        return
    used.add(key)
    uid = q.from_user.id
    u = eco.ensure_user(q.from_user)
    amt = int(parts[3])
    err = bet_error(u, amt)
    if err:
        used.discard(key)
        await q.answer("موجودی کافی نیست!", show_alert=True)
        return
    eco.add(uid, points=-amt)
    eco.bump(uid, "game")
    side = random.choice(["dogh", "mast"])
    mult = 1.9 if side == parts[1] else 0
    net = settle(uid, amt, mult)
    names = {"dogh": "🥛 دوغ", "mast": "🧴 ماست"}
    bal = eco.get_user(uid)["points"]
    await q.answer()
    try:
        await q.edit_message_text(
            f"🪙 <b>سکه دوغی</b>\n━━━━━━━━━━━━━━\nانتخاب تو: {names[parts[1]]}\nنتیجه: <b>{names[side]}</b>\n"
            f"{result_text('', amt, mult, net)}\n💳 موجودی: <b>{fmt(bal)}</b>", parse_mode="HTML")
    except Exception:
        pass
    await sticker(context, q.message.chat_id, "win" if mult else "lose")


# ---------- دوئل تاس ----------
@route(r"تاس (\d+)")
async def duel(update, context, m):
    a = eco.ensure_user(update.effective_user)
    tu = reply_target(update)
    amt = int(m.group(1))
    if not tu:
        await say(update, "🎲 روی پیام کسی که می‌خوای باهاش تاس بندازی <b>ریپلای</b> کن: <b>تاس 50</b>")
        return
    if tu.id == a["user_id"]:
        await say(update, "🤡 با خودت؟!")
        return
    b = eco.ensure_user(tu)
    err = bet_error(a, amt)
    if err:
        await say(update, err)
        return
    if b["points"] < amt:
        await say(update, f"💸 {mention(b)} دوغ پوینت کافی نداره!")
        return
    did = uuid.uuid4().hex[:8]
    context.bot_data.setdefault("duels", {})[did] = dict(a=a["user_id"], b=b["user_id"], amt=amt, ts=time.time())
    kb = M([[B("✅ قبول می‌کنم", callback_data=f"duel:acc:{b['user_id']}:{did}"),
             B("❌ نه", callback_data=f"duel:no:{b['user_id']}:{did}")]])
    await say(update, f"🎲⚔️ <b>چالش تاس!</b>\n━━━━━━━━━━━━━━\n"
                      f"{mention(a)} به {mention(b)} چالش داد!\n💰 شرط: <b>{amt}</b> دوغ پوینت از هر نفر\n"
                      f"⏳ {mention(b)} تا ۵ دقیقه وقت داره قبول کنه.", reply_markup=kb)


@callback("duel")
async def duel_cb(update, context, parts):
    if not await guard(update, parts):
        return
    q = update.callback_query
    d = context.bot_data.get("duels", {}).pop(parts[3], None)
    if not d or time.time() - d["ts"] > 300:
        await q.answer("این چالش منقضی شده!", show_alert=True)
        try:
            await q.edit_message_text("⌛ چالش منقضی شد.")
        except Exception:
            pass
        return
    if parts[1] == "no":
        await q.answer()
        await q.edit_message_text("❌ چالش رد شد.")
        return
    a, b, amt = eco.get_user(d["a"]), eco.get_user(d["b"]), d["amt"]
    if a["points"] < amt or b["points"] < amt:
        await q.answer()
        await q.edit_message_text("💸 یکی از دو نفر دوغ پوینت کافی نداره! چالش لغو شد.")
        return
    eco.add(a["user_id"], points=-amt)
    eco.add(b["user_id"], points=-amt)
    eco.bump(a["user_id"], "game")
    eco.bump(b["user_id"], "game")
    await q.answer()
    await q.edit_message_text(f"🎲 <b>دوئل شروع شد!</b> {esc(a['name'])} ⚔️ {esc(b['name'])}", parse_mode="HTML")
    chat = q.message.chat_id
    try:
        await context.bot.send_message(chat, f"🎲 تاس {esc(a['name'])}:", parse_mode="HTML")
        da = await context.bot.send_dice(chat, emoji="🎲")
        await context.bot.send_message(chat, f"🎲 تاس {esc(b['name'])}:", parse_mode="HTML")
        db_ = await context.bot.send_dice(chat, emoji="🎲")
        await asyncio.sleep(4)
    except Exception:
        eco.add(a["user_id"], points=amt)
        eco.add(b["user_id"], points=amt)
        raise
    va, vb = da.dice.value, db_.dice.value
    if va == vb:
        eco.add(a["user_id"], points=amt)
        eco.add(b["user_id"], points=amt)
        text = f"🤝 <b>مساوی!</b> ({va} - {vb}) پول هر دو برگشت."
    else:
        win, lose = (a, b) if va > vb else (b, a)
        prize = int(amt * 2 * 0.95)
        eco.add(win["user_id"], points=prize, wins=1)
        eco.add(lose["user_id"], losses=1)
        text = (f"🏆 <b>برنده: {mention(win)}</b> ({max(va, vb)} در برابر {min(va, vb)})\n"
                f"💰 جایزه: <b>{fmt(prize)}</b> (۵٪ مالیات)\n😭 {mention(lose)} باخت!")
    await context.bot.send_message(chat, text, parse_mode="HTML")
    await sticker(context, chat, "win")
