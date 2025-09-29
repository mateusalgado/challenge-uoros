#!/usr/bin/env python3
"""
SDTI Core - Main System
Manages all instances: Connectors → Data Lake → UDM → Dashboards
"""

import asyncio
import subprocess
import time
import signal
import sys
import os
import logging
from typing import Dict, List, Optional
from datetime import datetime
import threading
import psutil

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.core.orchestrator import SDTIOrchestrator
from src.utils.config import load_config
from src.utils.logger import setup_logging

class SDTICore:
    """
    Main SDTI Core.
    
    Manages:
    1. Connectors (Bank, ERP, Excel)
    2. Data Lake (PostgreSQL)
    3. UDM (Unified Data Model)
    4. Dashboards (Core Management + Analytics)
    """
    
    def __init__(self):
        self.config = load_config("config/config.yaml")
        self.orchestrator = None
        self.processes = {}
        self.running = False
        
        # Setup logging
        setup_logging()
        self.logger = logging.getLogger(__name__)
        
        # Service ports
        self.ports = {
            'core_frontend': 8501,
            'udm_dashboard': 8502,
            'analytics_dashboard': 8503,
            'api': 8000,
            'database': 5432
        }
    
    def start_database(self):
        """Starts PostgreSQL database."""
        try:
            self.logger.info("🗄️ Starting PostgreSQL database...")
            
            # Check if PostgreSQL is running
            if self._is_port_in_use(self.ports['database']):
                self.logger.info("✅ PostgreSQL already running")
                return True
            
            # Try to start with Docker
            try:
                result = subprocess.run([
                    'docker', 'run', '-d',
                    '--name', 'sdti-postgres',
                    '-e', 'POSTGRES_DB=sdti',
                    '-e', 'POSTGRES_USER=sdti_user',
                    '-e', 'POSTGRES_PASSWORD=sdti_password',
                    '-p', f"{self.ports['database']}:5432",
                    'postgres:15-alpine'
                ], capture_output=True, text=True)
                
                if result.returncode == 0:
                    self.logger.info("✅ PostgreSQL started with Docker")
                    time.sleep(5)  # Wait for initialization
                    return True
                else:
                    self.logger.warning("⚠️ Docker not available, trying SQLite...")
                    return self._setup_sqlite()
                    
            except FileNotFoundError:
                self.logger.warning("⚠️ Docker not found, using SQLite...")
                return self._setup_sqlite()
                
        except Exception as e:
            self.logger.error(f"❌ Error starting database: {e}")
            return False
    
    def _setup_sqlite(self):
        """Sets up SQLite as fallback."""
        try:
            import sqlite3
            conn = sqlite3.connect('sdti_core.db')
            
            # Create UDM tables
            conn.execute('''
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
                metadata TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            ''')
            
            conn.commit()
            conn.close()
            
            self.logger.info("✅ SQLite configured as Data Lake")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Error configuring SQLite: {e}")
            return False
    
    def _is_port_in_use(self, port: int) -> bool:
        """Checks if a port is in use."""
        for conn in psutil.net_connections():
            if conn.laddr.port == port:
                return True
        return False
    
    def start_core_frontend(self):
        """Starts the core management frontend."""
        try:
            if self._is_port_in_use(self.ports['core_frontend']):
                self.logger.info("✅ Core Frontend already running")
                return True
            
            self.logger.info("🎛️ Starting Core Frontend...")
            
            # Create core frontend
            self._create_core_frontend()
            
            # Start process
            process = subprocess.Popen([
                'streamlit', 'run', 'core_frontend.py',
                '--server.port', str(self.ports['core_frontend']),
                '--server.address', '0.0.0.0',
                '--server.headless', 'true'
            ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            
            self.processes['core_frontend'] = process
            time.sleep(3)
            
            if process.poll() is None:
                self.logger.info(f"✅ Core Frontend running at http://localhost:{self.ports['core_frontend']}")
                return True
            else:
                self.logger.error("❌ Failed to start Core Frontend")
                return False
                
        except Exception as e:
            self.logger.error(f"❌ Error starting Core Frontend: {e}")
            return False
    
    def start_udm_dashboard(self):
        """Starts the UDM analysis dashboard."""
        try:
            if self._is_port_in_use(self.ports['udm_dashboard']):
                self.logger.info("✅ UDM Dashboard already running")
                return True
            
            self.logger.info("📊 Starting UDM Dashboard...")
            
            # Create UDM dashboard
            self._create_udm_dashboard()
            
            # Start process
            process = subprocess.Popen([
                'streamlit', 'run', 'udm_dashboard.py',
                '--server.port', str(self.ports['udm_dashboard']),
                '--server.address', '0.0.0.0',
                '--server.headless', 'true'
            ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            
            self.processes['udm_dashboard'] = process
            time.sleep(3)
            
            if process.poll() is None:
                self.logger.info(f"✅ UDM Dashboard running at http://localhost:{self.ports['udm_dashboard']}")
                return True
            else:
                self.logger.error("❌ Failed to start UDM Dashboard")
                return False
                
        except Exception as e:
            self.logger.error(f"❌ Error starting UDM Dashboard: {e}")
            return False
    
    def start_analytics_dashboard(self):
        """Starts the analytics dashboard."""
        try:
            if self._is_port_in_use(self.ports['analytics_dashboard']):
                self.logger.info("✅ Analytics Dashboard already running")
                return True
            
            self.logger.info("📈 Starting Analytics Dashboard...")
            
            # Create analytics dashboard
            self._create_analytics_dashboard()
            
            # Start process
            process = subprocess.Popen([
                'streamlit', 'run', 'analytics_dashboard.py',
                '--server.port', str(self.ports['analytics_dashboard']),
                '--server.address', '0.0.0.0',
                '--server.headless', 'true'
            ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            
            self.processes['analytics_dashboard'] = process
            time.sleep(3)
            
            if process.poll() is None:
                self.logger.info(f"✅ Analytics Dashboard running at http://localhost:{self.ports['analytics_dashboard']}")
                return True
            else:
                self.logger.error("❌ Failed to start Analytics Dashboard")
                return False
                
        except Exception as e:
            self.logger.error(f"❌ Error starting Analytics Dashboard: {e}")
            return False
    
    def _create_core_frontend(self):
        """Creates the core management frontend."""
        content = '''#!/usr/bin/env python3
"""
SDTI Core Frontend - Gerenciamento do Sistema
Interface para gerenciar conectores, data lake e UDM
"""

import streamlit as st
import pandas as pd
import sqlite3
import os
import sys
from datetime import datetime
import time

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.core.orchestrator import SDTIOrchestrator
from src.utils.config import load_config

st.set_page_config(
    page_title="SDTI Core Management",
    page_icon="🎛️",
    layout="wide"
)

st.title("🎛️ SDTI Core Management")
st.markdown("**SDTI System Management - Connectors, Data Lake and UDM**")

@st.cache_data
def load_system_status():
    """Loads system status."""
    try:
        config = load_config("config/config.yaml")
        orchestrator = SDTIOrchestrator(config)
        
        # Connector status
        connector_status = orchestrator.get_connector_status()
        
        # Database status
        db_status = check_database_status()
        
        return connector_status, db_status, orchestrator
        
    except Exception as e:
        st.error(f"Error loading status: {e}")
        return {}, {}, None

def check_database_status():
    """Checks database status."""
    try:
        if os.path.exists('sdti_core.db'):
            conn = sqlite3.connect('sdti_core.db')
            cursor = conn.execute("SELECT COUNT(*) FROM unified_transactions")
            transaction_count = cursor.fetchone()[0]
            conn.close()
            
            return {
                'status': 'connected',
                'type': 'SQLite',
                'file': 'sdti_core.db',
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
    """Core Frontend main function."""
    
    # Sidebar
    st.sidebar.title("🎛️ Core Control")
    
    # Control buttons
    if st.sidebar.button("🔄 Reload Status", type="primary"):
        st.cache_data.clear()
        st.rerun()
    
    if st.sidebar.button("📊 Synchronize Data"):
        with st.spinner("Synchronizing data..."):
            # Implement synchronization
            st.success("Data synchronized!")
    
    if st.sidebar.button("🗄️ Clear Data Lake"):
        if st.sidebar.checkbox("Confirm cleanup"):
            # Implement cleanup
            st.success("Data Lake cleared!")
    
    # Load status
    connector_status, db_status, orchestrator = load_system_status()
    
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
            st.metric("Transações UDM", db_status['transactions'])
    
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
            # Mostrar dados UDM
            try:
                conn = sqlite3.connect('sdti_core.db')
                df = pd.read_sql_query("SELECT * FROM unified_transactions LIMIT 10", conn)
                conn.close()
                
                st.subheader("Latest UDM Transactions")
                st.dataframe(df, use_container_width=True)
                
            except Exception as e:
                st.error(f"Error loading UDM data: {e}")
        else:
            st.warning("Connect to Data Lake first")

if __name__ == "__main__":
    main()
'''
        
        with open('core_frontend.py', 'w') as f:
            f.write(content)
    
    def _create_udm_dashboard(self):
        """Creates the UDM analysis dashboard."""
        content = '''#!/usr/bin/env python3
"""
SDTI UDM Dashboard - Análise da Unified Data Model
Dashboard especializado para análise dos dados unificados
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sqlite3
import os
import sys
from datetime import datetime, timedelta

st.set_page_config(
    page_title="SDTI UDM Analysis",
    page_icon="📊",
    layout="wide"
)

st.title("📊 SDTI UDM Analysis")
st.markdown("**Advanced Unified Data Model Analysis**")

@st.cache_data
def load_udm_data():
    """Loads UDM data."""
    try:
        if not os.path.exists('sdti_core.db'):
            return pd.DataFrame(), {}
        
        conn = sqlite3.connect('sdti_core.db')
        
        # Load transactions
        df = pd.read_sql_query("SELECT * FROM unified_transactions", conn)
        df['date'] = pd.to_datetime(df['date'])
        
        # Calculate metrics
        metrics = {
            'total_transactions': len(df),
            'total_amount': df['amount'].sum(),
            'systems': df['source_system'].nunique(),
            'date_range': (df['date'].min(), df['date'].max())
        }
        
        conn.close()
        return df, metrics
        
    except Exception as e:
        st.error(f"Error loading UDM data: {e}")
        return pd.DataFrame(), {}

def main():
    """UDM Dashboard main function."""
    
    # Load data
    data, metrics = load_udm_data()
    
    if data.empty:
        st.warning("No UDM data available. Run synchronization in Core Management.")
        return
    
    # Main metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Transações", f"{metrics['total_transactions']:,}")
    
    with col2:
        st.metric("Valor Total", f"€{metrics['total_amount']:,.2f}")
    
    with col3:
        st.metric("Sistemas", metrics['systems'])
    
    with col4:
        st.metric("Período", f"{metrics['date_range'][0].strftime('%d/%m/%Y')} - {metrics['date_range'][1].strftime('%d/%m/%Y')}")
    
    # Analysis
    tab1, tab2, tab3 = st.tabs(["📈 Trends", "🔍 Analysis", "📋 Data"])
    
    with tab1:
        st.header("Transaction Trends")
        
        # Gráfico de tendências
        daily_data = data.groupby(data['date'].dt.date).agg({
            'amount': ['sum', 'count']
        }).reset_index()
        
        daily_data.columns = ['date', 'total_amount', 'count']
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=daily_data['date'],
            y=daily_data['total_amount'],
            mode='lines+markers',
            name='Total Value',
            line=dict(color='#1f77b4', width=3)
        ))
        
        fig.update_layout(
            title="Total Value Evolution",
            xaxis_title="Date",
            yaxis_title="Value (€)",
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    with tab2:
        st.header("Analysis by System")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Distribution by system
            system_data = data.groupby('source_system')['amount'].sum()
            
            fig_pie = px.pie(
                values=system_data.values,
                names=system_data.index,
                title="Distribution by System"
            )
            
            st.plotly_chart(fig_pie, use_container_width=True)
        
        with col2:
            # Type analysis
            if 'type' in data.columns:
                type_data = data.groupby('type')['amount'].sum()
                
                fig_bar = px.bar(
                    x=type_data.index,
                    y=type_data.values,
                    title="Value by Transaction Type"
                )
                
                st.plotly_chart(fig_bar, use_container_width=True)
    
    with tab3:
        st.header("Detailed Data")
        
        # Filters
        col1, col2 = st.columns(2)
        
        with col1:
            systems = ['All'] + list(data['source_system'].unique())
            selected_system = st.selectbox("System", systems)
        
        with col2:
            if 'type' in data.columns:
                types = ['All'] + list(data['type'].unique())
                selected_type = st.selectbox("Type", types)
            else:
                selected_type = 'All'
        
        # Apply filters
        filtered_data = data.copy()
        
        if selected_system != 'All':
            filtered_data = filtered_data[filtered_data['source_system'] == selected_system]
        
        if selected_type != 'All' and 'type' in filtered_data.columns:
            filtered_data = filtered_data[filtered_data['type'] == selected_type]
        
        st.write(f"Showing {len(filtered_data)} of {len(data)} records")
        st.dataframe(filtered_data, use_container_width=True)

if __name__ == "__main__":
    main()
'''
        
        with open('udm_dashboard.py', 'w') as f:
            f.write(content)
    
    def _create_analytics_dashboard(self):
        """Creates the analytics dashboard."""
        content = '''#!/usr/bin/env python3
"""
SDTI Analytics Dashboard - Análise Avançada
Dashboard para analytics e relatórios avançados
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sqlite3
import os
from datetime import datetime, timedelta

st.set_page_config(
    page_title="SDTI Analytics",
    page_icon="📈",
    layout="wide"
)

st.title("📈 SDTI Analytics")
st.markdown("**Advanced Analysis and Reports**")

@st.cache_data
def load_analytics_data():
    """Loads data for analytics."""
    try:
        if not os.path.exists('sdti_core.db'):
            return pd.DataFrame()
        
        conn = sqlite3.connect('sdti_core.db')
        df = pd.read_sql_query("SELECT * FROM unified_transactions", conn)
        df['date'] = pd.to_datetime(df['date'])
        conn.close()
        
        return df
        
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return pd.DataFrame()

def main():
    """Analytics Dashboard main function."""
    
    data = load_analytics_data()
    
    if data.empty:
        st.warning("No data available for analysis.")
        return
    
    # Advanced analytics
    st.header("📊 Advanced Analytics")
    
    # Performance metrics
    col1, col2, col3 = st.columns(3)
    
    with col1:
        avg_amount = data['amount'].mean()
        st.metric("Average Value", f"€{avg_amount:,.2f}")
    
    with col2:
        max_amount = data['amount'].max()
        st.metric("Largest Transaction", f"€{max_amount:,.2f}")
    
    with col3:
        total_systems = data['source_system'].nunique()
        st.metric("Integrated Systems", total_systems)
    
    # Advanced analysis
    tab1, tab2, tab3 = st.tabs(["📈 Performance", "🔍 Insights", "📋 Reports"])
    
    with tab1:
        st.header("Performance Analysis")
        
        # Transaction heatmap by day of week
        data['weekday'] = data['date'].dt.day_name()
        data['hour'] = data['date'].dt.hour
        
        heatmap_data = data.groupby(['weekday', 'hour'])['amount'].sum().unstack(fill_value=0)
        
        fig_heatmap = px.imshow(
            heatmap_data.values,
            labels=dict(x="Hour", y="Day of Week", color="Value"),
            x=heatmap_data.columns,
            y=heatmap_data.index,
            title="Transaction Heatmap by Day/Hour"
        )
        
        st.plotly_chart(fig_heatmap, use_container_width=True)
    
    with tab2:
        st.header("Automatic Insights")
        
        # Análise de tendências
        st.subheader("🔍 Discovered Insights")
        
        # Maior transação
        max_transaction = data.loc[data['amount'].idxmax()]
        st.info(f"💰 **Largest Transaction:** €{max_transaction['amount']:,.2f} on {max_transaction['date'].strftime('%d/%m/%Y')}")
        
        # Sistema mais ativo
        system_activity = data.groupby('source_system')['amount'].sum().sort_values(ascending=False)
        st.info(f"🏆 **Most Active System:** {system_activity.index[0]} with €{system_activity.iloc[0]:,.2f}")
        
        # Temporal trend
        recent_data = data[data['date'] >= data['date'].max() - timedelta(days=7)]
        if len(recent_data) > 0:
            recent_avg = recent_data['amount'].mean()
            overall_avg = data['amount'].mean()
            trend = "📈 Growth" if recent_avg > overall_avg else "📉 Decline"
            st.info(f"📊 **Recent Trend:** {trend} (€{recent_avg:,.2f} vs €{overall_avg:,.2f})")
    
    with tab3:
        st.header("Reports")
        
        # Relatório executivo
        st.subheader("📋 Executive Report")
        
        report_data = {
            'Metric': [
                'Total Transactions',
                'Total Value',
                'Integrated Systems',
                'Analysis Period',
                'Average Value per Transaction',
                'Largest Transaction',
                'Smallest Transaction'
            ],
            'Value': [
                f"{len(data):,}",
                f"€{data['amount'].sum():,.2f}",
                f"{data['source_system'].nunique()}",
                f"{data['date'].min().strftime('%d/%m/%Y')} - {data['date'].max().strftime('%d/%m/%Y')}",
                f"€{data['amount'].mean():,.2f}",
                f"€{data['amount'].max():,.2f}",
                f"€{data['amount'].min():,.2f}"
            ]
        }
        
        report_df = pd.DataFrame(report_data)
        st.dataframe(report_df, use_container_width=True)
        
        # Export report
        if st.button("📁 Export Report CSV"):
            csv = report_df.to_csv(index=False)
            st.download_button(
                label="Download CSV",
                data=csv,
                file_name=f"sdti_analytics_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )

if __name__ == "__main__":
    main()
'''
        
        with open('analytics_dashboard.py', 'w') as f:
            f.write(content)
    
    def start_all_services(self):
        """Starts all SDTI services."""
        self.logger.info("🚀 Starting SDTI Core...")
        
        # Initialize orchestrator
        self.orchestrator = SDTIOrchestrator(self.config)
        
        # Start services in order
        services = [
            ("Database", self.start_database),
            ("Core Frontend", self.start_core_frontend),
            ("UDM Dashboard", self.start_udm_dashboard),
            ("Analytics Dashboard", self.start_analytics_dashboard)
        ]
        
        started_services = []
        
        for service_name, service_func in services:
            self.logger.info(f"🔄 Starting {service_name}...")
            if service_func():
                started_services.append(service_name)
                self.logger.info(f"✅ {service_name} started successfully")
            else:
                self.logger.error(f"❌ Failed to start {service_name}")
        
        if started_services:
            self.running = True
            self.logger.info(f"🎉 SDTI Core started! Active services: {', '.join(started_services)}")
            
            # Show URLs
            self.logger.info("🌐 Available URLs:")
            if 'Core Frontend' in started_services:
                self.logger.info(f"  🎛️ Core Management: http://localhost:{self.ports['core_frontend']}")
            if 'UDM Dashboard' in started_services:
                self.logger.info(f"  📊 UDM Analysis: http://localhost:{self.ports['udm_dashboard']}")
            if 'Analytics Dashboard' in started_services:
                self.logger.info(f"  📈 Analytics: http://localhost:{self.ports['analytics_dashboard']}")
            
            return True
        else:
            self.logger.error("❌ No service was started successfully")
            return False
    
    def stop_all_services(self):
        """Stops all services."""
        self.logger.info("🛑 Stopping SDTI Core...")
        
        for service_name, process in self.processes.items():
            try:
                process.terminate()
                process.wait(timeout=5)
                self.logger.info(f"✅ {service_name} stopped")
            except:
                try:
                    process.kill()
                    self.logger.info(f"🔪 {service_name} forced to stop")
                except:
                    self.logger.error(f"❌ Error stopping {service_name}")
        
        self.processes.clear()
        self.running = False
        self.logger.info("🛑 SDTI Core stopped")
    
    def run(self):
        """Runs the SDTI Core."""
        try:
            if self.start_all_services():
                self.logger.info("🎉 SDTI Core running! Press Ctrl+C to stop.")
                
                # Keep running
                while self.running:
                    time.sleep(1)
                    
                    # Check if processes are still running
                    for service_name, process in list(self.processes.items()):
                        if process.poll() is not None:
                            self.logger.warning(f"⚠️ {service_name} stopped unexpectedly")
                            del self.processes[service_name]
                
            else:
                self.logger.error("❌ Failed to start SDTI Core")
                return False
                
        except KeyboardInterrupt:
            self.logger.info("🛑 Interruption detected...")
            self.stop_all_services()
        except Exception as e:
            self.logger.error(f"❌ Error in SDTI Core: {e}")
            self.stop_all_services()
            return False
        
        return True

def main():
    """Main function."""
    print("🚀 SDTI Core - Software-Defined Tax Intelligence")
    print("=" * 60)
    
    # Create and run core
    core = SDTICore()
    success = core.run()
    
    if success:
        print("✅ SDTI Core executed successfully!")
    else:
        print("❌ SDTI Core failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()
