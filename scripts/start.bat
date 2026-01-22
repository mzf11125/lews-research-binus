@echo off
REM LEWS Startup Script for Windows

setlocal enabledelayedexpansion

echo ========================================
echo   LEWS - Landslide Early Warning System
echo   Starting all services...
echo ========================================

REM Check if Docker is running
docker info >nul 2>&1
if errorlevel 1 (
    echo Error: Docker is not running. Please start Docker Desktop first.
    pause
    exit /b 1
)

REM Start database
echo.
echo [1/4] Starting PostgreSQL + PostGIS...
docker-compose up -d db
timeout /t 3 /nobreak >nul

REM Start backend
echo.
echo [2/4] Starting FastAPI Backend...
cd backend
if not exist "venv" (
    echo Creating Python virtual environment...
    python -m venv venv
    call venv\Scripts\activate.bat
    pip install -r requirements.txt
)
call venv\Scripts\activate.bat
start "LEWS Backend" cmd /k "uvicorn app.main:app --reload --port 8000"
cd ..

REM Start frontend
echo.
echo [3/4] Starting Next.js Frontend...
cd frontend
if not exist "node_modules" (
    echo Installing Node dependencies...
    call npm install
)
start "LEWS Frontend" cmd /k "npm run dev"
cd ..

REM Instructions for simulator
echo.
echo [4/4] IoT Simulator (manual start)
echo    Run this in a separate terminal:
echo    cd iot_simulator
echo    pip install -r requirements.txt
echo    python run_all.py

echo.
echo ========================================
echo   All services started!
echo ========================================
echo.
echo   Dashboard:  http://localhost:3000
echo   API Docs:   http://localhost:8000/docs
echo   API:        http://localhost:8000
echo.
echo   Close this window to keep services running.
echo   Run 'docker-compose down' to stop database.
echo.
pause
