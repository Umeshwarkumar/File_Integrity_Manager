@echo off
echo ============================================================
echo  FILE INTEGRITY MONITOR - STARTUP SCRIPT
echo ============================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://www.python.org/
    pause
    exit /b 1
)

echo [OK] Python is installed
echo.

REM Check if requirements are installed
echo Checking dependencies...
pip show Flask >nul 2>&1
if %errorlevel% neq 0 (
    echo [INFO] Installing dependencies...
    pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to install dependencies
        pause
        exit /b 1
    )
    echo [OK] Dependencies installed
) else (
    echo [OK] Dependencies already installed
)

echo.
echo ============================================================
echo  STARTING FILE INTEGRITY MONITOR
echo ============================================================
echo.
echo Server will start on: http://localhost:5000
echo.
echo Default credentials:
echo   Username: admin
echo   Password: admin123
echo.
echo [!] IMPORTANT: Change default password after first login!
echo.
echo Press Ctrl+C to stop the server
echo ============================================================
echo.

REM Start the server
cd backend
python app.py

REM If server exits
echo.
echo ============================================================
echo Server stopped
echo ============================================================
pause
