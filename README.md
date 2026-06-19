# Delhi GTFS Transit Dashboard

A real-time transit performance dashboard powered by the Delhi OTD GTFS-RT feed.

## Features
- **Live map** — Vehicle positions from Delhi OTD feed (updates every 10 s)
- **Trips page** — Real vehicle/trip table from live data
- **Performance page** — Speed distribution + on-time KPIs
- **Routes page** — Vehicle counts per route, congestion status
- **Alerts page** — Auto-generated alerts from live feed
- Sidebar navigation, filter bar, KPI tiles

## Local Setup
```bash
pip install -r requirements.txt
python app.py
# Open http://localhost:8050
```

## Data Collection (background)
`gtfs_collector.py` runs a background thread that:
- Fetches vehicle positions every 10 seconds from Delhi OTD
- Saves CSV files every 5 minutes to `gtfs_processed_data/YYYYMMDD/`
- Exposes `get_live_vehicles()` and `get_stats()` for the Dash app

## Deploy to Render
1. Push this repo to GitHub
2. Create a new Web Service on Render
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:server --workers 1 --threads 4 --timeout 120`
