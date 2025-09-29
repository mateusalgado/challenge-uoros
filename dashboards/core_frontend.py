#!/usr/bin/env python3
"""
SDTI Core Frontend - System Management
Interface for managing connectors, data lake and UDM
"""

import streamlit as st
import pandas as pd
import sqlite3
import os
import sys
from datetime import datetime
import time

# Add src to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from src.core.orchestrator import SDTIOrchestrator
from src.utils.config import load_config

st.set_page_config(
    page_title="SDTI Core Management",
    page_icon="🎛️",
    layout="wide"
)

st.title("🎛️ SDTI Core Management")
st.markdown("**SDTI System Management - Connectors, Data Lake and UDM**")

def get_orchestrator():
    """Gets orchestrator instance."""
    try:
        config = load_config("config/config.yaml")
        return SDTIOrchestrator(config)
    except Exception as e:
        st.error(f"Error creating orchestrator: {e}")
        return None

def load_system_status():
    """Loads system status from UDM only."""
    try:
        import sqlite3
        import pandas as pd
        
        # Check UDM status
        conn = sqlite3.connect('sdti_local.db')
        cursor = conn.cursor()
        
        # Count transactions in UDM
        cursor.execute('SELECT COUNT(*) FROM unified_transactions;')
        udm_count = cursor.fetchone()[0]
        
        # Connector status (simulated based on UDM)
        connector_status = {
            'bank': {'connected': udm_count > 0, 'last_sync': None, 'error': None},
            'excel': {'connected': udm_count > 0, 'last_sync': None, 'error': None},
            'erp': {'connected': udm_count > 0, 'last_sync': None, 'error': None}
        }
        
        # Database status
        db_status = {
            'udm_transactions': udm_count,
            'database_connected': True,
            'last_update': None
        }
        
        conn.close()
        return connector_status, db_status
        
    except Exception as e:
        st.error(f"Error loading status: {e}")
        return {}, {}

def load_system_status_fresh():
    """Loads fresh system status without cache."""
    try:
        orchestrator = get_orchestrator()
        if orchestrator is None:
            return {}, {}
        
        # Connector status
        connector_status = orchestrator.get_connector_status()
        
        # Database status - force fresh check
        db_status = check_database_status_fresh()
        
        return connector_status, db_status
        
    except Exception as e:
        st.error(f"Error loading status: {e}")
        return {}, {}

def _safe_strftime(date_value):
    """Safely converts date to string, handling NaT."""
    try:
        if pd.isna(date_value) or date_value is None:
            return datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        if hasattr(date_value, 'strftime'):
            return date_value.strftime('%Y-%m-%d %H:%M:%S')
        else:
            return str(date_value)
    except:
        return datetime.now().strftime('%Y-%m-%d %H:%M:%S')

def check_database_status():
    """Checks database status."""
    try:
        if os.path.exists('sdti_local.db'):
            conn = sqlite3.connect('sdti_local.db')
            cursor = conn.execute("SELECT COUNT(*) FROM unified_transactions")
            transaction_count = cursor.fetchone()[0]
            conn.close()
            
            return {
                'status': 'connected',
                'type': 'SQLite',
                'file': 'sdti_local.db',
                'transactions': transaction_count
            }
        else:
            return {
                'status': 'disconnected',
                'type': 'None',
                'file': 'N/A',
                'transactions': 0
            }
    except Exception as e:
        return {
            'status': 'error',
            'type': 'Error',
            'file': str(e),
            'transactions': 0
        }

def check_database_status_fresh():
    """Checks database status with fresh data (no cache)."""
    try:
        if os.path.exists('sdti_local.db'):
            conn = sqlite3.connect('sdti_local.db')
            cursor = conn.execute("SELECT COUNT(*) FROM unified_transactions")
            transaction_count = cursor.fetchone()[0]
            conn.close()
            
            return {
                'status': 'connected',
                'type': 'SQLite',
                'file': 'sdti_local.db',
                'transactions': transaction_count
            }
        else:
            return {
                'status': 'disconnected',
                'type': 'None',
                'file': 'N/A',
                'transactions': 0
            }
    except Exception as e:
        return {
            'status': 'error',
            'type': 'Error',
            'file': str(e),
            'transactions': 0
        }

def main():
    """Main function of Core Frontend."""
    
    # Sidebar
    st.sidebar.title("🎛️ Core Control")
    
    # Control buttons
    if st.sidebar.button("🔄 Reload Status", type="primary"):
        st.cache_data.clear()
        st.rerun()
    
    if st.sidebar.button("📊 Sync Data"):
        with st.spinner("Syncing data..."):
            try:
                orchestrator = get_orchestrator()
                if orchestrator:
                    # Connect all connectors
                    connection_results = orchestrator.connect_all()
                    connected_count = sum(1 for success in connection_results.values() if success)
                    
                    if connected_count > 0:
                        # Sync data from last 30 days
                        from datetime import datetime, timedelta
                        end_date = datetime.now()
                        start_date = end_date - timedelta(days=30)
                        
                        query_params = {
                            "start_date": start_date,
                            "end_date": end_date
                        }
                        
                        # Get unified data
                        unified_data = orchestrator.get_unified_data(query_params)
                        
                        # Save to Data Lake
                        if not unified_data.empty:
                            conn = sqlite3.connect('sdti_local.db')
                            
                            # Clear old data
                            conn.execute("DELETE FROM unified_transactions")
                            
                            # Insert new data
                            for _, row in unified_data.iterrows():
                                # Ensure amount is not None or NaN
                                amount = row.get('amount', 0)
                                if pd.isna(amount) or amount is None:
                                    amount = 0.0
                                else:
                                    amount = float(amount)
                                
                                # Ensure other fields are not None
                                def safe_value(value, default=''):
                                    if pd.isna(value) or value is None:
                                        return default
                                    return str(value)
                                
                                conn.execute('''
                                INSERT INTO unified_transactions (
                                    id, external_id, source_system, date, amount, description, type,
                                    category, customer_name, customer_code, customer_id, status,
                                    is_reconciled, is_exported, reference, notes, created_at, updated_at
                                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                                ''', (
                                    safe_value(row.get('id', '')),
                                    safe_value(row.get('external_id', '')),
                                    safe_value(row.get('source_system', '')),
                                    _safe_strftime(row.get('date', datetime.now())),
                                    amount,
                                    safe_value(row.get('description', '')),
                                    safe_value(row.get('type', '')),
                                    safe_value(row.get('category', '')),
                                    safe_value(row.get('customer_name', '')),
                                    safe_value(row.get('customer_code', '')),
                                    safe_value(row.get('customer_id', '')),
                                    safe_value(row.get('status', 'active')),
                                    bool(row.get('is_reconciled', False)),
                                    bool(row.get('is_exported', False)),
                                    safe_value(row.get('reference', '')),
                                    safe_value(row.get('notes', '')),
                                    _safe_strftime(datetime.now()),
                                    _safe_strftime(datetime.now())
                                ))
                            
                            conn.commit()
                            conn.close()
                            
                            st.success(f"✅ {len(unified_data)} records synced to Data Lake!")
                            st.cache_data.clear()  # Clear cache to update data
                        else:
                            st.warning("⚠️ No data found via connectors, trying direct CSV file sync...")
                            
                            # Direct CSV file sync
                            try:
                                # Load bank data
                                bank_data = pd.read_csv('data/bank_transactions.csv')
                                bank_data['source_system'] = 'Bank'
                                bank_data['date'] = pd.to_datetime(bank_data['date'])
                                
                                # Load ERP data
                                erp_data = pd.read_csv('data/erp_invoices.csv')
                                erp_data['source_system'] = 'ERP'
                                erp_data['date'] = pd.to_datetime(erp_data['date'])
                                
                                # Combine data
                                combined_data = pd.concat([bank_data, erp_data], ignore_index=True)
                                
                                if not combined_data.empty:
                                    conn = sqlite3.connect('sdti_local.db')
                                    
                                    # Clear old data
                                    conn.execute("DELETE FROM unified_transactions")
                                    
                                    # Insert CSV data
                                    for _, row in combined_data.iterrows():
                                        # Ensure amount is not None or NaN
                                        amount = row.get('amount', 0)
                                        if pd.isna(amount) or amount is None:
                                            amount = 0.0
                                        else:
                                            amount = float(amount)
                                        
                                        # Ensure other fields are not None
                                        def safe_value(value, default=''):
                                            if pd.isna(value) or value is None:
                                                return default
                                            return str(value)
                                        
                                        conn.execute('''
                                        INSERT INTO unified_transactions (
                                            id, external_id, source_system, date, amount, description, type,
                                            category, customer_name, customer_code, customer_id, status,
                                            is_reconciled, is_exported, reference, notes, created_at, updated_at
                                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                                        ''', (
                                            safe_value(row.get('transaction_id', row.get('id', ''))),
                                            safe_value(row.get('transaction_id', row.get('id', ''))),
                                            safe_value(row.get('source_system', '')),
                                            _safe_strftime(row.get('date', datetime.now())),
                                            amount,
                                            safe_value(row.get('description', '')),
                                            safe_value(row.get('type', '')),
                                            safe_value(row.get('category', '')),
                                            safe_value(row.get('customer_name', '')),
                                            safe_value(row.get('customer_code', '')),
                                            safe_value(row.get('customer_id', '')),
                                            safe_value(row.get('status', 'active')),
                                            bool(row.get('is_reconciled', False)),
                                            bool(row.get('is_exported', False)),
                                            safe_value(row.get('reference', '')),
                                            safe_value(row.get('notes', '')),
                                            _safe_strftime(datetime.now()),
                                            _safe_strftime(datetime.now())
                                        ))
                                    
                                    conn.commit()
                                    conn.close()
                                    
                                    st.success(f"✅ {len(combined_data)} records synced directly from CSV files!")
                                    st.cache_data.clear()
                                else:
                                    st.error("❌ No data found in CSV files")
                                    
                            except Exception as e:
                                st.error(f"❌ Error in direct sync: {e}")
                    else:
                        st.error("❌ No connectors connected")
                else:
                    st.error("❌ Orchestrator not available")
            except Exception as e:
                st.error(f"❌ Sync error: {e}")
    
    if st.sidebar.button("🗄️ Clear Data Lake"):
        if st.sidebar.checkbox("Confirm cleanup"):
            try:
                conn = sqlite3.connect('sdti_local.db')
                conn.execute("DELETE FROM unified_transactions")
                conn.execute("DELETE FROM unified_customers")
                conn.execute("DELETE FROM unified_products")
                conn.commit()
                conn.close()
                
                st.success("✅ Data Lake cleared successfully!")
                st.cache_data.clear()  # Clear cache
            except Exception as e:
                st.error(f"❌ Error clearing Data Lake: {e}")
    
    # Load status - always use fresh data to avoid cache issues
    connector_status, db_status = load_system_status_fresh()
    orchestrator = get_orchestrator()
    
    # Debug info
    if st.sidebar.checkbox("🔍 Show Debug Info"):
        st.sidebar.write(f"DB Status: {db_status}")
        st.sidebar.write(f"Transaction Count: {db_status.get('transactions', 'N/A')}")
        
        # Direct database check
        try:
            conn = sqlite3.connect('sdti_local.db')
            cursor = conn.execute("SELECT COUNT(*) FROM unified_transactions")
            direct_count = cursor.fetchone()[0]
            conn.close()
            st.sidebar.write(f"Direct DB Count: {direct_count}")
            
            # Check if there's a mismatch
            if direct_count != db_status.get('transactions', 0):
                st.sidebar.warning(f"⚠️ Mismatch: DB has {direct_count}, Status shows {db_status.get('transactions', 0)}")
        except Exception as e:
            st.sidebar.write(f"Direct DB Error: {e}")
    
    # Force refresh button
    if st.sidebar.button("🔄 Force Refresh Data"):
        st.cache_data.clear()
        st.rerun()
    
    # Manual database check button
    if st.sidebar.button("🔍 Check Database Directly"):
        try:
            conn = sqlite3.connect('sdti_local.db')
            cursor = conn.execute("SELECT COUNT(*) FROM unified_transactions")
            direct_count = cursor.fetchone()[0]
            conn.close()
            st.sidebar.success(f"Direct DB Count: {direct_count}")
            
            # If there's a mismatch, force refresh
            if direct_count != db_status.get('transactions', 0):
                st.sidebar.warning("⚠️ Mismatch detected! Forcing refresh...")
                st.cache_data.clear()
                st.rerun()
        except Exception as e:
            st.sidebar.error(f"Direct DB Error: {e}")
    
    # Manual database clear button
    if st.sidebar.button("🗑️ Force Clear Database"):
        try:
            conn = sqlite3.connect('sdti_local.db')
            
            # Get current count
            cursor = conn.execute("SELECT COUNT(*) FROM unified_transactions")
            before_count = cursor.fetchone()[0]
            
            # Force delete with explicit transaction - only delete existing tables
            conn.execute("BEGIN TRANSACTION")
            conn.execute("DELETE FROM unified_transactions")
            
            # Check if other tables exist before trying to delete
            try:
                conn.execute("DELETE FROM unified_customers")
            except sqlite3.OperationalError:
                st.sidebar.info("ℹ️ Table unified_customers doesn't exist, skipping...")
            
            try:
                conn.execute("DELETE FROM unified_products")
            except sqlite3.OperationalError:
                st.sidebar.info("ℹ️ Table unified_products doesn't exist, skipping...")
            
            try:
                conn.execute("DELETE FROM audit_logs")
            except sqlite3.OperationalError:
                st.sidebar.info("ℹ️ Table audit_logs doesn't exist, skipping...")
            
            try:
                conn.execute("DELETE FROM system_events")
            except sqlite3.OperationalError:
                st.sidebar.info("ℹ️ Table system_events doesn't exist, skipping...")
            
            try:
                conn.execute("DELETE FROM system_metrics")
            except sqlite3.OperationalError:
                st.sidebar.info("ℹ️ Table system_metrics doesn't exist, skipping...")
            
            conn.execute("COMMIT")
            
            # Verify
            cursor = conn.execute("SELECT COUNT(*) FROM unified_transactions")
            after_count = cursor.fetchone()[0]
            
            conn.close()
            
            if after_count == 0:
                st.sidebar.success(f"✅ Force clear successful! {before_count} transactions removed.")
                st.cache_data.clear()
                st.rerun()
            else:
                st.sidebar.error(f"❌ Force clear failed! {after_count} transactions still remain.")
                
        except Exception as e:
            st.sidebar.error(f"Force clear error: {e}")
    
    # Tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "🏠 Dashboard", 
        "🔌 Connectors", 
        "🗄️ Data Lake", 
        "📊 UDM"
    ])
    
    with tab1:
        st.header("📊 System Status")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Active Connectors", len([c for c in connector_status.values() if c.get('connected', False)]))
        
        with col2:
            st.metric("Data Lake Status", "✅" if db_status['status'] == 'connected' else "❌")
        
        with col3:
            st.metric("UDM Transactions", db_status['transactions'])
    
    with tab2:
        st.header("🔌 Connector Management")
        
        for name, status in connector_status.items():
            with st.expander(f"{name} - {'✅' if status.get('connected', False) else '❌'}"):
                st.json(status)
                
                if st.button(f"Connect {name}"):
                    st.info("Feature under development")
                
                if st.button(f"Test {name}"):
                    st.info("Feature under development")
    
    with tab3:
        st.header("🗄️ Data Lake Management")
        
        st.subheader("Database Status")
        st.json(db_status)
        
        if db_status['status'] == 'connected':
            st.success(f"✅ Connected to {db_status['type']}")
            st.info(f"📁 File: {db_status['file']}")
            st.metric("Total Transactions", db_status['transactions'])
        else:
            st.error("❌ Database not connected")
    
    with tab4:
        st.header("📊 Unified Data Model")
        
        if db_status['status'] == 'connected':
            # UDM Statistics
            try:
                conn = sqlite3.connect('sdti_local.db')
                
                # Count records in each table
                tables_stats = {}
                tables = ['unified_transactions', 'unified_customers', 'unified_products', 'audit_logs', 'system_events', 'system_metrics']
                
                for table in tables:
                    try:
                        cursor = conn.execute(f"SELECT COUNT(*) FROM {table}")
                        count = cursor.fetchone()[0]
                        tables_stats[table] = count
                    except:
                        tables_stats[table] = 0
                
                # Show statistics
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("UDM Transactions", f"{tables_stats['unified_transactions']:,}")
                    st.metric("UDM Customers", f"{tables_stats['unified_customers']:,}")
                
                with col2:
                    st.metric("UDM Products", f"{tables_stats['unified_products']:,}")
                    st.metric("Audit Logs", f"{tables_stats['audit_logs']:,}")
                
                with col3:
                    st.metric("System Events", f"{tables_stats['system_events']:,}")
                    st.metric("Metrics", f"{tables_stats['system_metrics']:,}")
                
                # Show UDM data
                if tables_stats['unified_transactions'] > 0:
                    st.subheader("Latest UDM Transactions")
                    df = pd.read_sql_query("SELECT * FROM unified_transactions ORDER BY created_at DESC LIMIT 10", conn)
                    st.dataframe(df, use_container_width=True)
                    
                    # Button to view all transactions
                    if st.button("📋 View All Transactions"):
                        df_all = pd.read_sql_query("SELECT * FROM unified_transactions ORDER BY created_at DESC", conn)
                        st.dataframe(df_all, use_container_width=True)
                else:
                    st.info("No UDM transactions found. Use 'Sync Data' to populate UDM.")
                
                conn.close()
                
            except Exception as e:
                st.error(f"Error loading UDM data: {e}")
        else:
            st.warning("Connect to Data Lake first")

if __name__ == "__main__":
    main()
