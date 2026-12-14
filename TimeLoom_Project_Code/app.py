import time
from datetime import datetime
from flask import Flask, jsonify, request
from db import get_db
import analytics

app = Flask(__name__, static_folder="static", static_url_path="")
db, cfg = get_db()

def window(days):
    end = time.time()
    return end-days*86400, end

def error(message, status=400):
    return jsonify(error=message), status

@app.get("/")
def home():
    return app.send_static_file("index.html")

@app.get("/categories")
def categories():
    rows = db.execute("SELECT name, weight, color FROM categories ORDER BY name").fetchall()
    return jsonify(categories=[dict(r) for r in rows])

@app.get("/timer/current")
def current_timer():
    r = db.execute("""
        SELECT e.id,e.title,e.start_ts,c.name AS category
        FROM entries e JOIN categories c ON c.id=e.category_id
        WHERE e.end_ts IS NULL ORDER BY e.start_ts DESC LIMIT 1
    """).fetchone()
    return jsonify(timer=dict(r) if r else None)

@app.post("/timer/start")
def start_timer():
    d = request.get_json(silent=True) or {}
    cat = db.execute("SELECT id FROM categories WHERE name=?", (d.get("category"),)).fetchone()
    if cat is None:
        return error("Unknown category", 404)
    if db.execute("SELECT id FROM entries WHERE end_ts IS NULL").fetchone():
        return error("A timer is already running. Stop it first.", 409)
    cur = db.execute(
        "INSERT INTO entries(category_id,title,start_ts) VALUES(?,?,?)",
        (cat["id"], d.get("title", "").strip(), time.time())
    )
    db.commit()
    return jsonify(id=cur.lastrowid), 201

@app.post("/timer/<int:entry_id>/stop")
def stop_timer(entry_id):
    cur = db.execute("UPDATE entries SET end_ts=? WHERE id=? AND end_ts IS NULL",
                     (time.time(), entry_id))
    db.commit()
    if cur.rowcount == 0:
        return error("Timer not running or entry not found", 404)
    return jsonify(ok=True)

@app.post("/entries")
def add_entry():
    d = request.get_json(silent=True) or {}
    try:
        start, end = float(d["start"]), float(d["end"])
    except (KeyError, TypeError, ValueError):
        return error("category, start and end are required timestamps")
    if end <= start:
        return error("End time must be after start time")
    cat = db.execute("SELECT id FROM categories WHERE name=?", (d.get("category"),)).fetchone()
    if cat is None:
        return error("Unknown category", 404)
    db.execute("INSERT INTO entries(category_id,title,start_ts,end_ts,note) VALUES(?,?,?,?,?)",
               (cat["id"], d.get("title", "").strip(), start, end, d.get("note", "")))
    db.commit()
    return jsonify(ok=True), 201

@app.get("/summary")
def summary():
    try:
        days = max(1, min(365, int(request.args.get("days", 7))))
    except ValueError:
        return error("days must be an integer")
    rows = analytics.fetch(db, *window(days))
    return jsonify(breakdown=analytics.category_breakdown(rows),
                   score=analytics.productivity_score(rows),
                   daily=analytics.daily_totals(rows),
                   total_minutes=round(sum(analytics.minutes(r) for r in rows), 1))

@app.get("/heatmap")
def get_heatmap():
    rows = analytics.fetch(db, *window(28))
    return jsonify(grid=analytics.heatmap(rows))

@app.get("/insights")
def get_insights():
    rows = analytics.fetch(db, *window(7))
    return jsonify(tips=analytics.insights(rows))

@app.post("/focus")
def focus():
    d = request.get_json(silent=True) or {}
    try:
        planned = int(d.get("minutes", cfg["focus"]["work_minutes"]))
    except (TypeError, ValueError):
        return error("minutes must be an integer")
    if planned <= 0:
        return error("Minutes must be greater than zero")
    db.execute("INSERT INTO focus_sessions(entry_id,planned_min,completed) VALUES(?,?,?)",
               (d.get("entry_id"), planned, int(bool(d.get("completed", False)))))
    db.commit()
    return jsonify(ok=True), 201

@app.get("/goal")
def goal():
    today = datetime.now().strftime("%Y-%m-%d")
    start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    rows = analytics.fetch(db, start, start+86400)
    done = sum(analytics.minutes(r) for r in rows if r["weight"] == 1.0)
    target = int(cfg["goals"]["daily_focus_minutes"])
    return jsonify(day=today, focus_minutes=round(done), target=target,
                   progress=min(100, round(100*done/target)) if target else 0)

if __name__ == "__main__":
    app.run(debug=True)
