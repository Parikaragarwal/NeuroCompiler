#!/bin/bash
# Script to cleanly restart the NeuroCompiler backend container

# Exit on error
set -e

echo "🛑 Stopping existing backend containers..."
docker compose -f NC-backend/docker-compose.yml down

echo "🚀 Starting backend container (rebuilding image)..."
docker compose -f NC-backend/docker-compose.yml up --build -d

echo "✅ Backend successfully started and is running on http://localhost:8000"
echo "Check logs with: docker compose -f NC-backend/docker-compose.yml logs -f"
