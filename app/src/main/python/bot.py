import logging
from telegram import Update
from telegram.ext import (
    Application, CallbackQueryHandler, ContextTypes, MessageHandler, filters
)

from handlers import router
from handlers import basic, doogh, steal, bank, profile, games, tasks  # noqa: F401
from services import db

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(message)s",
    level=logging.INFO
)
log = logging.getLogger("debe-doogh")

async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.effective_message
    if not msg or not msg.text or not update.effective_user or update.effective_user.is_bot:
        return
    await router.dispatch_text(update, context, msg.text)

async def on_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.effective_message
    if not msg or not msg.text or not update.effective_user:
        return
    head, *rest = msg.text.split(maxsplit=1)
    cmd, _, target = head[1:].partition("@")
    if target and target.lower() != (context.bot.username or "").lower():
        return
    mapped = router.ALIASES.get(cmd.lower())
    if mapped:
        await router.dispatch_text(update, context, mapped + (" " + rest[0] if rest else ""))

async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    parts = (q.data or "").split(":")
    fn = router.CALLBACKS.get(parts[0])
    if fn:
        await fn(update, context, parts)
    else:
        await q.answer()

async def on_sticker(update: Update, context: ContextTypes.DEFAULT_TYPE):
    st = update.effective_message.sticker
    await update.effective_message.reply_html(
        f"🆔 file_id این استیکر:\\n<code>{st.file_id}</code>\\n\\n"
        f"اینو تو فایل <b>stickers.json</b> زیر یکی از کلیدها بذار:\\n"
        f"welcome / collect / win / lose / jackpot / steal / money"
    )

async def on_error(update, context):
    log.exception("خطا در ربات", exc_info=context.error)

def build_application(token: str):
    db.conn()
    app = Application.builder().token(token).build()
    app.add_handler(MessageHandler(filters.COMMAND, on_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    app.add_handler(MessageHandler(filters.Sticker.ALL & filters.ChatType.PRIVATE, on_sticker))
    app.add_handler(CallbackQueryHandler(on_callback))
    app.add_error_handler(on_error)
    return app
