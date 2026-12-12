import random
import time

from config import (BASE_CAPACITY, CAPACITY_STEP, START_POINTS, TASKS, ALL_TASKS_BONUS,
                    DAILY_BUY_LIMIT, ATTACK_DAILY_LIMIT)
from services import db
from services.utils import today

COLS = {"liters", "dirty", "level", "points", "last_collect", "last_steal", "shield_until",
        "boost_until", "account", "last_daily", "streak", "buy_day", "bought", "atk_day",
        "atk_used", "machine", "masks", "hammers", "wins", "losses", "total_collected",
        "steals", "name", "username"}


def _check(d):
    for k in d:
        if k not in COLS:
            raise ValueError(k)


def ensure_user(tu):
    name = tu.full_name or "ناشناس"
    row = db.q1("SELECT * FROM users WHERE user_id=?", (tu.id,))
    if row is None:
        db.ex("INSERT INTO users(user_id,name,username,points,joined) VALUES(?,?,?,?,?)",
              (tu.id, name, tu.username, START_POINTS, int(time.time())))
    elif row["name"] != name or row["username"] != tu.username:
        db.ex("UPDATE users SET name=?, username=? WHERE user_id=?", (name, tu.username, tu.id))
    return get_user(tu.id)


def get_user(uid):
    return db.q1("SELECT * FROM users WHERE user_id=?", (uid,))


def add(uid, **d):
    _check(d)
    sets = ", ".join(f"{k}={k}+?" for k in d)
    db.ex(f"UPDATE users SET {sets} WHERE user_id=?", (*d.values(), uid))


def setf(uid, **d):
    _check(d)
    sets = ", ".join(f"{k}=?" for k in d)
    db.ex(f"UPDATE users SET {sets} WHERE user_id=?", (*d.values(), uid))


def capacity(u):
    return BASE_CAPACITY + CAPACITY_STEP * u["level"]


def free_space(u):
    return max(0, capacity(u) - u["liters"] - u["dirty"])


def buy_left(u):
    used = u["bought"] if u["buy_day"] == today() else 0
    return max(0, DAILY_BUY_LIMIT - used)


def attacks_left(u):
    used = u["atk_used"] if u["atk_day"] == today() else 0
    return max(0, ATTACK_DAILY_LIMIT - used)


def shielded(u):
    return u["shield_until"] > time.time()


def boosted(u):
    return u["boost_until"] > time.time()


def rank_of(u):
    r = db.q1("SELECT COUNT(*)+1 AS r FROM users WHERE points>?", (u["points"],))
    return r["r"]


def market_price(now=None):
    h = int((now or time.time()) // 3600)

    def f(x):
        return round(random.Random(x * 7919 + 13).uniform(2.5, 7.0), 1)

    return f(h), f(h - 1)


# ---------- تسک‌ها ----------
def bump(uid, key, n=1):
    db.ex("INSERT INTO tasks(user_id,day,key,progress,claimed) VALUES(?,?,?,?,0) "
          "ON CONFLICT(user_id,day,key) DO UPDATE SET progress=progress+?",
          (uid, today(), key, n, n))


def task_rows(uid):
    rows = {r["key"]: r for r in db.qa("SELECT * FROM tasks WHERE user_id=? AND day=?", (uid, today()))}
    out = []
    for key, (label, target, reward) in TASKS.items():
        r = rows.get(key)
        prog = min(target, r["progress"]) if r else 0
        out.append(dict(key=key, label=label, target=target, reward=reward,
                        progress=prog, claimed=bool(r and r["claimed"])))
    return out


def claim_task(uid, key):
    if key not in TASKS:
        return "❌ تسک نامعتبر."
    row = next(t for t in task_rows(uid) if t["key"] == key)
    if row["claimed"]:
        return "✅ این جایزه رو قبلاً گرفتی!"
    if row["progress"] < row["target"]:
        return "⏳ هنوز این تسک تموم نشده!"
    db.ex("INSERT INTO tasks(user_id,day,key,progress,claimed) VALUES(?,?,?,0,1) "
          "ON CONFLICT(user_id,day,key) DO UPDATE SET claimed=1", (uid, today(), key))
    add(uid, points=row["reward"])
    msg = f"🎁 جایزه تسک گرفتی: <b>{row['reward']}</b> دوغ پوینت! 💰"
    if all(t["claimed"] for t in task_rows(uid)):
        add(uid, points=ALL_TASKS_BONUS)
        msg += f"\n🏆 همه تسک‌های امروز تموم شد! جایزه ویژه: <b>{ALL_TASKS_BONUS}</b> دوغ پوینت 🎉"
    return msg
