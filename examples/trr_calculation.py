"""
Tax Risk Ratio (TRR) Calculation Example
Demonstrates how to calculate and interpret TRR using data from multiple systems
"""

import sys
import os
import pandas as pd
from datetime import datetime, timedelta

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.core.orchestrator import SDTIOrchestrator
from src.utils.config import load_config
from src.utils.logger import setup_logging


def create_sample_data():
    """Creates sample data for TRR demonstration."""
    
    print("Creating sample data...")
    
    # Create data directory if it doesn't exist
    os.makedirs("data", exist_ok=True)
    
    # Bank sample data (unreconciled transactions)
    bank_data = pd.DataFrame({
        'transaction_id': [f'BANK_{i:04d}' for i in range(1, 21)],
        'date': pd.date_range(start='2024-01-01', periods=20, freq='D'),
        'amount': [15000, 25000, 12000, 30000, 18000, 22000, 16000, 28000, 14000, 32000,
                   17000, 26000, 19000, 24000, 13000, 29000, 21000, 27000, 15000, 31000],
        'description': [f'Transfer {i}' for i in range(1, 21)],
        'type': 'bank_transfer',
        'is_reconciled': [False] * 15 + [True] * 5,  # 15 unreconciled, 5 reconciled
        'account_number': '123456789',
        'bank_code': 'DEMO001'
    })
    
    bank_data.to_csv("data/bank_transactions.csv", index=False)
    print("✅ Bank data created: data/bank_transactions.csv")
    
    # ERP sample data (issued invoices)
    erp_data = pd.DataFrame({
        'transaction_id': [f'ERP_{i:04d}' for i in range(1, 31)],
        'date': pd.date_range(start='2024-01-01', periods=30, freq='D'),
        'amount': [5000, 8000, 12000, 15000, 18000, 22000, 25000, 28000, 32000, 35000,
                   38000, 42000, 45000, 48000, 52000, 55000, 58000, 62000, 65000, 68000,
                   72000, 75000, 78000, 82000, 85000, 88000, 92000, 95000, 98000, 100000],
        'description': [f'Invoice {i}' for i in range(1, 31)],
        'type': 'invoice',
        'customer_name': [f'Customer {i % 10 + 1}' for i in range(30)],
        'customer_code': [f'CUST_{i % 10 + 1:03d}' for i in range(30)],
        'status': 'completed'
    })
    
    erp_data.to_csv("data/erp_invoices.csv", index=False)
    print("✅ ERP data created: data/erp_invoices.csv")
    
    # Excel sample data (historical and forecasts)
    excel_data = pd.DataFrame({
        'date': pd.date_range(start='2023-01-01', periods=365, freq='D'),
        'amount': [1000 + (i % 30) * 100 for i in range(365)],
        'description': [f'Historical transaction {i}' for i in range(365)],
        'type': 'historical',
        'category': 'revenue',
        'confidence': 0.8
    })
    
    # Add historical adjustment factor
    adjustment_data = pd.DataFrame({
        'date': ['2024-01-01'],
        'amount': [0.95],  # Fator de ajuste de 95%
        'description': ['Historical adjustment factor'],
        'type': 'historical_adjustment',
        'category': 'adjustment'
    })
    
    excel_data = pd.concat([excel_data, adjustment_data], ignore_index=True)
    excel_data.to_excel("data/historical_data.xlsx", index=False)
    print("✅ Historical data created: data/historical_data.xlsx")


def calculate_trr_manually():
    """Calculates TRR manually for demonstration."""
    
    print("\n=== Manual TRR Calculation ===\n")
    
    # Load data
    bank_data = pd.read_csv("data/bank_transactions.csv")
    erp_data = pd.read_csv("data/erp_invoices.csv")
    excel_data = pd.read_excel("data/historical_data.xlsx")
    
    print("1. Analyzing bank data...")
    print(f"   Total transactions: {len(bank_data)}")
    print(f"   Transactions > €10k: {len(bank_data[bank_data['amount'] > 10000])}")
    
    # Unreconciled transactions > €10k
    unreconciled = bank_data[
        (bank_data['amount'] > 10000) & 
        (bank_data['is_reconciled'] == False)
    ]
    
    unreconciled_amount = unreconciled['amount'].sum()
    print(f"   Unreconciled transactions > €10k: {len(unreconciled)}")
    print(f"   Total unreconciled amount: €{unreconciled_amount:,.2f}")
    
    print("\n2. Analyzing ERP data...")
    print(f"   Total invoices: {len(erp_data)}")
    
    # Declared revenue
    declared_revenue = erp_data['amount'].sum()
    print(f"   Total declared revenue: €{declared_revenue:,.2f}")
    
    print("\n3. Analyzing historical data...")
    print(f"   Total historical records: {len(excel_data)}")
    
    # Historical adjustment factor
    historical_adjustment = excel_data[
        excel_data['type'] == 'historical_adjustment'
    ]['amount'].iloc[0] if len(excel_data[excel_data['type'] == 'historical_adjustment']) > 0 else 1.0
    
    print(f"   Historical adjustment factor: {historical_adjustment:.2f}")
    
    print("\n4. Calculating TRR...")
    print("   Formula: TRR = (Unreconciled transactions > €10k) / (Declared revenue) * Historical adjustment")
    print(f"   TRR = (€{unreconciled_amount:,.2f}) / (€{declared_revenue:,.2f}) * {historical_adjustment:.2f}")
    
    trr = (unreconciled_amount / declared_revenue) * historical_adjustment
    print(f"   TRR = {trr:.4f}")
    
    print("\n5. Interpreting result...")
    threshold = 0.15
    if trr > threshold:
        print(f"   ⚠️  TAX RISK ALERT!")
        print(f"   TRR ({trr:.4f}) > Threshold ({threshold})")
        print(f"   Risk: HIGH")
    else:
        print(f"   ✅ Normal tax risk")
        print(f"   TRR ({trr:.4f}) <= Threshold ({threshold})")
        print(f"   Risk: LOW")
    
    return trr


def calculate_trr_with_orchestrator():
    """Calculates TRR using the SDTI orchestrator."""
    
    print("\n=== TRR Calculation with SDTI Orchestrator ===\n")
    
    # Orchestrator configuration
    orchestrator_config = {
        "connectors": {
            "bank": {
                "type": "bank",
                "csv_path": "data/bank_transactions.csv",
                "bank_name": "Demo Bank"
            },
            "sage50": {
                "type": "sage50",
                "dsn": "Sage50",
                "database": "Sage50DB",
                "username": "admin",
                "password": "password123"
            },
            "excel": {
                "type": "excel",
                "file_path": "data/historical_data.xlsx",
                "data_type": "historical"
            }
        }
    }
    
    print("1. Initializing orchestrator...")
    orchestrator = SDTIOrchestrator(orchestrator_config)
    
    print("2. Connecting systems...")
    connection_results = orchestrator.connect_all()
    
    print("Connection status:")
    for name, success in connection_results.items():
        status = "✅" if success else "❌"
        print(f"   {status} {name}")
    
    print("\n3. Calculating TRR...")
    try:
        # Analysis period (last 30 days)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        
        trr = orchestrator.calculate_tax_risk_ratio(start_date, end_date)
        print(f"   Calculated TRR: {trr:.4f}")
        
        print("\n4. Checking risk alert...")
        alert = orchestrator.check_tax_risk_alert(start_date, end_date)
        
        print(f"   TRR: {alert['trr']:.4f}")
        print(f"   Threshold: {alert['threshold']}")
        print(f"   Alert: {'YES' if alert['is_alert'] else 'NO'}")
        print(f"   Risk level: {alert['risk_level']}")
        print(f"   Message: {alert['message']}")
        
        print("\n5. Unified data...")
        unified_data = orchestrator.get_unified_data({
            "start_date": start_date,
            "end_date": end_date
        })
        
        print(f"   Total unified records: {len(unified_data)}")
        if not unified_data.empty:
            print(f"   Systems: {unified_data['source_system'].unique()}")
            print(f"   Total amount: €{unified_data['amount'].sum():,.2f}")
        
    except Exception as e:
        print(f"❌ Calculation error: {e}")
    
    print("\n6. Disconnecting systems...")
    orchestrator.disconnect_all()
    print("✅ Systems disconnected")


def demonstrate_migration():
    """Demonstrates connector migration (Sage50 → SAP)."""
    
    print("\n=== Connector Migration Demonstration ===\n")
    
    # Initial configuration with Sage50
    initial_config = {
        "connectors": {
            "erp": {
                "type": "sage50",
                "dsn": "Sage50",
                "database": "Sage50DB",
                "username": "admin",
                "password": "password123"
            }
        }
    }
    
    print("1. Initial system with Sage50...")
    orchestrator = SDTIOrchestrator(initial_config)
    orchestrator.connect_all()
    
    print("   Active connectors:")
    status = orchestrator.get_connector_status()
    for name, info in status.items():
        print(f"   - {name}: {info['info']['type']}")
    
    print("\n2. Simulating migration to SAP...")
    
    # New SAP connector configuration
    sap_config = {
        "type": "sap",
        "host": "sap-server.company.com",
        "port": 8000,
        "client": "100",
        "username": "sap_user",
        "password": "sap_password",
        "system_id": "PRD"
    }
    
    try:
        # Migrate connector
        orchestrator.migrate_connector("erp", "sap", sap_config)
        print("   ✅ Migration completed successfully!")
        
        print("\n   Connectors after migration:")
        status = orchestrator.get_connector_status()
        for name, info in status.items():
            print(f"   - {name}: {info['info']['type']}")
        
        print("\n   ✅ Client didn't notice the change - data continues in the same format!")
        
    except Exception as e:
        print(f"   ❌ Migration error: {e}")
    
    print("\n3. Disconnecting systems...")
    orchestrator.disconnect_all()


def main():
    """Main function of the example."""
    
    # Setup logging
    setup_logging()
    
    print("=== SDTI Example - Tax Risk Ratio (TRR) ===\n")
    
    # Create sample data
    create_sample_data()
    
    # Calculate TRR manually
    trr_manual = calculate_trr_manually()
    
    # Calculate TRR with orchestrator
    calculate_trr_with_orchestrator()
    
    # Demonstrate migration
    demonstrate_migration()
    
    print("\n=== Example completed ===")
    print(f"\nResumo:")
    print(f"- Calculated TRR: {trr_manual:.4f}")
    print(f"- Threshold: 0.15")
    print(f"- Status: {'ALERT' if trr_manual > 0.15 else 'NORMAL'}")


if __name__ == "__main__":
    main()
