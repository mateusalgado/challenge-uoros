#!/usr/bin/env python3
"""
Script to configure local SQLite database for SDTI demo
"""

import sqlite3
import pandas as pd
import os
from datetime import datetime
import sys

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

def create_database():
    """Cria banco de dados SQLite local."""
    
    # Conectar ao banco (cria se não existir)
    conn = sqlite3.connect('sdti_local.db')
    cursor = conn.cursor()
    
    print("🗄️ Criando banco de dados local SQLite...")
    
    # Criar tabela de transações unificadas
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS unified_transactions (
        id TEXT PRIMARY KEY,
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
        tags TEXT,
        metadata TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        source_created_at TIMESTAMP
    )
    ''')
    
    # Criar tabela de clientes unificados
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS unified_customers (
        id TEXT PRIMARY KEY,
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
        metadata TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Criar tabela de produtos unificados
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS unified_products (
        id TEXT PRIMARY KEY,
        external_id TEXT,
        source_system TEXT NOT NULL,
        name TEXT NOT NULL,
        code TEXT NOT NULL,
        description TEXT,
        category TEXT,
        unit_price REAL NOT NULL,
        currency TEXT DEFAULT 'EUR',
        status TEXT DEFAULT 'active',
        is_active BOOLEAN DEFAULT 1,
        metadata TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Criar tabela de logs de auditoria
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS audit_logs (
        id TEXT PRIMARY KEY,
        action TEXT NOT NULL,
        entity_type TEXT NOT NULL,
        entity_id TEXT NOT NULL,
        source_system TEXT NOT NULL,
        old_values TEXT,
        new_values TEXT,
        user_id TEXT,
        session_id TEXT,
        metadata TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Criar tabela de eventos do sistema
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS system_events (
        id TEXT PRIMARY KEY,
        event_type TEXT NOT NULL,
        event_data TEXT NOT NULL,
        source_system TEXT,
        user_id TEXT,
        session_id TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Criar tabela de métricas do sistema
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS system_metrics (
        id TEXT PRIMARY KEY,
        metric_name TEXT NOT NULL,
        metric_value REAL NOT NULL,
        metric_unit TEXT,
        source_system TEXT,
        tags TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Criar tabela de configurações do sistema
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS system_config (
        id TEXT PRIMARY KEY,
        config_key TEXT UNIQUE NOT NULL,
        config_value TEXT NOT NULL,
        description TEXT,
        is_active BOOLEAN DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Inserir configurações padrão
    configs = [
        ('trr_threshold', '0.15', 'Threshold para Tax Risk Ratio'),
        ('sync_interval_minutes', '60', 'Intervalo de sincronização em minutos'),
        ('max_retry_attempts', '3', 'Número máximo de tentativas de reconexão'),
        ('log_retention_days', '30', 'Dias de retenção de logs'),
        ('backup_enabled', 'true', 'Habilitar backups automáticos')
    ]
    
    for key, value, desc in configs:
        cursor.execute('''
        INSERT OR IGNORE INTO system_config (config_key, config_value, description)
        VALUES (?, ?, ?)
        ''', (key, value, desc))
    
    conn.commit()
    print("✅ Banco de dados criado com sucesso!")
    
    return conn

def populate_database(conn):
    """Popula o banco com dados de exemplo."""
    
    print("📊 Populando banco com dados de exemplo...")
    
    # Carregar dados bancários
    try:
        bank_data = pd.read_csv('data/bank_transactions.csv')
        bank_data['source_system'] = 'Bank'
        bank_data['date'] = pd.to_datetime(bank_data['date'])
        
        # Inserir transações bancárias
        for _, row in bank_data.iterrows():
            conn.execute('''
            INSERT OR REPLACE INTO unified_transactions (
                id, external_id, source_system, date, amount, description, type,
                reference, status, is_reconciled, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                f"BANK_{row['transaction_id']}",
                row['transaction_id'],
                'Bank',
                row['date'].strftime('%Y-%m-%d %H:%M:%S'),
                row['amount'],
                row['description'],
                row['type'],
                row['reference'],
                'completed',
                row['is_reconciled'],
                datetime.now(),
                datetime.now()
            ))
        
        print(f"✅ {len(bank_data)} transações bancárias inseridas")
        
    except Exception as e:
        print(f"❌ Erro ao carregar dados bancários: {e}")
    
    # Carregar dados ERP
    try:
        erp_data = pd.read_csv('data/erp_invoices.csv')
        erp_data['source_system'] = 'ERP'
        erp_data['date'] = pd.to_datetime(erp_data['date'])
        
        # Inserir faturas ERP
        for _, row in erp_data.iterrows():
            conn.execute('''
            INSERT OR REPLACE INTO unified_transactions (
                id, external_id, source_system, date, amount, description, type,
                customer_name, customer_code, reference, status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                f"ERP_{row['transaction_id']}",
                row['transaction_id'],
                'ERP',
                row['date'].strftime('%Y-%m-%d %H:%M:%S'),
                row['amount'],
                row['description'],
                row['type'],
                row['customer_name'],
                row['customer_code'],
                row['reference'],
                row['status'],
                datetime.now(),
                datetime.now()
            ))
        
        print(f"✅ {len(erp_data)} faturas ERP inseridas")
        
    except Exception as e:
        print(f"❌ Erro ao carregar dados ERP: {e}")
    
    # Inserir clientes únicos
    try:
        # Extrair clientes únicos dos dados ERP
        erp_data = pd.read_csv('data/erp_invoices.csv')
        unique_customers = erp_data[['customer_name', 'customer_code']].drop_duplicates()
        
        for _, row in unique_customers.iterrows():
            conn.execute('''
            INSERT OR IGNORE INTO unified_customers (
                id, source_system, name, code, status, is_active, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                f"CUST_{row['customer_code']}",
                'ERP',
                row['customer_name'],
                row['customer_code'],
                'active',
                1,
                datetime.now(),
                datetime.now()
            ))
        
        print(f"✅ {len(unique_customers)} clientes únicos inseridos")
        
    except Exception as e:
        print(f"❌ Erro ao inserir clientes: {e}")
    
    conn.commit()
    print("✅ Banco populado com sucesso!")

def show_database_stats(conn):
    """Mostra estatísticas do banco de dados."""
    
    print("\n📊 Estatísticas do Banco de Dados:")
    print("=" * 50)
    
    # Contar registros por tabela
    tables = [
        'unified_transactions',
        'unified_customers', 
        'unified_products',
        'audit_logs',
        'system_events',
        'system_metrics',
        'system_config'
    ]
    
    for table in tables:
        try:
            cursor = conn.execute(f'SELECT COUNT(*) FROM {table}')
            count = cursor.fetchone()[0]
            print(f"📋 {table}: {count:,} registros")
        except Exception as e:
            print(f"❌ Erro ao contar {table}: {e}")
    
    # Estatísticas de transações por sistema
    print("\n🔍 Transações por Sistema:")
    cursor = conn.execute('''
    SELECT source_system, COUNT(*) as count, SUM(amount) as total
    FROM unified_transactions 
    GROUP BY source_system
    ''')
    
    for row in cursor.fetchall():
        print(f"  {row[0]}: {row[1]:,} transações, €{row[2]:,.2f} total")
    
    # Tax Risk Ratio
    print("\n📈 Tax Risk Ratio:")
    cursor = conn.execute('''
    SELECT 
        (SELECT SUM(amount) FROM unified_transactions 
         WHERE source_system = 'Bank' AND is_reconciled = 0 AND amount > 10000) as unreconciled,
        (SELECT SUM(amount) FROM unified_transactions 
         WHERE source_system = 'ERP' AND type LIKE '%invoice%') as declared_revenue
    ''')
    
    result = cursor.fetchone()
    if result and result[1] and result[1] > 0:
        trr = result[0] / result[1] if result[0] else 0
        print(f"  TRR: {trr:.4f}")
        print(f"  Transações não reconciliadas > €10k: €{result[0] or 0:,.2f}")
        print(f"  Faturamento declarado: €{result[1]:,.2f}")
    else:
        print("  Não foi possível calcular o TRR")

def main():
    """Função principal."""
    
    print("🚀 SDTI - Configuração do Banco de Dados Local")
    print("=" * 50)
    
    # Criar banco
    conn = create_database()
    
    # Popular com dados
    populate_database(conn)
    
    # Mostrar estatísticas
    show_database_stats(conn)
    
    # Fechar conexão
    conn.close()
    
    print("\n✅ Configuração concluída!")
    print("📁 Banco de dados: sdti_local.db")
    print("🌐 Para usar no dashboard, execute: python dashboard_with_db.py")

if __name__ == "__main__":
    main()
