"""
data/collect_data.py
────────────────────
Real data collection from:
  - OpenAQ API       (free, no key needed for basic)
  - OpenWeatherMap   (requires free API key)
  - CPCB India       (Central Pollution Control Board scraper)

Usage:
    export OPENWEATHER_KEY=your_key_here
    python data/collect_data.py
"""

import requests
import schedule
import time
import json
import sqlite3
import os
from datetime import datetime, timedelta

# ── CONFIG ───────────────────────────────────────────────────────────
OPENAQ_BASE      = "https://api.openaq.org/v2"
OPENWEATHER_BASE = "https://api.openweathermap.org/data/2.5"
OPENWEATHER_KEY  = os.getenv("OPENWEATHER_KEY", "YOUR_API_KEY_HERE")
DB_PATH          = "data/aqi_live.sqlite"

INDIAN_CITIES = [
    {"name": "Delhi",     "lat": 28.6139, "lon": 77.2090},
    {"name": "Mumbai",    "lat": 19.0760, "lon": 72.8777},
    {"name": "Bangalore", "lat": 12.9716, "lon": 77.5946},
    {"name": "Chennai",   "lat": 13.0827, "lon": 80.2707},
    {"name": "Kolkata",   "lat": 22.5726, "lon": 88.3639},
    {"name": "Hyderabad", "lat": 17.3850, "lon": 78.4867},
    {"name": "Ahmedabad", "lat": 23.0225, "lon": 72.5714},
]

# ── DATABASE ─────────────────────────────────────────────────────────
def init_db():
    os.makedirs("data", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS aqi_readings (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            city        TEXT,
            timestamp   TEXT,
            aqi         REAL,
            pm25        REAL,
            pm10        REAL,
            no2         REAL,
            so2         REAL,
            co          REAL,
            o3          REAL,
            temperature REAL,
            humidity    REAL,
            wind_speed  REAL,
            source      TEXT
        )""")
    conn.commit()
    conn.close()
    print("✓ Database initialized")


def save_reading(city, data, source="openaq"):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        INSERT INTO aqi_readings
            (city, timestamp, aqi, pm25, pm10, no2, so2, co, o3,
             temperature, humidity, wind_speed, source)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (
        city, datetime.now().isoformat(),
        data.get("aqi"), data.get("pm25"), data.get("pm10"),
        data.get("no2"),  data.get("so2"),  data.get("co"),
        data.get("o3"),   data.get("temperature"), data.get("humidity"),
        data.get("wind_speed"), source
    ))
    conn.commit()
    conn.close()


# ── OPENAQ COLLECTOR ─────────────────────────────────────────────────
def fetch_openaq(city):
    """Fetch latest measurements from OpenAQ API."""
    try:
        url = f"{OPENAQ_BASE}/measurements"
        params = {
            "city": city["name"],
            "country": "IN",
            "limit": 10,
            "parameter": ["pm25", "pm10", "no2", "so2", "co", "o3"],
        }
        headers = {"Accept": "application/json"}
        r = requests.get(url, params=params, headers=headers, timeout=10)
        r.raise_for_status()
        results = r.json().get("results", [])
        
        data = {}
        for item in results:
            param = item["parameter"]
            value = item["value"]
            if param == "pm25": data["pm25"] = value
            elif param == "pm10": data["pm10"] = value
            elif param == "no2":  data["no2"] = value
            elif param == "so2":  data["so2"] = value
            elif param == "co":   data["co"] = value
            elif param == "o3":   data["o3"] = value
        
        # Calculate AQI from PM2.5 (simplified US EPA formula)
        pm25 = data.get("pm25", 0)
        if pm25:
            data["aqi"] = calculate_aqi_from_pm25(pm25)
        
        print(f"  ✓ OpenAQ: {city['name']} — AQI ~{data.get('aqi', 'N/A')}")
        return data
    except Exception as e:
        print(f"  ✗ OpenAQ error for {city['name']}: {e}")
        return {}


# ── OPENWEATHERMAP COLLECTOR ──────────────────────────────────────────
def fetch_weather(city):
    """Fetch weather data from OpenWeatherMap."""
    if OPENWEATHER_KEY == "YOUR_API_KEY_HERE":
        return {}
    try:
        url = f"{OPENWEATHER_BASE}/weather"
        params = {"lat": city["lat"], "lon": city["lon"], "appid": OPENWEATHER_KEY, "units": "metric"}
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        d = r.json()
        return {
            "temperature": d["main"]["temp"],
            "humidity":    d["main"]["humidity"],
            "wind_speed":  d["wind"]["speed"],
        }
    except Exception as e:
        print(f"  ✗ Weather error for {city['name']}: {e}")
        return {}


# ── AQI CALCULATION ───────────────────────────────────────────────────
def calculate_aqi_from_pm25(pm25):
    """EPA breakpoints for PM2.5 → AQI."""
    breakpoints = [
        (0.0,  12.0,  0,  50),
        (12.1, 35.4,  51, 100),
        (35.5, 55.4,  101,150),
        (55.5, 150.4, 151,200),
        (150.5,250.4, 201,300),
        (250.5,500.4, 301,500),
    ]
    for lo, hi, alo, ahi in breakpoints:
        if lo <= pm25 <= hi:
            return round(((ahi-alo)/(hi-lo)) * (pm25-lo) + alo)
    return 500


# ── MAIN COLLECTION LOOP ──────────────────────────────────────────────
def collect_all():
    print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Collecting data…")
    for city in INDIAN_CITIES:
        aq_data  = fetch_openaq(city)
        wx_data  = fetch_weather(city)
        combined = {**aq_data, **wx_data}
        if combined:
            save_reading(city["name"], combined, "openaq+owm")
    print("  Collection cycle complete.")


def run_scheduler():
    init_db()
    collect_all()  # Run once immediately
    schedule.every(30).minutes.do(collect_all)
    print("\n⏱  Scheduler running — collecting every 30 minutes. Ctrl+C to stop.\n")
    while True:
        schedule.run_pending()
        time.sleep(60)


if __name__ == "__main__":
    run_scheduler()
