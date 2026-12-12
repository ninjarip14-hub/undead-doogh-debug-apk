import random

from telegram import InlineKeyboardButton as B, InlineKeyboardMarkup as M

from config import *
from handlers.router import route, callback, guard, say, sticker
from services import db, economy as eco
from services.utils import esc, fmt, mention

TUTORIAL = (f"📘 <b>آموزش انتقال دوغ پوینت</b>\n━━━━━━━━━━━━━━\n"
            f"1️⃣ هر دو نفر (فرستنده و گیرنده) باید حساب داشته باشن\n"
            f"2️⃣ شماره حساب گیرنده رو ازش بگیر (۱۰ رقم)\n"
            f"3️⃣ بنویس:\n<code>انتقال پوینت 1234567890 200</code>\n"
            f"4️⃣ اسم گیرنده و کارمزد ({TRANSFER_FEE_PCT}٪) نشون داده میشه؛ دکمه ✅ رو بزن\n"
            f"ℹ️ حداقل مبلغ: {MIN_TRANSFER} دوغ پوینت")


def new_account():
    while True:
        n = str(random.randint(1, 9)) + "".join(random.choices("0123456789", k=9))
        if not db.q1("SELECT 1 FROM users WHERE account=?", (n,)):
            return n


def panel(u):
    if u["account"]:
        body = (f"✅ حساب فعال داری\n💳 شماره حساب: <code>{u['account']}</code>\n"
                f"💰 موجودی: <b>{fmt(u['points'])}</b> دوغ پوینت")
        row = [B("💳 حساب من", callback_data=f"bank:me:{u['user_id']}")]
    else:
        body = (f"❌ هنوز حساب نداری!\n🏷️ هزینه افتتاح: <b>{ACCOUNT_FEE}</b> دوغ پوینت\n"
                f"💰 موجودی: <b>{fmt(u['points'])}</b>")
        row = [B(f"🏦 افتتاح حساب ({ACCOUNT_FEE})", callback_data=f"bank:open:{u['user_id']}")]
    kb = M([row, [B("📘 آموزش انتقال", callback_data=f"bank:help:{u['user_id']}")]])
    return f"🏦🥛 <b>بانک دوغی</b>\n━━━━━━━━━━━━━━\n{body}", kb


def open_account(uid):
    u = eco.get_user(uid)
    if u["account"]:
        return f"✅ حساب داری: <code>{u['account']}</code>"
    if u["points"] < ACCOUNT_FEE:
        return f"💸 برای افتتاح حساب <b>{ACCOUNT_FEE}</b> دوغ پوینت لازمه (داری {fmt(u['points'])})."
    acc = new_account()
    eco.add(uid, points=-ACCOUNT_FEE)
    eco.setf(uid, account=acc)
    return (f"🏦🎉 <b>حساب بانکی باز شد!</b>\n━━━━━━━━━━━━━━\n"
            f"💳 شماره حساب تو: <code>{acc}</code>\n"
            f"این شماره رو به دوستات بده تا بهت دوغ پوینت منتقل کنن 💸\n\n{TUTORIAL}")


@route(r"بانک|بانک دوغی")
async def bank(update, context, m):
    u = eco.ensure_user(update.effective_user)
    text, kb = panel(u)
    await say(update, text, reply_markup=kb)


@route(r"افتتاح حساب")
async def open_cmd(update, context, m):
    u = eco.ensure_user(update.effective_user)
    await say(update, open_account(u["user_id"]))


@route(r"حساب من|شماره حساب|موجودی")
async def my_account(update, context, m):
    u = eco.ensure_user(update.effective_user)
    if not u["account"]:
        await say(update, "❌ حساب نداری! بنویس <b>بانک</b>.")
        return
    await say(update, f"💳 شماره حساب: <code>{u['account']}</code>\n💰 موجودی: <b>{fmt(u['points'])}</b> دوغ پوینت")


@route(r"انتقال پوینت (\d{10}) (\d+)")
async def transfer_cmd(update, context, m):
    u = eco.ensure_user(update.effective_user)
    acc, amt = m.group(1), int(m.group(2))
    if not u["account"]:
        await say(update, "❌ اول باید حساب بانکی داشته باشی! بنویس <b>بانک</b>.")
        return
    to = db.q1("SELECT * FROM users WHERE account=?", (acc,))
    if not to:
        await say(update, "❌ این شماره حساب وجود نداره!")
        return
    if to["user_id"] == u["user_id"]:
        await say(update, "🤡 به حساب خودت که نمیشه!")
        return
    if amt < MIN_TRANSFER:
        await say(update, f"❌ حداقل انتقال {MIN_TRANSFER} دوغ پوینته.")
        return
    fee = max(1, amt * TRANSFER_FEE_PCT // 100)
    if u["points"] < amt + fee:
        await say(update, f"💸 موجودی کافی نیست! لازم: <b>{fmt(amt + fee)}</b> (مبلغ + کارمزد)")
        return
    kb = M([[B("✅ تایید انتقال", callback_data=f"bank:ok:{u['user_id']}:{acc}:{amt}"),
             B("❌ لغو", callback_data=f"bank:no:{u['user_id']}")]])
    await say(update, f"🧾 <b>تایید انتقال</b>\n━━━━━━━━━━━━━━\n"
                      f"👤 گیرنده: <b>{esc(to['name'])}</b>\n💳 حساب: <code>{acc}</code>\n"
                      f"💰 مبلغ: <b>{fmt(amt)}</b>\n🏷️ کارمزد: {fee}\n"
                      f"📉 مجموع کسر: <b>{fmt(amt + fee)}</b>", reply_markup=kb)


@callback("bank")
async def bank_cb(update, context, parts):
    if not await guard(update, parts):
        return
    q = update.callback_query
    uid = q.from_user.id
    eco.ensure_user(q.from_user)
    act = parts[1]
    if act == "open":
        await q.answer()
        await q.message.reply_html(open_account(uid))
    elif act == "me":
        u = eco.get_user(uid)
        await q.answer()
        await q.message.reply_html(f"💳 شماره حساب: <code>{u['account']}</code>\n💰 موجودی: <b>{fmt(u['points'])}</b>")
    elif act == "help":
        await q.answer()
        await q.message.reply_html(TUTORIAL)
    elif act == "no":
        await q.answer("لغو شد")
        try:
            await q.edit_message_text("❌ انتقال لغو شد.")
        except Exception:
            pass
    elif act == "ok":
        acc, amt = parts[3], int(parts[4])
        u = eco.get_user(uid)
        to = db.q1("SELECT * FROM users WHERE account=?", (acc,))
        fee = max(1, amt * TRANSFER_FEE_PCT // 100)
        try:
            await q.edit_message_reply_markup(reply_markup=None)   # جلوگیری از دوبار کلیک
        except Exception:
            await q.answer()
            return
        if not u["account"] or not to or to["user_id"] == uid or u["points"] < amt + fee:
            await q.answer()
            await q.message.reply_html("❌ انتقال انجام نشد (موجودی یا حساب نامعتبر).")
            return
        eco.add(uid, points=-(amt + fee))
        eco.add(to["user_id"], points=amt)
        await q.answer("انجام شد ✅")
        await q.message.reply_html(
            f"✅💸 <b>انتقال موفق!</b>\n━━━━━━━━━━━━━━\n"
            f"{esc(u['name'])} ← <b>{fmt(amt)}</b> دوغ پوینت → {esc(to['name'])}\n"
            f"🏷️ کارمزد: {fee}")
        await sticker(context, q.message.chat_id, "money")
        try:
            await context.bot.send_message(
                to["user_id"], f"💸 <b>{fmt(amt)}</b> دوغ پوینت از طرف {esc(u['name'])} به حسابت واریز شد! 🥛",
                parse_mode="HTML")
        except Exception:
            pass
