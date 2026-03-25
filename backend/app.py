from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
import json
import random
import math
from datetime import datetime, timedelta
import numpy as np

app = Flask(__name__, template_folder='../frontend/templates', static_folder='../frontend/static')
CORS(app)

# ─── Simulated city data for India ───────────────────────────────────────────
CITIES = [
    {"name": "Delhi",        "lat": 28.6139,  "lon": 77.2090,  "base_aqi": 185, "population": 32941000},
    {"name": "Mumbai",       "lat": 19.0760,  "lon": 72.8777,  "base_aqi": 115, "population": 20667656},
    {"name": "Kolkata",      "lat": 22.5726,  "lon": 88.3639,  "base_aqi": 145, "population": 14850000},
    {"name": "Chennai",      "lat": 13.0827,  "lon": 80.2707,  "base_aqi": 90,  "population": 10971108},
    {"name": "Bangalore",    "lat": 12.9716,  "lon": 77.5946,  "base_aqi": 95,  "population": 12765000},
    {"name": "Hyderabad",    "lat": 17.3850,  "lon": 78.4867,  "base_aqi": 100, "population": 10268653},
    {"name": "Ahmedabad",    "lat": 23.0225,  "lon": 72.5714,  "base_aqi": 135, "population": 8059441},
    {"name": "Pune",         "lat": 18.5204,  "lon": 73.8567,  "base_aqi": 105, "population": 7276000},
    {"name": "Surat",        "lat": 21.1702,  "lon": 72.8311,  "base_aqi": 120, "population": 7784276},
    {"name": "Jaipur",       "lat": 26.9124,  "lon": 75.7873,  "base_aqi": 140, "population": 3046163},
    {"name": "Lucknow",      "lat": 26.8467,  "lon": 80.9462,  "base_aqi": 160, "population": 3741169},
    {"name": "Kanpur",       "lat": 26.4499,  "lon": 80.3319,  "base_aqi": 175, "population": 2920496},
    {"name": "Nagpur",       "lat": 21.1458,  "lon": 79.0882,  "base_aqi": 110, "population": 2497777},
    {"name": "Patna",        "lat": 25.5941,  "lon": 85.1376,  "base_aqi": 155, "population": 2046652},
    {"name": "Vadodara",     "lat": 22.3072,  "lon": 73.1812,  "base_aqi": 118, "population": 1817191},
    {"name": "Bhopal",       "lat": 23.2599,  "lon": 77.4126,  "base_aqi": 125, "population": 1795648},
    {"name": "Indore",       "lat": 22.7196,  "lon": 75.8577,  "base_aqi": 115, "population": 1964086},
    {"name": "Anand",        "lat": 22.5645,  "lon": 72.9289,  "base_aqi": 95,  "population": 197832},
    {"name": "Visakhapatnam","lat": 17.6868,  "lon": 83.2185,  "base_aqi": 88,  "population": 2035922},
    {"name": "Agra",         "lat": 27.1767,  "lon": 78.0081,  "base_aqi": 170, "population": 1760285},
]

POLLUTANTS = ["PM2.5", "PM10", "NO2", "SO2", "CO", "O3"]

def get_aqi_category(aqi):
    if aqi <= 50:   return {"label": "Good",          "color": "#00e400", "risk": "Low",       "icon": "check-circle"}
    if aqi <= 100:  return {"label": "Moderate",      "color": "#ffff00", "risk": "Moderate",  "icon": "info"}
    if aqi <= 150:  return {"label": "Unhealthy*",    "color": "#ff7e00", "risk": "High",      "icon": "alert-triangle"}
    if aqi <= 200:  return {"label": "Unhealthy",     "color": "#ff0000", "risk": "Very High", "icon": "alert-triangle"}
    if aqi <= 300:  return {"label": "Very Unhealthy","color": "#8f3f97", "risk": "Severe",    "icon": "shield"}
    return                 {"label": "Hazardous",     "color": "#7e0023", "risk": "Critical",  "icon": "shield"}

def simulate_aqi(base, hour=None):
    if hour is None:
        hour = datetime.now().hour
    # Morning rush + evening rush pattern
    hour_factor = 1 + 0.3 * math.sin((hour - 8) * math.pi / 12)
    noise = random.uniform(-15, 15)
    return max(10, int(base * hour_factor + noise))

def simulate_pollutants(aqi):
    return {
        "PM2.5": round(aqi * 0.4 + random.uniform(-5, 5), 1),
        "PM10":  round(aqi * 0.7 + random.uniform(-8, 8), 1),
        "NO2":   round(aqi * 0.25 + random.uniform(-3, 3), 1),
        "SO2":   round(aqi * 0.1 + random.uniform(-2, 2), 1),
        "CO":    round(aqi * 0.05 + random.uniform(-1, 1), 2),
        "O3":    round(50 + random.uniform(-20, 20), 1),
    }

def ml_predict_aqi(city_name, hours_ahead=24):
    city = next((c for c in CITIES if c["name"] == city_name), None)
    if not city:
        return []
    base = city["base_aqi"]
    predictions = []
    now = datetime.now()
    for i in range(hours_ahead):
        future = now + timedelta(hours=i)
        # Simulate ML prediction with trend + seasonal
        trend = random.uniform(-2, 1)  # slight downward pressure (wind)
        predicted = simulate_aqi(base + i * trend, future.hour)
        cat = get_aqi_category(predicted)
        predictions.append({
            "hour": future.strftime("%H:00"),
            "datetime": future.strftime("%Y-%m-%d %H:%M"),
            "aqi": predicted,
            "category": cat["label"],
            "color": cat["color"],
            "confidence": round(random.uniform(0.78, 0.96), 2),
        })
    return predictions

# ─── Routes ──────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/cities", methods=["GET"])
def get_cities():
    result = []
    for city in CITIES:
        aqi = simulate_aqi(city["base_aqi"])
        cat = get_aqi_category(aqi)
        pollutants = simulate_pollutants(aqi)
        result.append({
            "name": city["name"],
            "lat": city["lat"],
            "lon": city["lon"],
            "aqi": aqi,
            "population": city["population"],
            "category": cat["label"],
            "color": cat["color"],
            "risk": cat["risk"],
            
            "pollutants": pollutants,
        })
    return jsonify(result)

@app.route("/api/city/<city_name>", methods=["GET"])
def get_city_detail(city_name):
    city = next((c for c in CITIES if c["name"].lower() == city_name.lower()), None)
    if not city:
        return jsonify({"error": "City not found"}), 404

    aqi = simulate_aqi(city["base_aqi"])
    cat = get_aqi_category(aqi)
    pollutants = simulate_pollutants(aqi)

    # Historical 7-day data
    history = []
    for i in range(7, 0, -1):
        day = datetime.now() - timedelta(days=i)
        daily_aqi = simulate_aqi(city["base_aqi"] + random.randint(-20, 20))
        dc = get_aqi_category(daily_aqi)
        history.append({
            "date": day.strftime("%b %d"),
            "aqi": daily_aqi,
            "color": dc["color"],
            "category": dc["label"],
        })

    # 24h hourly trend
    hourly = []
    for h in range(24):
        haqi = simulate_aqi(city["base_aqi"], h)
        hc = get_aqi_category(haqi)
        hourly.append({"hour": f"{h:02d}:00", "aqi": haqi, "color": hc["color"]})

    predictions = ml_predict_aqi(city["name"], 24)

    health_advice = {
        "Good":          "Air quality is satisfactory. Enjoy outdoor activities!",
        "Moderate":      "Unusually sensitive individuals should limit prolonged outdoor exertion.",
        "Unhealthy*":    "Sensitive groups should reduce prolonged outdoor activities.",
        "Unhealthy":     "Everyone should reduce prolonged or heavy exertion outdoors.",
        "Very Unhealthy":"Avoid all outdoor activities. Stay indoors with air purifier.",
        "Hazardous":     "EMERGENCY: Remain indoors. Seek medical attention if symptoms worsen.",
    }

    return jsonify({
        "name": city["name"],
        "lat": city["lat"],
        "lon": city["lon"],
        "aqi": aqi,
        "population": city["population"],
        "category": cat["label"],
        "color": cat["color"],
        "risk": cat["risk"],
        
        "pollutants": pollutants,
        "history": history,
        "hourly": hourly,
        "predictions": predictions,
        "health_advice": health_advice.get(cat["label"], "Monitor air quality regularly."),
        "updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })

@app.route("/api/stats", methods=["GET"])
def get_stats():
    aqis = [simulate_aqi(c["base_aqi"]) for c in CITIES]
    cats = [get_aqi_category(a)["label"] for a in aqis]
    return jsonify({
        "total_cities": len(CITIES),
        "avg_aqi": round(sum(aqis) / len(aqis)),
        "max_aqi": max(aqis),
        "min_aqi": min(aqis),
        "worst_city": CITIES[aqis.index(max(aqis))]["name"],
        "best_city": CITIES[aqis.index(min(aqis))]["name"],
        "hazardous_count": sum(1 for a in aqis if a > 300),
        "unhealthy_count": sum(1 for a in aqis if 150 < a <= 300),
        "moderate_count": sum(1 for a in aqis if 50 < a <= 150),
        "good_count": sum(1 for a in aqis if a <= 50),
        "timestamp": datetime.now().isoformat(),
    })

@app.route("/api/predict/<city_name>", methods=["GET"])
def predict(city_name):
    hours = int(request.args.get("hours", 24))
    predictions = ml_predict_aqi(city_name, hours)
    return jsonify({"city": city_name, "predictions": predictions})

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
