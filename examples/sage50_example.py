"""
Sage 50 Connector Usage Example
Demonstrates how to connect and sync data with Sage 50
"""

import sys
import os
import pandas as pd
from datetime import datetime, timedelta

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from connectors.sage50_connector import Sage50Connector
from core.orchestrator import SDTIOrchestrator
from utils.config import load_config
from utils.logger import setup_logging


def main():
    """Main example of Sage 50 Connector usage."""
    
    # Setup logging
    setup_logging()
    
    print("=== SDTI Example - Sage 50 Connector ===\n")
    
    # Load configurations
    config = load_config()
    
    # Specific configuration for Sage 50
    sage_config = {
        "type": "sage50",
        "dsn": "Sage50",
        "database": "Sage50DB",
        "username": "admin",
        "password": "password123"
    }
    
    print("1. Initializing Sage 50 connector...")
    connector = Sage50Connector(sage_config)
    
    print("2. Connecting to Sage 50...")
    if connector.connect():
        print("✅ Connection established successfully!")
        
        # Data fetch example
        print("\n3. Fetching data from Sage 50...")
        try:
            # Query parameters for last 30 days
            end_date = datetime.now()
            start_date = end_date - timedelta(days=30)
            
            query_params = {
                "start_date": start_date,
                "end_date": end_date,
                "transaction_type": "invoice"
            }
            
            data = connector.fetch(query_params)
            
            if not data.empty:
                print(f"✅ Data found: {len(data)} records")
                print("\nFirst 5 records:")
                print(data.head().to_string())
                
                # Metrics calculation example
                total_amount = data['amount'].sum()
                print(f"\n💰 Total invoices: €{total_amount:,.2f}")
                
                # Data by type example
                by_type = data.groupby('type')['amount'].sum()
                print(f"\n📊 Revenue by type:")
                for ttype, amount in by_type.items():
                    print(f"  {ttype}: €{amount:,.2f}")
                
            else:
                print("⚠️  No data found")
                
        except Exception as e:
            print(f"❌ Error fetching data: {e}")
        
        # Connection validation example
        print("\n4. Validating connection...")
        if connector.validate_connection():
            print("✅ Connection still active")
        else:
            print("❌ Connection lost")
        
        # Connector information
        print("\n5. Connector information:")
        info = connector.get_connector_info()
        for key, value in info.items():
            print(f"  {key}: {value}")
        
        # Disconnect
        print("\n6. Disconnecting...")
        if connector.disconnect():
            print("✅ Disconnected successfully")
        else:
            print("❌ Error disconnecting")
            
    else:
        print("❌ Failed to connect to Sage 50")
        print("Check connection settings")


def example_orchestrator():
    """Example using the complete orchestrator."""
    
    print("\n=== SDTI Example - Complete Orchestrator ===\n")
    
    # Orchestrator configuration
    orchestrator_config = {
        "connectors": {
            "sage50": {
                "type": "sage50",
                "dsn": "Sage50",
                "database": "Sage50DB",
                "username": "admin",
                "password": "password123"
            },
            "bank": {
                "type": "bank",
                "csv_path": "data/bank_transactions.csv",
                "bank_name": "Demo Bank"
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
    
    print("2. Connecting all systems...")
    connection_results = orchestrator.connect_all()
    
    print("Connection results:")
    for name, success in connection_results.items():
        status = "✅" if success else "❌"
        print(f"  {status} {name}")
    
    print("\n3. Syncing data...")
    try:
        # Parameters for last 7 days
        end_date = datetime.now()
        start_date = end_date - timedelta(days=7)
        
        query_params = {
            "start_date": start_date,
            "end_date": end_date
        }
        
        system_data = orchestrator.sync_all_systems(query_params)
        
        print("Synced data:")
        for system, df in system_data.items():
            print(f"  {system}: {len(df)} records")
        
        print("\n4. Getting unified data...")
        unified_data = orchestrator.get_unified_data(query_params)
        
        if not unified_data.empty:
            print(f"✅ Unified data: {len(unified_data)} records")
            print(f"Systems: {unified_data['source_system'].unique()}")
        
        print("\n5. Calculating Tax Risk Ratio...")
        trr = orchestrator.calculate_tax_risk_ratio(start_date, end_date)
        print(f"TRR: {trr:.4f}")
        
        alert = orchestrator.check_tax_risk_alert(start_date, end_date)
        print(f"Alert: {alert['message']}")
        
    except Exception as e:
        print(f"❌ Sync error: {e}")
    
    print("\n6. Connector status:")
    status = orchestrator.get_connector_status()
    for name, info in status.items():
        connected = "✅" if info["connected"] else "❌"
        print(f"  {connected} {name}: {info['info']['type']}")
    
    print("\n7. Disconnecting all systems...")
    disconnect_results = orchestrator.disconnect_all()
    
    print("Disconnection results:")
    for name, success in disconnect_results.items():
        status = "✅" if success else "❌"
        print(f"  {status} {name}")


if __name__ == "__main__":
    # Run individual connector example
    main()
    
    # Run orchestrator example
    example_orchestrator()
    
    print("\n=== Example completed ===")
