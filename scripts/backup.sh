#!/bin/bash
# SDTI backup script
# Backs up database and configurations

set -e

# Configuration
BACKUP_DIR="./backups"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="sdti_backup_${TIMESTAMP}.tar.gz"

echo "💾 Starting SDTI backup..."

# Create backup directory
mkdir -p "$BACKUP_DIR"

# PostgreSQL database backup
echo "🗄️ Backing up database..."
docker-compose exec -T postgres pg_dump -U sdti_user -d sdti > "$BACKUP_DIR/sdti_db_${TIMESTAMP}.sql"

# Application data backup
echo "📁 Backing up application data..."
tar -czf "$BACKUP_DIR/sdti_data_${TIMESTAMP}.tar.gz" \
    --exclude='venv*' \
    --exclude='__pycache__' \
    --exclude='*.pyc' \
    --exclude='.git' \
    data/ logs/ config/config.yaml

# Docker configuration backup
echo "🐳 Backing up Docker configurations..."
tar -czf "$BACKUP_DIR/sdti_config_${TIMESTAMP}.tar.gz" \
    docker-compose.yml \
    Dockerfile \
    nginx.conf \
    prometheus.yml \
    alert_rules.yml \
    grafana/ \
    scripts/ \
    .env

# Create complete backup
echo "📦 Creating complete backup..."
tar -czf "$BACKUP_DIR/$BACKUP_FILE" \
    "$BACKUP_DIR/sdti_db_${TIMESTAMP}.sql" \
    "$BACKUP_DIR/sdti_data_${TIMESTAMP}.tar.gz" \
    "$BACKUP_DIR/sdti_config_${TIMESTAMP}.tar.gz"

# Clean temporary files
rm -f "$BACKUP_DIR/sdti_db_${TIMESTAMP}.sql"
rm -f "$BACKUP_DIR/sdti_data_${TIMESTAMP}.tar.gz"
rm -f "$BACKUP_DIR/sdti_config_${TIMESTAMP}.tar.gz"

# Show backup information
BACKUP_SIZE=$(du -h "$BACKUP_DIR/$BACKUP_FILE" | cut -f1)
echo ""
echo "✅ Backup completed successfully!"
echo "📁 File: $BACKUP_DIR/$BACKUP_FILE"
echo "📊 Size: $BACKUP_SIZE"
echo ""
echo "💡 To restore: ./scripts/restore.sh $BACKUP_DIR/$BACKUP_FILE"

# Clean old backups (keep last 7 days)
echo "🧹 Cleaning old backups..."
find "$BACKUP_DIR" -name "sdti_backup_*.tar.gz" -mtime +7 -delete
echo "✅ Cleanup completed"
