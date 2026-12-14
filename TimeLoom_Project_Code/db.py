import json
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS categories (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 name TEXT UNIQUE NOT NULL,
 weight REAL NOT NULL DEFAULT 0.5,
 color TEXT NOT NULL DEFAULT '#888888'
);
CREATE TABLE IF NOT EXISTS entries (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE,
 title TEXT DEFAULT '',
 start_ts REAL NOT NULL,
 end_ts REAL,
 note TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS focus_sessions (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 entry_id INTEGER REFERENCES entries(id) ON DELETE SET NULL,
 planned_min INTEGER NOT NULL,
 completed INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS goals (
 day TEXT PRIMARY KEY,
 focus_minutes INTEGER NOT NULL
);
"""

def get_db(path="timeloom.db", config_path="config.json"):
    db = sqlite3.connect(path, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(SCHEMA)
    with open(config_path, encoding="utf-8") as f:
        cfg = json.load(f)
    for name, c in cfg["categories"].items():
        db.execute(
            "INSERT OR IGNORE INTO categories (name, weight, color) VALUES (?, ?, ?)",
            (name, c["weight"], c["color"])
        )
    db.commit()
    return db, cfg
