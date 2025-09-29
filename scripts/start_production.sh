#!/bin/bash
# SDTI startup script in production mode (sem Docker)
# Runs the system directly with Python

set -e

echo "🚀 Starting SDTI - Software-Defined Tax Intelligence (Production Mode)"

# Check if Python está instalado
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install o Python 3 first."
    exit 1
fi

# Check if o virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Ativar virtual environment
echo "🔧 Ativando virtual environment..."
source venv/bin/activate

# Instalar dependências
echo "📚 Instalando dependências..."
pip install -r requirements.txt

# Criar diretórios necessários
echo "📁 Creating diretórios necessários..."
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

# Check if o arquivo de configuração exists
if [ ! -f "config/config.yaml" ]; then
    echo "⚠️ Arquivo config/config.yaml não encontrado. Usando configuração padrão."
fi

# Iniciar servidor
echo "🚀 Starting servidor API..."
echo ""
echo "📊 Serviços disponíveis:"
echo "   • API: http://localhost:8000"
echo "   • Documentação: http://localhost:8000/docs"
echo "   • GraphQL: http://localhost:8000/graphql"
echo "   • Health Check: http://localhost:8000/health"
echo ""
echo "💡 Para parar o servidor, pressione Ctrl+C"
echo ""

# Executar servidor
python -m uvicorn src.api.server:app --host 0.0.0.0 --port 8000 --reload
