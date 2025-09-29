#!/bin/bash
# SDTI restore script
# Restores database and configuration backup

set -e

if [ -z "$1" ]; then
    echo "❌ Usage: $0 <backup_file>"
    echo "💡 Example: $0 ./backups/sdti_backup_20240101_120000.tar.gz"
    exit 1
fi

BACKUP_FILE="$1"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")

if [ ! -f "$BACKUP_FILE" ]; then
    echo "❌ Backup file not found: $BACKUP_FILE"
    exit 1
fi

echo "🔄 Starting SDTI restoration..."

# Stop services
echo "🛑 Stopping services..."
docker-compose down

# Extract backup
echo "📦 Extracting backup..."
tar -xzf "$BACKUP_FILE" -C /tmp/

# Restore database
echo "🗄️ Restoring database..."
if [ -f "/tmp/sdti_db_*.sql" ]; then
    docker-compose up -d postgres
    sleep 10
    docker-compose exec -T postgres psql -U sdti_user -d sdti -f /tmp/sdti_db_*.sql
    echo "✅ Database restored"
else
    echo "⚠️ Database backup file not found"
fi

# Restore application data
echo "📁 Restoring application data..."
if [ -f "/tmp/sdti_data_*.tar.gz" ]; then
    tar -xzf /tmp/sdti_data_*.tar.gz
    echo "✅ Application data restored"
else
    echo "⚠️ Application data backup file not found"
fi

# Restore configurations
echo "⚙️ Restoring configurations..."
if [ -f "/tmp/sdti_config_*.tar.gz" ]; then
    tar -xzf /tmp/sdti_config_*.tar.gz
    echo "✅ Configurations restored"
else
    echo "⚠️ Configuration backup file not found"
fi

# Clean temporary files
echo "🧹 Cleaning temporary files..."
rm -rf /tmp/sdti_*

# Start services
echo "🚀 Starting services..."
docker-compose up -d

# Wait for services to be ready
echo "⏳ Waiting for services to be ready..."
sleep 30

# Check status
echo "🔍 Checking service status..."
docker-compose ps

echo ""
echo "✅ Restoration completed successfully!"
echo ""
echo "📊 Available services:"
echo "   • API: http://localhost:8000"
echo "   • Nginx: http://localhost"
echo "   • Grafana: http://localhost:3000"
echo "   • Prometheus: http://localhost:9090"
echo ""
echo "💡 To check logs: docker-compose logs -f"
