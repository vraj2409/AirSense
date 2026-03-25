"""
ml_models/train_models.py
─────────────────────────
Air Quality Prediction ML pipeline.
Trains XGBoost, Random Forest, LSTM (Keras), and Prophet models.
Saves trained models with joblib for deployment.

Usage:
    python ml_models/train_models.py
"""

import numpy as np
import pandas as pd
import sqlite3
import os
import joblib
import warnings
warnings.filterwarnings("ignore")

# ── DATA SIMULATION (replace with real CPCB/OpenAQ data) ──────────
def generate_synthetic_data(n_days=365):
    """Simulate hourly AQI data with realistic patterns."""
    print("📊 Generating synthetic training data…")
    np.random.seed(42)
    
    hours = pd.date_range("2023-01-01", periods=n_days*24, freq="h")
    df = pd.DataFrame(index=hours)
    df.index.name = "timestamp"
    
    # Time features
    df["hour"]        = df.index.hour
    df["day_of_week"] = df.index.dayofweek
    df["month"]       = df.index.month
    df["is_weekend"]  = (df["day_of_week"] >= 5).astype(int)
    
    # Seasonal base AQI (winter worse in India)
    seasonal = 120 + 60 * np.sin((df["month"] - 1) * np.pi / 6)
    
    # Rush hour peaks (8-10 AM, 5-8 PM)
    hour_pattern = (
        40 * np.exp(-((df["hour"] - 9)**2) / 4) +
        30 * np.exp(-((df["hour"] - 18)**2) / 4)
    )
    
    noise = np.random.normal(0, 15, len(df))
    df["aqi"] = (seasonal + hour_pattern + noise).clip(10, 500).round()
    
    # Pollutants
    df["pm25"]  = (df["aqi"] * 0.40 + np.random.normal(0,5,len(df))).clip(0,500).round(1)
    df["pm10"]  = (df["aqi"] * 0.70 + np.random.normal(0,8,len(df))).clip(0,600).round(1)
    df["no2"]   = (df["aqi"] * 0.25 + np.random.normal(0,3,len(df))).clip(0,200).round(1)
    df["so2"]   = (df["aqi"] * 0.10 + np.random.normal(0,2,len(df))).clip(0,100).round(1)
    df["co"]    = (df["aqi"] * 0.05 + np.random.normal(0,1,len(df))).clip(0,50).round(2)
    df["o3"]    = (50 + np.random.normal(0,20,len(df))).clip(0,200).round(1)
    
    # Weather features
    df["temperature"] = (25 - 15*np.sin((df["month"]-1)*np.pi/6) 
                         + np.random.normal(0,3,len(df))).round(1)
    df["humidity"]    = (60 + 20*np.sin((df["month"]-4)*np.pi/6) 
                         + np.random.normal(0,8,len(df))).clip(20,100).round(1)
    df["wind_speed"]  = np.random.exponential(10, len(df)).clip(0,50).round(1)
    
    # Lag features
    df["aqi_lag1"]  = df["aqi"].shift(1)
    df["aqi_lag3"]  = df["aqi"].shift(3)
    df["aqi_lag24"] = df["aqi"].shift(24)
    df["aqi_roll6"] = df["aqi"].rolling(6).mean()
    
    df.dropna(inplace=True)
    print(f"   ✓ {len(df)} hourly records generated")
    return df


def save_to_sqlite(df):
    """Save training data to SQLite database."""
    db_path = "data/aqi_data.sqlite"
    os.makedirs("data", exist_ok=True)
    conn = sqlite3.connect(db_path)
    df.to_sql("aqi_readings", conn, if_exists="replace")
    conn.close()
    print(f"   ✓ Saved to {db_path}")


# ── FEATURE COLUMNS ─────────────────────────────────────────────────
FEATURES = [
    "hour", "day_of_week", "month", "is_weekend",
    "temperature", "humidity", "wind_speed",
    "pm25", "pm10", "no2", "so2", "o3",
    "aqi_lag1", "aqi_lag3", "aqi_lag24", "aqi_roll6",
]
TARGET = "aqi"


def split_data(df):
    X = df[FEATURES]
    y = df[TARGET]
    split = int(len(df) * 0.8)
    return X[:split], X[split:], y[:split], y[split:]


# ── MODEL 1: XGBoost ────────────────────────────────────────────────
def train_xgboost(X_train, y_train, X_test, y_test):
    try:
        from xgboost import XGBRegressor
        from sklearn.metrics import mean_absolute_error, r2_score
        
        print("\n🌲 Training XGBoost…")
        model = XGBRegressor(
            n_estimators=300, learning_rate=0.05, max_depth=6,
            subsample=0.8, colsample_bytree=0.8, random_state=42,
            n_jobs=-1, verbosity=0
        )
        model.fit(X_train, y_train)
        preds = model.predict(X_test)
        mae = mean_absolute_error(y_test, preds)
        r2  = r2_score(y_test, preds)
        print(f"   MAE: {mae:.2f} | R²: {r2:.4f}")
        
        os.makedirs("ml_models/saved", exist_ok=True)
        joblib.dump(model, "ml_models/saved/xgboost_aqi.pkl")
        print("   ✓ Saved xgboost_aqi.pkl")
        return model
    except ImportError:
        print("   ⚠ xgboost not installed — skipping")
        return None


# ── MODEL 2: Random Forest ──────────────────────────────────────────
def train_random_forest(X_train, y_train, X_test, y_test):
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.metrics import mean_absolute_error, r2_score
    
    print("\n🌳 Training Random Forest…")
    model = RandomForestRegressor(
        n_estimators=200, max_depth=12, min_samples_leaf=5,
        random_state=42, n_jobs=-1
    )
    model.fit(X_train, y_train)
    preds = model.predict(X_test)
    mae = mean_absolute_error(y_test, preds)
    r2  = r2_score(y_test, preds)
    print(f"   MAE: {mae:.2f} | R²: {r2:.4f}")
    
    os.makedirs("ml_models/saved", exist_ok=True)
    joblib.dump(model, "ml_models/saved/random_forest_aqi.pkl")
    print("   ✓ Saved random_forest_aqi.pkl")
    return model


# ── MODEL 3: LSTM (Keras/TensorFlow) ───────────────────────────────
def train_lstm(df):
    try:
        import tensorflow as tf
        from sklearn.preprocessing import MinMaxScaler
        print("\n🧠 Training LSTM (Keras)…")
        
        scaler = MinMaxScaler()
        scaled = scaler.fit_transform(df[FEATURES + [TARGET]])
        
        SEQ_LEN = 24
        X_seq, y_seq = [], []
        for i in range(SEQ_LEN, len(scaled)):
            X_seq.append(scaled[i-SEQ_LEN:i, :-1])
            y_seq.append(scaled[i, -1])
        X_seq = np.array(X_seq)
        y_seq = np.array(y_seq)
        
        split = int(len(X_seq) * 0.8)
        X_tr, X_te = X_seq[:split], X_seq[split:]
        y_tr, y_te = y_seq[:split], y_seq[split:]
        
        model = tf.keras.Sequential([
            tf.keras.layers.LSTM(64, return_sequences=True, input_shape=(SEQ_LEN, len(FEATURES))),
            tf.keras.layers.Dropout(0.2),
            tf.keras.layers.LSTM(32),
            tf.keras.layers.Dropout(0.2),
            tf.keras.layers.Dense(16, activation="relu"),
            tf.keras.layers.Dense(1),
        ])
        model.compile(optimizer="adam", loss="mse", metrics=["mae"])
        
        cb = [tf.keras.callbacks.EarlyStopping(patience=5, restore_best_weights=True)]
        model.fit(X_tr, y_tr, epochs=30, batch_size=64, validation_split=0.1, 
                  callbacks=cb, verbose=0)
        
        loss, mae = model.evaluate(X_te, y_te, verbose=0)
        print(f"   MAE (scaled): {mae:.4f}")
        
        os.makedirs("ml_models/saved", exist_ok=True)
        model.save("ml_models/saved/lstm_aqi.keras")
        joblib.dump(scaler, "ml_models/saved/lstm_scaler.pkl")
        print("   ✓ Saved lstm_aqi.keras + scaler")
        return model
    except ImportError:
        print("   ⚠ tensorflow not installed — skipping LSTM")
        return None


# ── MODEL 4: Prophet ────────────────────────────────────────────────
def train_prophet(df):
    try:
        from prophet import Prophet
        print("\n📈 Training Prophet…")
        
        prophet_df = df[["aqi"]].reset_index()
        prophet_df.columns = ["ds", "y"]
        prophet_df["ds"] = pd.to_datetime(prophet_df["ds"])
        
        model = Prophet(
            seasonality_mode="multiplicative",
            daily_seasonality=True, weekly_seasonality=True,
            yearly_seasonality=True, changepoint_prior_scale=0.05
        )
        model.add_regressor("temperature") if "temperature" in df.columns else None
        train_data = prophet_df.iloc[:int(len(prophet_df)*0.8)]
        model.fit(train_data)
        
        os.makedirs("ml_models/saved", exist_ok=True)
        joblib.dump(model, "ml_models/saved/prophet_aqi.pkl")
        print("   ✓ Saved prophet_aqi.pkl")
        return model
    except ImportError:
        print("   ⚠ prophet not installed — skipping")
        return None


# ── MAIN ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("═" * 55)
    print("   AirSense ML Training Pipeline")
    print("═" * 55)
    
    df = generate_synthetic_data(365)
    save_to_sqlite(df)
    
    X_train, X_test, y_train, y_test = split_data(df)
    
    rf  = train_random_forest(X_train, y_train, X_test, y_test)
    xgb = train_xgboost(X_train, y_train, X_test, y_test)
    lstm = train_lstm(df)
    prophet = train_prophet(df)
    
    print("\n═" * 55)
    print("   ✅ Training complete!")
    print("   Models saved in ml_models/saved/")
    print("═" * 55)
