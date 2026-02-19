@echo off
echo ========================================
echo AI CYBER RANGE - Easy Setup
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed!
    echo.
    echo Please install Python from: https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation
    pause
    exit /b 1
)

echo [1/3] Installing required packages...
pip install -r requirements.txt

echo.
echo [2/3] Initializing database...
python -c "from app import init_db; init_db()"

echo.
echo [3/3] Starting server...
echo.
echo ========================================
echo Server will start at: http://localhost:5000
echo.
echo Login credentials:
echo   Admin:   admin / admin123
echo   Student: student / student123
echo.
echo Press CTRL+C to stop the server
echo ========================================
echo.

python app.py

pause
