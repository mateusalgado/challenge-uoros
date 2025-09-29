#!/bin/bash
# Script para iniciar o SDTI completo (Backend + Frontend)
# Executa API e dashboards juntos

set -e

echo "🚀 Starting Complete SDTI - Backend + Frontend"

# Verificar se Python está instalado
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 não está instalado. Por favor, instale o Python 3 primeiro."
    exit 1
fi

# Verificar se o virtual environment existe
if [ ! -d "venv" ]; then
    echo "📦 Criando virtual environment..."
    python3 -m venv venv
fi

# Ativar virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Instalar dependencies
echo "📚 Installing dependencies..."
pip install -r requirements.txt

# Instalar Streamlit se não estiver instalado
if ! python -c "import streamlit" 2>/dev/null; then
    echo "📊 Installing Streamlit..."
    pip install streamlit plotly
fi

# Criar diretórios necessários
echo "📁 Criando diretórios necessários..."
mkdir -p logs data

# Configurar banco de dados SQLite
echo "🗄️ Configurando banco de dados SQLite..."
python3 -c "
import sqlite3
import os

# Criar banco SQLite local
conn = sqlite3.connect('sdti_local.db')
cursor = conn.cursor()

# Criar tabelas básicas
cursor.execute('''
CREATE TABLE IF NOT EXISTS unified_transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    external_id TEXT,
    source_system TEXT NOT NULL,
    date TIMESTAMP NOT NULL,
    amount REAL NOT NULL,
    description TEXT,
    type TEXT,
    category TEXT,
    customer_name TEXT,
    customer_code TEXT,
    customer_id TEXT,
    status TEXT DEFAULT 'active',
    is_reconciled BOOLEAN DEFAULT 0,
    is_exported BOOLEAN DEFAULT 0,
    reference TEXT,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS unified_customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    external_id TEXT,
    source_system TEXT NOT NULL,
    name TEXT NOT NULL,
    code TEXT NOT NULL,
    email TEXT,
    phone TEXT,
    address TEXT,
    city TEXT,
    postal_code TEXT,
    country TEXT,
    tax_id TEXT,
    vat_number TEXT,
    status TEXT DEFAULT 'active',
    is_active BOOLEAN DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
''')

# Inserir dados de exemplo
cursor.execute('''
INSERT OR IGNORE INTO unified_transactions 
(source_system, date, amount, description, type, category, customer_name)
VALUES 
('bank', '2024-01-15 10:30:00', 1500.00, 'Pagamento cliente ABC', 'receipt', 'sales', 'Cliente ABC'),
('bank', '2024-01-16 14:20:00', -200.00, 'Taxa bancária', 'fee', 'banking', 'Banco XYZ'),
('excel', '2024-01-17 09:15:00', 3200.50, 'Venda produto X', 'receipt', 'sales', 'Cliente DEF'),
('erp', '2024-01-18 11:45:00', 850.75, 'Serviço consultoria', 'receipt', 'services', 'Cliente GHI'),
('bank', '2024-01-19 16:30:00', -50.00, 'Taxa de manutenção', 'fee', 'banking', 'Banco XYZ')
''')

cursor.execute('''
INSERT OR IGNORE INTO unified_customers 
(source_system, name, code, email, phone, city)
VALUES 
('bank', 'Cliente ABC', 'C001', 'abc@email.com', '123456789', 'Lisboa'),
('excel', 'Cliente DEF', 'C002', 'def@email.com', '987654321', 'Porto'),
('erp', 'Cliente GHI', 'C003', 'ghi@email.com', '555666777', 'Braga'),
('bank', 'Banco XYZ', 'B001', 'contato@banco.pt', '800123456', 'Lisboa')
''')

conn.commit()
conn.close()
print('✅ Banco de dados SQLite configurado com sucesso!')
"

# Função para iniciar API em background
start_api() {
    echo "🚀 Iniciando API SDTI..."
    python -m uvicorn src.api.server:app --host 0.0.0.0 --port 8000 --reload &
    API_PID=$!
    echo "✅ API iniciada (PID: $API_PID)"
}

# Função para iniciar dashboards
start_dashboards() {
    echo "📊 Iniciando dashboards..."
    
    # Dashboard principal
    streamlit run dashboards/dashboard.py --server.port 8500 --server.address 0.0.0.0 --server.headless true &
    DASHBOARD_PID=$!
    echo "✅ Dashboard principal iniciado (PID: $DASHBOARD_PID)"
    
    # Core Management
    streamlit run dashboards/core_frontend.py --server.port 8501 --server.address 0.0.0.0 --server.headless true &
    CORE_PID=$!
    echo "✅ Core Management iniciado (PID: $CORE_PID)"
    
    # UDM Dashboard
    streamlit run dashboards/udm_dashboard.py --server.port 8502 --server.address 0.0.0.0 --server.headless true &
    UDM_PID=$!
    echo "✅ UDM Dashboard iniciado (PID: $UDM_PID)"
}

# Função para aguardar serviços ficarem prontos
wait_for_services() {
    echo "⏳ Aguardando serviços ficarem prontos..."
    sleep 10
    
    # Verificar API
    for i in {1..10}; do
        if curl -f http://localhost:8000/health &> /dev/null; then
            echo "✅ API está funcionando!"
            break
        else
            echo "⏳ Aguardando API... (tentativa $i/10)"
            sleep 5
        fi
    done
    
    # Verificar dashboards
    for i in {1..5}; do
        if curl -f http://localhost:8500 &> /dev/null; then
            echo "✅ Dashboard principal está funcionando!"
            break
        else
            echo "⏳ Aguardando dashboard... (tentativa $i/5)"
            sleep 3
        fi
    done
}

# Função para mostrar status
show_status() {
    echo ""
    echo "🎉 SDTI Completo iniciado com sucesso!"
    echo ""
    echo "📊 Serviços disponíveis:"
    echo "   • API: http://localhost:8000"
    echo "   • Docs: http://localhost:8000/docs"
    echo "   • GraphQL: http://localhost:8000/graphql"
    echo "   • Health: http://localhost:8000/health"
    echo ""
    echo "📊 Dashboards disponíveis:"
    echo "   • Dashboard Principal: http://localhost:8500"
    echo "   • Core Management: http://localhost:8501"
    echo "   • UDM Analysis: http://localhost:8502"
    echo ""
    echo "💡 Para parar o sistema: Ctrl+C"
    echo ""
}

# Função para limpar processos
cleanup() {
    echo ""
    echo "🛑 Parando SDTI..."
    
    # Parar API
    if [ ! -z "$API_PID" ]; then
        kill $API_PID 2>/dev/null || true
        echo "✅ API parada"
    fi
    
    # Parar dashboards
    pkill -f streamlit 2>/dev/null || true
    echo "✅ Dashboards parados"
    
    echo "✅ Sistema parado com sucesso!"
    exit 0
}

# Configurar trap para limpeza
trap cleanup SIGINT SIGTERM

# Iniciar serviços
start_api
start_dashboards
wait_for_services
show_status

# Manter rodando
echo "🔄 Sistema rodando... (Ctrl+C para parar)"
while true; do
    sleep 1
done
