#!/bin/bash
# AirSense Dashboard — Quick Start Script

echo "═══════════════════════════════════════════════"
echo "   🌫️  AirSense Air Quality Dashboard"
echo "═══════════════════════════════════════════════"

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 not found. Please install Python 3.9+"
    exit 1
fi

# Install dependencies
echo "📦 Installing dependencies…"
pip install flask flask-cors requests schedule pandas numpy scikit-learn xgboost joblib 2>/dev/null

echo ""
echo "🚀 Starting Flask server…"
echo "   Dashboard: http://localhost:5000"
echo "   API docs:  http://localhost:5000/api/cities"
echo ""
echo "   Press Ctrl+C to stop."
echo "═══════════════════════════════════════════════"

cd "$(dirname "$0")/backend"
python3 app.py
