from collections import defaultdict
from datetime import datetime, timedelta

def fetch(db, start_ts, end_ts):
    return db.execute("""
        SELECT e.id, e.title, e.start_ts, e.end_ts, c.name, c.weight, c.color
        FROM entries e JOIN categories c ON c.id=e.category_id
        WHERE e.end_ts IS NOT NULL AND e.start_ts < ? AND e.end_ts > ?
        ORDER BY e.start_ts
    """, (end_ts, start_ts)).fetchall()

def minutes(row):
    return max(0.0, (row["end_ts"] - row["start_ts"]) / 60)

def category_breakdown(rows):
    totals = defaultdict(float)
    for r in rows:
        totals[r["name"]] += minutes(r)
    return {k: round(v, 1) for k, v in sorted(totals.items(), key=lambda x: -x[1])}

def productivity_score(rows):
    total = sum(minutes(r) for r in rows)
    if total == 0:
        return 0.0
    return round(100 * sum(minutes(r) * r["weight"] for r in rows) / total, 1)

def daily_totals(rows):
    totals = defaultdict(float)
    for r in rows:
        start, end = datetime.fromtimestamp(r["start_ts"]), datetime.fromtimestamp(r["end_ts"])
        cursor = start
        while cursor < end:
            next_day = datetime.combine(cursor.date() + timedelta(days=1), datetime.min.time())
            segment_end = min(end, next_day)
            totals[cursor.strftime("%Y-%m-%d")] += (segment_end-cursor).total_seconds()/60
            cursor = segment_end
    return {k: round(v, 1) for k, v in sorted(totals.items())}

def heatmap(rows):
    grid = [[0.0] * 24 for _ in range(7)]
    for r in rows:
        t, end = datetime.fromtimestamp(r["start_ts"]), datetime.fromtimestamp(r["end_ts"])
        while t < end:
            nxt = min(end, t.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1))
            grid[t.weekday()][t.hour] += (nxt-t).total_seconds()/60
            t = nxt
    return [[round(v, 1) for v in row] for row in grid]

def insights(rows):
    if not rows:
        return ["No activity recorded for this period."]
    cats = category_breakdown(rows)
    total = sum(cats.values())
    hourly = [sum(col) for col in zip(*heatmap(rows))]
    peak = max(range(24), key=lambda h: hourly[h])
    top, top_min = next(iter(cats.items()))
    distracting = sum(minutes(r) for r in rows if r["weight"] == 0)
    tips = [
        f"Your busiest tracked hour is {peak:02d}:00-{peak+1:02d}:00.",
        f"{top} took the largest share: {100*top_min/total:.0f}% of tracked time."
    ]
    if distracting / total > 0.25:
        tips.append(f"Distracting activities used {100*distracting/total:.0f}% of your time. Try shorter breaks or a focus session.")
    return tips
