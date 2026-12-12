from telegram import InlineKeyboardButton as B, InlineKeyboardMarkup as M

import texts
from config import START_POINTS
from handlers.router import route, callback, guard, say, sticker
from services import economy as eco


def guide_kb(uid, current=None):
    rows, row = [], []
    for key, label in texts.SECTIONS:
        row.append(B(label, callback_data=f"help:{key}:{uid}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    if current:
        rows.append([B("🔙 فهرست", callback_data=f"help:idx:{uid}")])
    return M(rows)


@route(r"شروع|استارت|start")
async def start(update, context, m):
    u = eco.ensure_user(update.effective_user)
    me = await context.bot.get_me()
    kb = M([[B("➕ اضافه کردن به گروه", url=f"https://t.me/{me.username}?startgroup=true")],
            [B("📖 راهنما", callback_data=f"help:idx:{u['user_id']}")]])
    await say(update,
              f"🥛🎉 <b>به دبه دوغ خوش اومدی!</b> 🎉🥛\n━━━━━━━━━━━━━━\n"
              f"سلام {u['name']} جان! 👋\n"
              f"🪣 یه دبه خالی بهت دادم و <b>{START_POINTS}</b> دوغ پوینت هدیه 💰\n\n"
              f"🥛 تو گروه بنویس <b>دوغ</b> تا دوغ بگیری\n"
              f"📖 بنویس <b>راهنمای دبه دوغ</b> تا همه چیز رو یاد بگیری\n\n"
              f"⚠️ مدیر گروه: برای کار کردن ربات، <b>Privacy Mode</b> رو تو BotFather خاموش کن "
              f"یا ربات رو ادمین کن.", reply_markup=kb)
    await sticker(context, update.effective_chat.id, "welcome")


@route(r"راهنمای دبه دوغ|راهنما|کمک|help|دوغ راهنما")
async def help_cmd(update, context, m):
    u = eco.ensure_user(update.effective_user)
    await say(update, texts.guide(), reply_markup=guide_kb(u["user_id"]))


@callback("help")
async def help_cb(update, context, parts):
    q = update.callback_query
    if not await guard(update, parts):
        return
    sec = parts[1]
    uid = q.from_user.id
    text = texts.guide() if sec == "idx" else texts.guide(sec)
    try:
        await q.edit_message_text(text, parse_mode="HTML",
                                  reply_markup=guide_kb(uid, None if sec == "idx" else sec))
    except Exception:
        pass
    await q.answer()
