# SDTI - Software-Defined Tax Intelligence

## 🧠 Overview

SDTI is a data orchestration and abstraction platform that enables transparent integration with legacy systems (ERP, CRM, banks, etc.) without code rewriting. The modular connector-based architecture allows system migrations in days, not months.

## 🚀 Quick Start

### Run Complete System

```bash
# Start entire system (recommended)
./scripts/start_full_system.sh
```

### Available Services

- **API Backend:** http://localhost:8000
- **Documentation:** http://localhost:8000/docs  
- **Main Dashboard:** http://localhost:8500
- **Core Management:** http://localhost:8501
- **UDM Analysis:** http://localhost:8502

## 🏗️ Architecture

```
┌────────────────────────────────────┐
│        SDTI Core Platform          │
├────────────────────────────────────┤
│  🧠 Orchestration & Integration     │
│  📊 Unified Data Model (UDM)        │
│  📡 Internal API Layer (GraphQL)   │
└──────────────┬─────────────────────┘
               │
               ▼
┌────────────────────────────────────────────────────────┐
│                  Connector Layer                        │
├────────────────────────────────────────────────────────┤
│ Sage 50 Connector (ODBC)    │ Excel Connector (Pandas) │
│ Bank Connector (API/CSV)    │ ERP Connector (REST)     │
└────────────────────────────────────────────────────────┘
               │
               ▼
┌────────────────────────────────────┐
│    Data Lake / DB (SQLite)         │
│    + Event Bus (Kafka/RabbitMQ)    │
└────────────────────────────────────┘
```

## 📊 Tax Risk Ratio (TRR)

Combined metric that predicts tax risks:

```
TRR = (Σ transactions > €10k not reconciled in bank) 
      / (Σ revenue declared in ERP)
      * adjustment based on history (Excel)
```

**Alert**: If TRR > 0.15, imminent tax risk.

## 🛠️ Management Commands

### Stop System

```bash
# Stop everything at once
pkill -f uvicorn && pkill -f streamlit

# Stop individually
pkill -f uvicorn          # Stop API Backend
pkill -f streamlit        # Stop all dashboards
```

### Check Status

```bash
# Check processes
ps aux | grep -E "(uvicorn|streamlit)"

# Check ports
netstat -tlnp | grep -E "(8000|8500|8501|8502)"
```

### Restart System

```bash
# Stop and restart everything
pkill -f uvicorn && pkill -f streamlit && sleep 3 && ./scripts/start_full_system.sh
```

## 🧪 Tests and Utilities

### Run Tests

```bash
# All tests
python scripts/run_tests.py

# Specific tests
python scripts/run_tests.py connectors
python scripts/run_tests.py metrics
```

### Useful Scripts

```bash
# Setup local database
python scripts/setup_local_db.py

# Create sample data
python scripts/create_sample_data.py

# Complete demonstration
python scripts/demo_completo.py
```

## 📁 Project Structure

```
📁 challenge-uoros/
├── 📄 requirements.txt               # Python dependencies
├── 📄 README.md                      # Main documentation
│
├── 📁 config/                        # Centralized configurations
│   ├── config.yaml                   # Main configuration
│   ├── prometheus.yml                # Prometheus configuration
│   └── nginx.conf                    # Nginx configuration
│
├── 📁 scripts/                       # Utility scripts
│   ├── start_full_system.sh          # Start complete system
│   ├── run_tests.py                  # Run tests
│   ├── setup_local_db.py             # Setup local database
│   └── create_sample_data.py         # Create sample data
│
├── 📁 src/                           # Main source code
│   ├── api/                          # FastAPI
│   ├── connectors/                   # System connectors
│   ├── core/                         # Core logic
│   └── utils/                        # Utilities
│
├── 📁 dashboards/                    # Streamlit dashboards
│   ├── dashboard.py                  # Main Dashboard (8500)
│   ├── core_frontend.py              # Core Management (8501)
│   └── udm_dashboard.py              # UDM Analysis (8502)
│
├── 📁 data/                          # Sample data
│   ├── bank_transactions.csv
│   ├── erp_invoices.csv
│   └── *.xlsx
│
└── 📁 tests/                         # Automated tests
    ├── test_connectors.py
    ├── test_metrics.py
    └── test_sdti.py
```

## 🔧 Technical Stack

- **Python** – connectors and orchestration
- **FastAPI + Strawberry GraphQL** – unified API
- **Pandas** – data transformation and normalization
- **SQLite** – unified storage
- **Streamlit** – interactive dashboards
- **Docker** – isolation and fast deployment

