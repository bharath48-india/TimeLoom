# TimeLoom – Productivity Visualizer

## Run on Windows
1. Install Python 3.11 or newer.
2. Open a terminal inside this folder.
3. Run `python -m venv venv`
4. Activate it: `venv\\Scripts\\activate`
5. Install Flask: `pip install -r requirements.txt`
6. Start: `python app.py`
7. Open http://127.0.0.1:5000

The SQLite database (`timeloom.db`) is created automatically.

## Files
- `app.py`: Flask application and REST API
- `db.py`: SQLite database schema and initialization
- `analytics.py`: analytics, score, heatmap and insights
- `config.json`: category weights, focus settings and daily goal
- `static/index.html`: dashboard
- `static/style.css`: dashboard styling
- `static/app.js`: browser logic and Chart.js visualizations

Note: The uploaded report shows backend code on pages 8–11 and a dashboard mock-up on page 5. It does not contain the complete frontend source; the frontend here is supplied to make the project runnable.
