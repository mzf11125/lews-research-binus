#!/bin/bash

# LEWS Startup Script
# Starts all services in separate terminal windows

set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"

echo "========================================"
echo "  LEWS - Landslide Early Warning System"
echo "  Starting all services..."
echo "========================================"

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "Error: Docker is not running. Please start Docker first."
    exit 1
fi

# Start database
echo ""
echo "[1/4] Starting PostgreSQL + PostGIS..."
docker-compose up -d db
sleep 3

# Start backend
echo ""
echo "[2/4] Starting FastAPI Backend..."
cd backend
if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
fi
source venv/bin/activate
uvicorn app.main:app --reload --port 8000 &
BACKEND_PID=$!
echo "Backend started (PID: $BACKEND_PID)"
cd ..

# Start frontend
echo ""
echo "[3/4] Starting Next.js Frontend..."
cd frontend
if [ ! -d "node_modules" ]; then
    echo "Installing Node dependencies..."
    npm install
fi
npm run dev &
FRONTEND_PID=$!
echo "Frontend started (PID: $FRONTEND_PID)"
cd ..

# Instructions for simulator
echo ""
echo "[4/4] IoT Simulator (manual start)"
echo "   Run this in a separate terminal:"
echo "   cd iot_simulator && pip install -r requirements.txt"
echo "   python run_all.py"

echo ""
echo "========================================"
echo "  All services started!"
echo "========================================"
echo ""
echo "  Dashboard:  http://localhost:3000"
echo "  API Docs:   http://localhost:8000/docs"
echo "  API:        http://localhost:8000"
echo ""
echo "  Press Ctrl+C to stop backend and frontend"
echo "  Run 'docker-compose down' to stop database"
echo ""

# Handle shutdown
trap "echo ''; echo 'Stopping services...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM

# Wait for processes
wait
