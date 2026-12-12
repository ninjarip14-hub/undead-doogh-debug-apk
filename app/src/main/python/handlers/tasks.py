from telegram import InlineKeyboardButton as B, InlineKeyboardMarkup as M

from handlers.router import route, callback, guard, say, sticker
from services import economy as eco
from services.utils import bar


def tasks_view(uid):
    rows = eco.task_rows(uid)
    lines = ["📋🥛 <b>تسک‌های امروز</b>\n━━━━━━━━━━━━━━"]
    kb = []
    for t in rows:
        if t["claimed"]:
            st = "✅ دریافت شد"
        elif t["progress"] >= t["target"]:
            st = "🎁 آماده دریافت!"
            kb.append([B(f"🎁 دریافت: {t['label']}", callback_data=f"task:claim:{uid}:{t['key']}")])
        else:
            st = f"{t['progress']}/{t['target']}"
        lines.append(f"{t['label']}\n   {bar(t['progress'], t['target'], 8)} {st} — {t['reward']}💰")
    return "\n".join(lines), M(kb) if kb else None


@route(r"تسک|تسک ها|ماموریت|ماموریت ها|تسک روزانه")
async def tasks(update, context, m):
    u = eco.ensure_user(update.effective_user)
    text, kb = tasks_view(u["user_id"])
    await say(update, text, reply_markup=kb)


@callback("task")
async def task_cb(update, context, parts):
    if not await guard(update, parts):
        return
    q = update.callback_query
    uid = q.from_user.id
    eco.ensure_user(q.from_user)
    text = eco.claim_task(uid, parts[3])
    await q.answer()
    await q.message.reply_html(text)
    new_text, kb = tasks_view(uid)
    try:
        await q.edit_message_text(new_text, parse_mode="HTML", reply_markup=kb)
    except Exception:
        pass
    await sticker(context, q.message.chat_id, "money")
