# 🚀 SDTI - Quick Start

## ⚡ 3-Step Setup

### 1. Configure
```bash
cp env.example .env
```

### 2. Start
```bash
./scripts/start.sh
```

### 3. Access
- **API**: http://localhost:8000
- **Docs**: http://localhost:8000/docs
- **Grafana**: http://localhost:3000 (admin/admin)

## 🛠️ Useful Commands

### Docker (Production)
```bash
# Start system
./scripts/start.sh

# Stop system
./scripts/stop.sh

# Test system
./scripts/test.sh

# Create backup
./scripts/backup.sh

# View logs
docker-compose logs -f

# Service status
docker-compose ps
```

### Local (Development)
```bash
# Stop everything
pkill -f uvicorn && pkill -f streamlit

# Start system completo
./scripts/start_full_system.sh

# Stop and restart everything
pkill -f uvicorn && pkill -f streamlit && sleep 3 && ./scripts/start_full_system.sh

# Check status
ps aux | grep -E "(uvicorn|streamlit)"

# Check ports
netstat -tlnp | grep -E "(8000|8500|8501|8502)"
```

## 📊 Available Services

### Docker (Production)
| Service | URL | Description |
|---------|-----|-----------|
| API | http://localhost:8000 | REST API and GraphQL |
| Docs | http://localhost:8000/docs | Swagger Documentation |
| Nginx | http://localhost | Reverse proxy |
| Grafana | http://localhost:3000 | Dashboards |
| Prometheus | http://localhost:9090 | Metrics |

### Local (Development)
| Service | URL | Description |
|---------|-----|-----------|
| API | http://localhost:8000 | REST API and GraphQL |
| Docs | http://localhost:8000/docs | Swagger Documentation |
| Main Dashboard | http://localhost:8500 | Main Dashboard |
| Core Management | http://localhost:8501 | System Management |
| UDM Analysis | http://localhost:8502 | UDM Analysis |

## 🔧 Configuration

Edit the `.env` file to customize:
- Database passwords
- Service ports
- Monitoring settings

## 📚 Complete Documentation

See `README_DOCKER.md` for detailed documentation.

---

**Ready to use! 🎉**
