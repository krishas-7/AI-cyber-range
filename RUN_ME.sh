#!/bin/bash

echo "========================================"
echo "AI CYBER RANGE - Easy Setup"
echo "========================================"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python is not installed!"
    echo ""
    echo "Please install Python from: https://www.python.org/downloads/"
    exit 1
fi

echo "[1/3] Installing required packages..."
pip3 install -r requirements.txt

echo ""
echo "[2/3] Initializing database..."
python3 -c "from app import init_db; init_db()"

echo ""
echo "[3/3] Starting server..."
echo ""
echo "========================================"
echo "Server will start at: http://localhost:5000"
echo ""
echo "Login credentials:"
echo "  Admin:   admin / admin123"
echo "  Student: student / student123"
echo ""
echo "Press CTRL+C to stop the server"
echo "========================================"
echo ""

python3 app.py
