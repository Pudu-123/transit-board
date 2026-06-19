"""
gtfs_collector.py
-----------------
Background GTFS-RT collector for Delhi OTD feed.
Fetches vehicle positions every 10 seconds, saves to CSV every 5 minutes.
Also exposes get_live_vehicles() for the Dash app to call directly.
"""

import requests
import schedule
import time
import threading
import os
import csv
import logging
from datetime import datetime
from typing import List, Dict, Optional

try:
    from google.transit import gtfs_realtime_pb2
    PROTO_AVAILABLE = True
except ImportError:
    PROTO_AVAILABLE = False

# ── Config ────────────────────────────────────────────────────────────────────
FEED_URL = (
    "https://otd.delhi.gov.in/api/realtime/VehiclePositions.pb"
    "?key=Fsr2XA6pvfef76C5dtmEk0vShADfk3RS"
)
FETCH_INTERVAL_SECONDS = 10
SAVE_INTERVAL_MINUTES  = 5
OUTPUT_DIR             = "gtfs_processed_data"

CSV_FIELDS = [
    "fetch_timestamp", "vehicle_id", "trip_id", "route_id",
    "latitude", "longitude", "position_timestamp", "speed",
]

LOG_FORMAT = "%(asctime)s - %(levelname)s - %(message)s"
logging.basicConfig(level=logging.WARNING, format=LOG_FORMAT)
# ─────────────────────────────────────────────────────────────────────────────

_collected: List[Dict] = []
_live_snapshot: List[Dict] = []        # latest fetch result for live map
_lock = threading.Lock()
_collector_started = False


def _parse_feed(content: bytes) -> List[Dict]:
    """Parse protobuf bytes → list of vehicle dicts."""
    if not PROTO_AVAILABLE:
        return []
    feed = gtfs_realtime_pb2.FeedMessage()
    feed.ParseFromString(content)
    results = []
    fetch_time = datetime.now().isoformat()

    for entity in feed.entity:
        if not entity.HasField("vehicle"):
            continue
        v = entity.vehicle
        if not (v.HasField("position") and v.HasField("trip") and v.HasField("vehicle")):
            continue

        ts = None
        if v.HasField("timestamp"):
            try:
                ts = datetime.fromtimestamp(v.timestamp).isoformat()
            except Exception:
                pass

        results.append({
            "fetch_timestamp":    fetch_time,
            "vehicle_id":         v.vehicle.id if v.vehicle.id else None,
            "trip_id":            v.trip.trip_id if v.trip.trip_id else None,
            "route_id":           v.trip.route_id if v.trip.route_id else None,
            "latitude":           v.position.latitude,
            "longitude":          v.position.longitude,
            "position_timestamp": ts,
            "speed":              v.position.speed if v.position.HasField("speed") else None,
        })
    return results


def fetch_gtfs_realtime_data():
    """Called by scheduler every FETCH_INTERVAL_SECONDS."""
    global _live_snapshot
    try:
        resp = requests.get(FEED_URL, timeout=20)
        resp.raise_for_status()
        updates = _parse_feed(resp.content)
        with _lock:
            _collected.extend(updates)
            _live_snapshot = updates          # replace with latest batch
    except requests.exceptions.RequestException as e:
        logging.error(f"Fetch error: {e}")
    except Exception as e:
        logging.exception(f"Parse error: {e}")


def save_collected_data():
    """Called by scheduler every SAVE_INTERVAL_MINUTES."""
    global _collected
    with _lock:
        if not _collected:
            return
        batch = list(_collected)
        _collected.clear()

    now       = datetime.now()
    day_dir   = os.path.join(OUTPUT_DIR, now.strftime("%Y%m%d"))
    os.makedirs(day_dir, exist_ok=True)
    fname     = os.path.join(day_dir, f"gtfs_rt_{now.strftime('%Y%m%d_%H')}.csv")
    existed   = os.path.isfile(fname)

    try:
        with open(fname, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
            if not existed:
                writer.writeheader()
            writer.writerows(batch)
    except IOError as e:
        logging.error(f"CSV write error {fname}: {e}")


def _run_scheduler():
    while True:
        schedule.run_pending()
        time.sleep(1)


def start_collector():
    """Start background collection thread (call once from app startup)."""
    global _collector_started
    if _collector_started:
        return
    _collector_started = True

    schedule.every(FETCH_INTERVAL_SECONDS).seconds.do(fetch_gtfs_realtime_data)
    schedule.every(SAVE_INTERVAL_MINUTES).minutes.do(save_collected_data)

    t = threading.Thread(target=_run_scheduler, daemon=True)
    t.start()

    # Kick off an immediate fetch so data is ready on first page load
    threading.Thread(target=fetch_gtfs_realtime_data, daemon=True).start()


def get_live_vehicles() -> List[Dict]:
    """Return the most recent vehicle snapshot (thread-safe)."""
    with _lock:
        return list(_live_snapshot)


def get_stats() -> Dict:
    """Return quick aggregate stats from the live snapshot."""
    vehicles = get_live_vehicles()
    if not vehicles:
        return {
            "total": 0, "active": 0, "routes": 0,
            "avg_speed": 0, "last_updated": "No data yet",
        }

    total   = len(vehicles)
    routes  = len(set(v["route_id"] for v in vehicles if v["route_id"]))
    speeds  = [v["speed"] for v in vehicles if v["speed"] is not None]
    avg_sp  = round(sum(speeds) / len(speeds), 1) if speeds else 0

    return {
        "total":        total,
        "active":       total,
        "routes":       routes,
        "avg_speed":    avg_sp,
        "last_updated": datetime.now().strftime("%H:%M:%S"),
    }
