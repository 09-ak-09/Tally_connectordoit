#!/bin/bash

# Tally PostgreSQL Connector Startup Script

echo "=========================================="
echo "  Tally PostgreSQL Connector"
echo "=========================================="
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install/upgrade requirements
echo "Checking dependencies..."
pip install -q -r requirements.txt

# Start the server
echo ""
echo "Starting FastAPI server..."
echo "API Documentation: http://localhost:8000/api/v1/docs"
echo ""
echo "Press Ctrl+C to stop the server"
echo "=========================================="
echo ""

# Run the application
uvicorn app.main:app --host 0.0.0.0 --port 8010 --reload