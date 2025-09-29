#!/bin/bash
# Script to stop SDTI
# Stops all services and cleans resources

set -e

echo "🛑 Stopping SDTI - Software-Defined Tax Intelligence"

# Stop containers
echo "📦 Stopping containers..."
docker-compose down

# Remove volumes (optional)
if [ "$1" = "--clean" ]; then
    echo "🧹 Cleaning volumes and data..."
    docker-compose down -v
    docker system prune -f
    echo "✅ Cleanup completed"
fi

# Show status
echo "📊 Container status:"
docker-compose ps

echo ""
echo "✅ SDTI stopped successfully!"
echo ""
echo "💡 To start again: ./scripts/start.sh"
echo "💡 To clean everything: ./scripts/stop.sh --clean"
