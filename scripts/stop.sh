#!/bin/bash

# LEWS Stop Script

echo "Stopping LEWS services..."

# Stop database
echo "Stopping database..."
docker-compose down

# Kill running processes
pkill -f "uvicorn app.main:app" 2>/dev/null && echo "Backend stopped" || echo "Backend not running"
pkill -f "next dev" 2>/dev/null && echo "Frontend stopped" || echo "Frontend not running"
pkill -f "python.*run_all.py" 2>/dev/null && echo "Simulator stopped" || echo "Simulator not running"

echo "All services stopped."
