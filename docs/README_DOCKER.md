# 🚀 SDTI - Software-Defined Tax Intelligence

Software-based tax intelligence system with portable and scalable architecture.

## 📋 Prerequisites

- **Docker** (version 20.10+)
- **Docker Compose** (version 2.0+)
- **Git** (to clone the repository)
- **8GB RAM** minimum (16GB recommended)
- **20GB free disk space**

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone <repository-url>
cd challenge-uoros
```

### 2. Configure Environment
```bash
# Copy configuration file
cp env.example .env

# Edit settings (optional)
nano .env
```

### 3. Start the System
```bash
# Start all services
./scripts/start.sh

# Or with real-time logs
./scripts/start.sh --logs
```

### 4. Access Services
- **API**: http://localhost:8000
- **Documentation**: http://localhost:8000/docs
- **GraphQL**: http://localhost:8000/graphql
- **Nginx (Proxy)**: http://localhost
- **Grafana**: http://localhost:3000 (admin/admin)
- **Prometheus**: http://localhost:9090

## 🏗️ Architecture

### Main Services
- **sdti-api**: FastAPI with GraphQL
- **postgres**: PostgreSQL database
- **redis**: Cache and events
- **nginx**: Reverse proxy and load balancer
- **prometheus**: Metrics collection
- **grafana**: Dashboards and visualization

### Optional Services
- **kafka**: Event streaming
- **zookeeper**: Kafka coordination
- **alertmanager**: Alert management

## 📊 Monitoring

### Grafana Dashboards
- **SDTI Overview**: System overview
- **API Metrics**: API metrics
- **Database Metrics**: Database metrics
- **System Resources**: System resources

### Configured Alerts
- High CPU/Memory usage
- API unavailable
- High Tax Risk Ratio
- Sync failures
- Disconnected connectors

## 🔧 Configuration

### Environment Variables (.env)
```bash
# Database
POSTGRES_DB=sdti
POSTGRES_USER=sdti_user
POSTGRES_PASSWORD=sdti_password

# API
SDTI_API_HOST=0.0.0.0
SDTI_API_PORT=8000
SDTI_LOG_LEVEL=INFO

# Monitoring
GRAFANA_ADMIN_PASSWORD=admin
PROMETHEUS_PORT=9090
```

### Application Configuration (config.yaml)
```yaml
api:
  host: "0.0.0.0"
  port: 8000

database:
  host: "postgres"
  port: 5432
  name: "sdti"
  user: "sdti_user"
  password: "sdti_password"

connectors:
  bank:
    type: "bank"
    csv_path: "data/bank_transactions.csv"
  excel_historical:
    type: "excel"
    file_path: "data/historical_data.xlsx"
```

## 🛠️ Management Scripts

### Start System
```bash
# Docker (Production)
./scripts/start.sh              # Start normally
./scripts/start.sh --logs        # Start with logs

# Local (Development)
./scripts/start_full_system.sh  # Start complete local system
```

### Stop System
```bash
# Docker (Production)
./scripts/stop.sh                # Stop normally
./scripts/stop.sh --clean        # Stop and clean volumes

# Local (Development)
pkill -f uvicorn && pkill -f streamlit  # Stop everything
```

### Backup and Restore
```bash
# Create backup
./scripts/backup.sh

# Restore backup
./scripts/restore.sh ./backups/sdti_backup_20240101_120000.tar.gz
```

### Useful Docker Commands
```bash
# View container status
docker-compose ps

# View logs
docker-compose logs -f

# Restart specific service
docker-compose restart sdti-api

# Execute command in container
docker-compose exec sdti-api bash

# Clean everything
docker-compose down -v
docker system prune -f
```

### Useful Local Commands
```bash
# Check process status
ps aux | grep -E "(uvicorn|streamlit)"

# Check ports in use
netstat -tlnp | grep -E "(8000|8500|8501|8502)"

# Stop and restart everything
pkill -f uvicorn && pkill -f streamlit && sleep 3 && ./scripts/start_full_system.sh

# Start individually
# API Backend
cd /home/unknown/Documents/challenge-uoros
source venv/bin/activate
python3 -m uvicorn src.api.server:app --host 0.0.0.0 --port 8000 --log-level info &

# Dashboard Principal (8500)
cd /home/unknown/Documents/challenge-uoros
source venv/bin/activate
streamlit run dashboards/dashboard.py --server.port 8500 --server.address 0.0.0.0 --server.headless true &

# Core Management (8501)
cd /home/unknown/Documents/challenge-uoros
source venv/bin/activate
streamlit run dashboards/core_frontend.py --server.port 8501 --server.address 0.0.0.0 --server.headless true &

# UDM Analysis (8502)
cd /home/unknown/Documents/challenge-uoros
source venv/bin/activate
streamlit run dashboards/udm_dashboard.py --server.port 8502 --server.address 0.0.0.0 --server.headless true &
```

## 🔌 Connectors

### Available Connectors
- **Bank Connector**: Bank integration
- **Excel Connector**: Spreadsheet import
- **Sage50 Connector**: Sage 50 integration
- **ERP Connector**: ERP system integration

### Configure Connectors
1. Edit the `config.yaml` file
2. Configure connection parameters
3. Restart the API: `docker-compose restart sdti-api`

## 📈 API Endpoints

### REST API
- `GET /` - API information
- `GET /health` - Health check
- `GET /api/data/unified` - Unified data
- `GET /api/metrics/trr` - Tax Risk Ratio
- `POST /api/sync` - Sync systems
- `GET /api/connectors` - List connectors

### GraphQL
- `POST /graphql` - GraphQL endpoint
- Queries: `connectorStatus`, `taxRiskRatio`, `unifiedData`
- Mutations: `syncAllSystems`, `migrateConnector`

## 🔒 Security

### Production Settings
1. **Change default passwords** in the `.env` file
2. **Configure SSL/TLS** in Nginx
3. **Restrict access** to monitoring services
4. **Configure firewall** for exposed ports
5. **Implement authentication** in the API

### SSL Configuration Example
```nginx
server {
    listen 443 ssl http2;
    ssl_certificate /etc/nginx/ssl/cert.pem;
    ssl_certificate_key /etc/nginx/ssl/key.pem;
    # ... rest of configuration
}
```

## 🐛 Troubleshooting

### Common Issues

#### API not responding
```bash
# Check logs
docker-compose logs sdti-api

# Check if database is running
docker-compose ps postgres

# Restart API
docker-compose restart sdti-api
```

#### Database não conecta
```bash
# Check if PostgreSQL is running
docker-compose logs postgres

# Check connectivity
docker-compose exec sdti-api ping postgres

# Restart database
docker-compose restart postgres
```

#### Grafana not loading
```bash
# Check logs
docker-compose logs grafana

# Check if Prometheus is running
docker-compose ps prometheus

# Restart Grafana
docker-compose restart grafana
```

### Important Logs
```bash
# API logs
docker-compose logs -f sdti-api

# Database logs
docker-compose logs -f postgres

# Nginx logs
docker-compose logs -f nginx

# All logs
docker-compose logs -f
```

## 📚 Additional Documentation

- [API Documentation](http://localhost:8000/docs)
- [Schema GraphQL](http://localhost:8000/graphql)
- [Grafana Dashboards](http://localhost:3000)
- [Prometheus Metrics](http://localhost:9090)

## 🤝 Support

For technical support:
1. Check logs: `docker-compose logs -f`
2. Check the API documentation
3. Check service status: `docker-compose ps`
4. Run tests: `docker-compose exec sdti-api python -m pytest`

## 📄 License

This project is under the MIT license. See the LICENSE file for more details.

---

**Developed with ❤️ for tax intelligence**
