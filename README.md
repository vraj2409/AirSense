# 🌫️ AirSense — Air Quality Prediction & Health Risk Dashboard

> ML-powered AQI prediction and real-time health risk visualization for Indian cities.

![Tech Stack](https://img.shields.io/badge/Flask-3.0-blue) ![ML](https://img.shields.io/badge/XGBoost-2.0-orange) ![Maps](https://img.shields.io/badge/Leaflet.js-1.9-green)

---

## 🗂️ Project Structure

```
aqi_dashboard/
├── backend/
│   └── app.py                  # Flask REST API
├── frontend/
│   ├── templates/
│   │   └── index.html          # Main dashboard HTML
│   └── static/
│       ├── css/style.css       # Dark theme stylesheet
│       └── js/dashboard.js     # Interactive map & charts
├── ml_models/
│   ├── train_models.py         # XGBoost / RF / LSTM / Prophet trainer
│   └── saved/                  # Trained model files (after training)
├── data/
│   └── collect_data.py         # OpenAQ + OpenWeatherMap collector
├── requirements.txt
└── README.md
```

---

## ⚡ Quick Start

### 1. Clone & Install
```bash
cd aqi_dashboard
pip install -r requirements.txt
```

### 2. Run the Dashboard
```bash
cd backend
python app.py
```
Open http://localhost:5000 in your browser.

---

## 🤖 ML Pipeline

### Train Models
```bash
python ml_models/train_models.py
```

This trains 4 models:
| Model | Library | Use Case |
|---|---|---|
| **XGBoost** | xgboost | Short-term hourly prediction |
| **Random Forest** | scikit-learn | Robust baseline |
| **LSTM** | Keras/TensorFlow | Sequential pattern learning |
| **Prophet** | Meta Prophet | Seasonal trend forecasting |

---

## 📡 Data Collection

### Set up live data collection:
```bash
export OPENWEATHER_KEY=your_openweathermap_key
python data/collect_data.py
```

**Data Sources:**
- [OpenAQ](https://openaq.org) — Free air quality API (no key needed)
- [OpenWeatherMap](https://openweathermap.org/api) — Free tier (1000 calls/day)
- CPCB India — Central Pollution Control Board

---

## 🔌 REST API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/` | GET | Dashboard HTML |
| `/api/cities` | GET | All cities with current AQI |
| `/api/city/<name>` | GET | Detailed city data + hourly + history |
| `/api/stats` | GET | Aggregate statistics |
| `/api/predict/<name>` | GET | ML forecast (24h default) |

### Example:
```bash
curl http://localhost:5000/api/city/Delhi
curl http://localhost:5000/api/predict/Mumbai?hours=48
```

---

## 🎯 Features

- **Interactive Map** — Leaflet.js with color-coded AQI markers
- **ML Forecasting** — 24-hour AQI prediction with confidence intervals
- **Pollutant Breakdown** — PM2.5, PM10, NO₂, SO₂, CO, O₃
- **Health Advisories** — Risk-based health recommendations
- **7-Day History** — Historical AQI trends per city
- **Auto-Refresh** — Live updates every 60 seconds
- **20 Cities** — Major Indian metros including Delhi, Mumbai, Bangalore

---

## 🏥 AQI Health Risk Scale

| AQI Range | Category | Action |
|---|---|---|
| 0–50 | 🟢 Good | No action needed |
| 51–100 | 🟡 Moderate | Sensitive groups caution |
| 101–150 | 🟠 Unhealthy (Sensitive) | Reduce outdoor activity |
| 151–200 | 🔴 Unhealthy | Avoid outdoor exertion |
| 201–300 | 🟣 Very Unhealthy | Stay indoors |
| 301+ | ⚫ Hazardous | Emergency conditions |

---

## 🔧 Configuration

Edit `backend/app.py` to:
- Add more cities to `CITIES` list
- Connect real ML models from `ml_models/saved/`
- Add authentication for production use

---

## 📦 Tech Stack (per spec)

| Layer | Technologies |
|---|---|
| **Data Collection** | OpenAQ API, CPCB India, OpenWeatherMap, requests, schedule |
| **Data Processing** | pandas, numpy, scikit-learn, missingno, SQLite/CSV |
| **ML Modeling** | XGBoost, Random Forest, LSTM (Keras), Prophet, joblib |
| **Visualization** | Chart.js, Leaflet.js (Folium/Plotly/Seaborn for analysis) |
| **Backend** | Flask, Flask-CORS, Jinja2, REST API |
| **Frontend** | HTML5/CSS3, JavaScript, Leaflet.js, Bootstrap 5 |

---

## 📝 License
MIT — Free to use and modify.
