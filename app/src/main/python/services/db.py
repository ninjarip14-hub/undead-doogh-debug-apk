import sqlite3
from config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  user_id INTEGER PRIMARY KEY,
  name TEXT, username TEXT,
  liters INTEGER DEFAULT 0, dirty INTEGER DEFAULT 0,
  level INTEGER DEFAULT 0, points INTEGER DEFAULT 0,
  last_collect INTEGER DEFAULT 0, last_steal INTEGER DEFAULT 0,
  shield_until INTEGER DEFAULT 0, boost_until INTEGER DEFAULT 0,
  account TEXT UNIQUE,
  last_daily TEXT DEFAULT '', streak INTEGER DEFAULT 0,
  buy_day TEXT DEFAULT '', bought INTEGER DEFAULT 0,
  atk_day TEXT DEFAULT '', atk_used INTEGER DEFAULT 0,
  machine INTEGER DEFAULT 0, masks INTEGER DEFAULT 0, hammers INTEGER DEFAULT 0,
  wins INTEGER DEFAULT 0, losses INTEGER DEFAULT 0,
  total_collected INTEGER DEFAULT 0, steals INTEGER DEFAULT 0,
  joined INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS tasks(
  user_id INTEGER, day TEXT, key TEXT,
  progress INTEGER DEFAULT 0, claimed INTEGER DEFAULT 0,
  PRIMARY KEY(user_id, day, key)
);
"""

_conn = None


def conn():
    global _conn
    if _conn is None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        _conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        _conn.row_factory = sqlite3.Row
        _conn.executescript(SCHEMA)
        _conn.commit()
    return _conn


def q1(sql, args=()):
    return conn().execute(sql, args).fetchone()


def qa(sql, args=()):
    return conn().execute(sql, args).fetchall()


def ex(sql, args=()):
    c = conn()
    cur = c.execute(sql, args)
    c.commit()
    return cur
