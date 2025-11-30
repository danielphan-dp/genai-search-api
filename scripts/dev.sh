#!/bin/bash
# Development server runner with hot-reload
#
# Usage: ./scripts/dev.sh
#
# This script starts the FastAPI server with hot-reload enabled.
# Any code changes will automatically restart the server.

set -e

echo "=========================================="
echo "  Member QA API - Development Server"
echo "=========================================="
echo ""
echo "  API Server:  http://localhost:8000"
echo "  API Docs:    http://localhost:8000/docs"
echo "  Health:      http://localhost:8000/health"
echo ""
echo "  Hot-reload is ENABLED - code changes"
echo "  will automatically restart the server."
echo ""
echo "  Press Ctrl+C to stop."
echo "=========================================="
echo ""

# Run uvicorn with hot-reload
uv run uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
