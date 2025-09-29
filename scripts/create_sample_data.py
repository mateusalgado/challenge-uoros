#!/usr/bin/env python3
"""
Script to create sample Excel data
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os

def create_sample_excel_data():
    """Creates sample Excel data for demonstration."""
    
    print("📊 Creating sample data em Excel...")
    
    # Criar directory de dados if it does not exist
    os.makedirs("data", exist_ok=True)
    
    # 1. Historical data de transactions
    print("  - Creating historical data...")
    np.random.seed(42)  # Para resultados reproduzíveis
    
    start_date = datetime.now() - timedelta(days=90)
    dates = [start_date + timedelta(days=i) for i in range(90)]
    
    historical_data = []
    for i, date in enumerate(dates):
        # Simular diferentes tipos de transactions
        transaction_types = ['invoice', 'payment', 'refund', 'adjustment']
        amounts = np.random.normal(5000, 2000, 1)[0]  # Média 5000, desvio 2000
        
        # Garantir valores positivos
        amount = max(100, abs(amounts))
        
        historical_data.append({
            'date': date,
            'amount': round(amount, 2),
            'description': f'Transação {i+1}',
            'type': np.random.choice(transaction_types),
            'category': np.random.choice(['revenue', 'expense', 'adjustment']),
            'customer_name': f'Cliente {i % 20 + 1}',
            'customer_code': f'CUST_{i % 20 + 1:03d}',
            'status': 'completed',
            'confidence': 0.8 + np.random.random() * 0.2
        })
    
    df_historical = pd.DataFrame(historical_data)
    df_historical.to_excel("data/historical_data.xlsx", index=False)
    print(f"    ✅ {len(df_historical)} registros históricos criados")
    
    # 2. Dados de previsões
    print("  - Creating dados de previsões...")
    forecast_data = []
    for i in range(30):  # Próximos 30 dias
        date = datetime.now() + timedelta(days=i)
        amount = np.random.normal(6000, 1500, 1)[0]
        amount = max(500, abs(amount))
        
        forecast_data.append({
            'forecast_date': date,
            'forecast_amount': round(amount, 2),
            'description': f'Previsão {i+1}',
            'type': 'forecast',
            'category': 'revenue',
            'confidence': 0.7 + np.random.random() * 0.3
        })
    
    df_forecast = pd.DataFrame(forecast_data)
    df_forecast.to_excel("data/forecast_data.xlsx", index=False)
    print(f"    ✅ {len(df_forecast)} previsões criadas")
    
    # 3. Dados de configuração
    print("  - Creating dados de configuração...")
    config_data = [
        {'key': 'trr_threshold', 'value': 0.15, 'description': 'Threshold para Tax Risk Ratio'},
        {'key': 'sync_interval', 'value': 60, 'description': 'Intervalo de sincronização (minutos)'},
        {'key': 'max_retry_attempts', 'value': 3, 'description': 'Máximo de tentativas de reconexão'},
        {'key': 'historical_adjustment', 'value': 0.95, 'description': 'Fator de ajuste histórico'},
        {'key': 'alert_email', 'value': 'admin@empresa.com', 'description': 'Email para alertas'}
    ]
    
    df_config = pd.DataFrame(config_data)
    df_config.to_excel("data/config_data.xlsx", index=False)
    print(f"    ✅ {len(df_config)} configurações criadas")
    
    # 4. Dados bancários (CSV)
    print("  - Creating dados bancários...")
    bank_data = []
    for i in range(50):
        date = start_date + timedelta(days=np.random.randint(0, 90))
        amount = np.random.normal(8000, 3000, 1)[0]
        amount = max(1000, abs(amount))
        
        bank_data.append({
            'transaction_id': f'BANK_{i+1:04d}',
            'date': date,
            'amount': round(amount, 2),
            'description': f'Transferência bancária {i+1}',
            'type': 'bank_transfer',
            'is_reconciled': np.random.choice([True, False], p=[0.3, 0.7]),
            'account_number': '123456789',
            'bank_code': 'DEMO001',
            'reference': f'REF_{i+1:06d}'
        })
    
    df_bank = pd.DataFrame(bank_data)
    df_bank.to_csv("data/bank_transactions.csv", index=False)
    print(f"    ✅ {len(df_bank)} transactions bancárias criadas")
    
    # 5. Dados de ERP (faturas)
    print("  - Creating dados de ERP...")
    erp_data = []
    for i in range(100):
        date = start_date + timedelta(days=np.random.randint(0, 90))
        amount = np.random.normal(12000, 4000, 1)[0]
        amount = max(2000, abs(amount))
        
        erp_data.append({
            'transaction_id': f'ERP_{i+1:04d}',
            'date': date,
            'amount': round(amount, 2),
            'description': f'Fatura {i+1}',
            'type': 'invoice',
            'customer_name': f'Cliente {i % 30 + 1}',
            'customer_code': f'CUST_{i % 30 + 1:03d}',
            'status': 'completed',
            'reference': f'INV_{i+1:06d}'
        })
    
    df_erp = pd.DataFrame(erp_data)
    df_erp.to_csv("data/erp_invoices.csv", index=False)
    print(f"    ✅ {len(df_erp)} faturas ERP criadas")
    
    print("\n📁 Arquivos criados:")
    print("  - data/historical_data.xlsx")
    print("  - data/forecast_data.xlsx") 
    print("  - data/config_data.xlsx")
    print("  - data/bank_transactions.csv")
    print("  - data/erp_invoices.csv")
    
    return True

if __name__ == "__main__":
    create_sample_excel_data()
    print("\n🎉 Dados de exemplo criados com success!")

