import asyncio
import logging
import os
import threading
from pathlib import Path

log = logging.getLogger("debe-doogh.android")
_thread = None
_loop = None
_stop_event = None

def start(token: str, data_dir: str):
    global _thread
    if _thread is not None and _thread.is_alive():
        return "already_running"
    if not token or ":" not in token:
        raise ValueError("توکن ربات نامعتبر است.")

    os.environ["BOT_TOKEN"] = token
    data = Path(data_dir)
    data.mkdir(parents=True, exist_ok=True)
    os.environ["DOOGH_DB_PATH"] = str(data / "doogh.db")

    def worker():
        try:
            asyncio.run(_serve(token))
        except Exception:
            log.exception("ربات متوقف شد")

    _thread = threading.Thread(target=worker, name="DooghBotWorker", daemon=True)
    _thread.start()
    return "started"

async def _serve(token: str):
    global _loop, _stop_event
    import bot
    app = bot.build_application(token)
    _loop = asyncio.get_running_loop()
    _stop_event = asyncio.Event()
    await app.initialize()
    await app.start()
    await app.updater.start_polling(allowed_updates=None)
    log.info("دبه دوغ روشن شد")
    try:
        await _stop_event.wait()
    finally:
        if app.updater and app.updater.running:
            await app.updater.stop()
        if app.running:
            await app.stop()
        await app.shutdown()
        log.info("دبه دوغ متوقف شد")

def stop():
    if _loop is not None and _stop_event is not None:
        _loop.call_soon_threadsafe(_stop_event.set)
        return "stopping"
    return "not_running"
