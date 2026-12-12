import random
import time

from config import *
from handlers.router import route, say, reply_target, sticker
from services import economy as eco
from services.utils import dur, mention


@route(r"دوغ دزدی|دزدی|بدزد")
async def steal(update, context, m):
    thief = eco.ensure_user(update.effective_user)
    tu = reply_target(update)
    if not tu:
        await say(update, "🥷 روی پیام کسی که می‌خوای ازش دوغ بدزدی <b>ریپلای</b> کن و بنویس <b>دوغ دزدی</b>")
        return
    if tu.id == thief["user_id"]:
        await say(update, "🤨 از دبه‌ی خودت می‌خوای بدزدی؟!")
        return
    victim = eco.ensure_user(tu)
    now = int(time.time())
    if thief["masks"] <= 0:
        await say(update, "🥷❌ <b>نقاب دزدی</b> نداری! از <b>فروشگاه</b> بخر.")
        return
    left = thief["last_steal"] + STEAL_COOLDOWN - now
    if left > 0:
        await say(update, f"⏳🥷 پلیس هنوز تو کوچه‌ست! <b>{dur(left)}</b> دیگه صبر کن.")
        return
    if eco.shielded(victim):
        await say(update, f"🛡️ دبه‌ی {mention(victim)} سپر داره! دزدی ممکن نیست.")
        return
    if victim["liters"] < STEAL_MIN_VICTIM:
        await say(update, f"🪣 {mention(victim)} دوغ کافی نداره (حداقل {STEAL_MIN_VICTIM} لیتر).")
        return
    free = eco.free_space(thief)
    if free <= 0:
        await say(update, "🪣💦 دبه‌ی خودت جا نداره! اول خالی‌اش کن.")
        return
    # همه چیز (بدون await) قبل از اعمال تغییرات چک شد
    eco.add(thief["user_id"], masks=-1)
    eco.setf(thief["user_id"], last_steal=now)
    eco.bump(thief["user_id"], "steal")
    if random.random() < STEAL_CHANCE:
        amt = max(1, min(random.randint(8, 30), int(victim["liters"] * 0.3) or 1, free))
        eco.add(victim["user_id"], liters=-amt)
        eco.add(thief["user_id"], dirty=amt, steals=1)
        await say(update, f"🥷🥛 <b>دزدی موفق!</b> 😈\n━━━━━━━━━━━━━━\n"
                          f"{mention(thief)} تونست <b>{amt}</b> لیتر دوغ از {mention(victim)} بدزده!\n"
                          f"🕳️ این دوغ <b>کثیفه</b> و فقط تو <b>بازار دوغ شویی</b> فروخته میشه.")
        await sticker(context, update.effective_chat.id, "steal")
    else:
        fine = min(thief["points"], STEAL_FINE)
        eco.add(thief["user_id"], points=-fine)
        await say(update, f"🚨😭 <b>دزدی لو رفت!</b>\n━━━━━━━━━━━━━━\n"
                          f"{mention(victim)} {mention(thief)} رو گرفت!\n"
                          f"🥷 نقاب سوخت و <b>{fine}</b> دوغ پوینت جریمه شدی.")
        await sticker(context, update.effective_chat.id, "lose")


@route(r"حمله|حمله به دبه|سوراخ کن")
async def attack(update, context, m):
    atk = eco.ensure_user(update.effective_user)
    tu = reply_target(update)
    if not tu:
        await say(update, "🔨 روی پیام کسی که می‌خوای دبه‌ش رو سوراخ کنی <b>ریپلای</b> کن و بنویس <b>حمله</b>")
        return
    if tu.id == atk["user_id"]:
        await say(update, "🤕 به دبه‌ی خودت حمله نکن!")
        return
    victim = eco.ensure_user(tu)
    if atk["hammers"] <= 0:
        await say(update, "🔨❌ <b>سوراخ‌کن دبه</b> نداری! از <b>فروشگاه</b> بخر.")
        return
    if eco.attacks_left(atk) <= 0:
        await say(update, f"🚫 سهمیه حمله امروز ({ATTACK_DAILY_LIMIT}) تموم شده!")
        return
    if eco.shielded(victim):
        await say(update, f"🛡️ دبه‌ی {mention(victim)} سپر داره! حمله بی‌اثر بود.")
        return
    if victim["liters"] <= 0:
        await say(update, f"🪣 دبه‌ی {mention(victim)} که خالیه!")
        return
    dmg = max(1, min(60, int(victim["liters"] * random.uniform(0.10, 0.25))))
    used = (atk["atk_used"] if atk["atk_day"] == today_str() else 0) + 1
    eco.add(victim["user_id"], liters=-dmg)
    eco.add(atk["user_id"], hammers=-1)
    eco.setf(atk["user_id"], atk_day=today_str(), atk_used=used)
    await say(update, f"🔨💥 <b>حمله موفق!</b>\n━━━━━━━━━━━━━━\n"
                      f"{mention(atk)} دبه‌ی {mention(victim)} رو سوراخ کرد و <b>{dmg}</b> لیتر دوغ ریخت رو زمین! 😱🥛💦\n"
                      f"🗓️ حمله‌های باقی‌مانده امروز: {ATTACK_DAILY_LIMIT - used}")


def today_str():
    from services.utils import today
    return today()


@route(r"انتقال دوغ (\d+)")
async def transfer_liters(update, context, m):
    sender = eco.ensure_user(update.effective_user)
    tu = reply_target(update)
    if not tu:
        await say(update, "🚚 روی پیام کسی که می‌خوای بهش دوغ بدی <b>ریپلای</b> کن: <b>انتقال دوغ 20</b>")
        return
    if tu.id == sender["user_id"]:
        await say(update, "🤡 به خودت دوغ می‌دی؟")
        return
    if not sender["machine"]:
        await say(update, "🚚❌ <b>ماشین انتقال دوغ</b> نداری! از <b>فروشگاه</b> بخر.")
        return
    recv = eco.ensure_user(tu)
    amt = int(m.group(1))
    if amt <= 0 or sender["liters"] < amt:
        await say(update, f"🪣 دوغ تمیز کافی نداری (داری {sender['liters']} لیتر).")
        return
    net = amt - max(1, amt * LITER_TRANSFER_LOSS_PCT // 100)
    if eco.free_space(recv) < net:
        await say(update, f"🪣 دبه‌ی {mention(recv)} جا نداره (جای خالی: {eco.free_space(recv)} لیتر).")
        return
    eco.add(sender["user_id"], liters=-amt)
    eco.add(recv["user_id"], liters=net)
    await say(update, f"🚚🥛 <b>انتقال دوغ</b>\n━━━━━━━━━━━━━━\n"
                      f"{mention(sender)} ← {amt} لیتر → {mention(recv)}\n"
                      f"💦 {amt - net} لیتر تو راه ریخت. رسید: <b>{net}</b> لیتر ✅")
