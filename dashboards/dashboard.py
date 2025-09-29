#!/usr/bin/env python3
"""
SDTI Dashboard - Frontend for SDTI data visualization
Interactive dashboard using Streamlit
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
from datetime import datetime, timedelta
import sys
import os

# Add src to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from src.core.orchestrator import SDTIOrchestrator
from src.utils.config import load_config
from src.utils.logger import setup_logging

# Configure page
st.set_page_config(
    page_title="SDTI Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS personalizado
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 5px solid #1f77b4;
    }
    .alert-high {
        background-color: #ffebee;
        border-left: 5px solid #f44336;
    }
    .alert-normal {
        background-color: #e8f5e8;
        border-left: 5px solid #4caf50;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_sdti_data():
    """Loads SDTI data."""
    try:
        config = load_config("config/config.yaml")
        orchestrator = SDTIOrchestrator(config)
        
        # Connect systems
        connection_results = orchestrator.connect_all()
        connected_count = sum(1 for success in connection_results.values() if success)
        
        if connected_count == 0:
            st.error("No systems connected. Check configurations.")
            return None, None, None, None
        
        # Sync data from last 30 days
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        
        query_params = {
            "start_date": start_date,
            "end_date": end_date
        }
        
        # Load data only from UDM
        import sqlite3
        conn = sqlite3.connect('sdti_local.db')
        
        # Load transactions from UDM
        df = pd.read_sql_query("SELECT * FROM unified_transactions", conn)
        conn.close()
        
        if not df.empty and 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
        
        unified_data = df
        
        # Calculate TRR
        trr = orchestrator.calculate_tax_risk_ratio(start_date, end_date)
        alert = orchestrator.check_tax_risk_alert(start_date, end_date)
        
        # Get connector status
        connector_status = orchestrator.get_connector_status()
        
        return unified_data, trr, alert, connector_status
        
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return None, None, None, None

@st.cache_resource
def get_orchestrator():
    """Gets orchestrator (cache_resource for non-serializable objects)."""
    try:
        config = load_config("config/config.yaml")
        return SDTIOrchestrator(config)
    except Exception as e:
        st.error(f"Error creating orchestrator: {e}")
        return None

def create_overview_metrics(data, trr, alert):
    """Creates overview metrics."""
    if data is None or data.empty:
        return
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        total_transactions = len(data)
        st.metric(
            label="Total Transactions",
            value=f"{total_transactions:,}",
            delta=None
        )
    
    with col2:
        total_amount = data['amount'].sum()
        st.metric(
            label="Total Amount",
            value=f"€{total_amount:,.2f}",
            delta=None
        )
    
    with col3:
        avg_amount = data['amount'].mean()
        st.metric(
            label="Average Amount",
            value=f"€{avg_amount:,.2f}",
            delta=None
        )
    
    with col4:
        alert_class = "alert-high" if alert['is_alert'] else "alert-normal"
        st.markdown(f"""
        <div class="metric-card {alert_class}">
            <h4>Tax Risk Ratio</h4>
            <h2>{trr:.4f}</h2>
            <p>{alert['message']}</p>
        </div>
        """, unsafe_allow_html=True)

def create_transaction_trends(data):
    """Creates transaction trend charts."""
    if data is None or data.empty:
        st.warning("No data available for visualization.")
        return
    
    # Convert date to datetime if necessary
    if 'date' in data.columns:
        data['date'] = pd.to_datetime(data['date'])
        
        # Group by day
        daily_data = data.groupby(data['date'].dt.date).agg({
            'amount': ['sum', 'count'],
            'id': 'count'
        }).reset_index()
        
        daily_data.columns = ['date', 'total_amount', 'transaction_count', 'id_count']
        
        # Trend chart
        fig = make_subplots(
            rows=2, cols=1,
            subplot_titles=('Total Amount per Day', 'Number of Transactions per Day'),
            vertical_spacing=0.1
        )
        
        # Total amount
        fig.add_trace(
            go.Scatter(
                x=daily_data['date'],
                y=daily_data['total_amount'],
                mode='lines+markers',
                name='Total Amount',
                line=dict(color='#1f77b4', width=3)
            ),
            row=1, col=1
        )
        
        # Number of transactions
        fig.add_trace(
            go.Scatter(
                x=daily_data['date'],
                y=daily_data['transaction_count'],
                mode='lines+markers',
                name='Number of Transactions',
                line=dict(color='#ff7f0e', width=3)
            ),
            row=2, col=1
        )
        
        fig.update_layout(
            height=600,
            showlegend=True,
            title_text="Transaction Trends"
        )
        
        st.plotly_chart(fig, use_container_width=True)

def create_system_breakdown(data):
    """Creates breakdown by system."""
    if data is None or data.empty:
        return
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Pie chart by system
        system_counts = data['source_system'].value_counts()
        
        fig_pie = px.pie(
            values=system_counts.values,
            names=system_counts.index,
            title="Distribution by System",
            color_discrete_sequence=px.colors.qualitative.Set3
        )
        
        st.plotly_chart(fig_pie, use_container_width=True)
    
    with col2:
        # Bar chart by system
        system_amounts = data.groupby('source_system')['amount'].sum().sort_values(ascending=True)
        
        fig_bar = px.bar(
            x=system_amounts.values,
            y=system_amounts.index,
            orientation='h',
            title="Total Amount by System",
            color=system_amounts.values,
            color_continuous_scale='Blues'
        )
        
        fig_bar.update_layout(
            xaxis_title="Total Amount (€)",
            yaxis_title="Sistema"
        )
        
        st.plotly_chart(fig_bar, use_container_width=True)

def create_type_analysis(data):
    """Creates analysis by transaction type."""
    if data is None or data.empty:
        return
    
    if 'type' in data.columns:
        col1, col2 = st.columns(2)
        
        with col1:
            # Analysis by type
            type_analysis = data.groupby('type').agg({
                'amount': ['sum', 'count', 'mean'],
                'id': 'count'
            }).round(2)
            
            type_analysis.columns = ['Total (€)', 'Quantity', 'Average (€)', 'ID Count']
            type_analysis = type_analysis.sort_values('Total (€)', ascending=False)
            
            st.subheader("Analysis by Transaction Type")
            st.dataframe(type_analysis, use_container_width=True)
        
        with col2:
            # Bar chart by type
            type_amounts = data.groupby('type')['amount'].sum().sort_values(ascending=True)
            
            fig = px.bar(
                x=type_amounts.values,
                y=type_amounts.index,
                orientation='h',
                title="Total Amount by Type",
                color=type_amounts.values,
                color_continuous_scale='Viridis'
            )
            
            fig.update_layout(
                xaxis_title="Total Amount (€)",
                yaxis_title="Transaction Type"
            )
            
            st.plotly_chart(fig, use_container_width=True)

def create_connector_status(connector_status):
    """Creates connector status visualization."""
    if connector_status is None:
        return
    
    st.subheader("Connector Status")
    
    # Create status DataFrame
    status_data = []
    for name, info in connector_status.items():
        status_data.append({
            'Conector': name,
            'Type': info['info'].get('type', 'unknown'),
            'Connected': '✅' if info['connected'] else '❌',
            'Last Sync': info['last_sync'] or 'Never',
            'Status': 'Active' if info['connected'] else 'Inactive'
        })
    
    status_df = pd.DataFrame(status_data)
    
    # Show table
    st.dataframe(status_df, use_container_width=True)
    
    # Status chart
    status_counts = status_df['Status'].value_counts()
    
    fig = px.pie(
        values=status_counts.values,
        names=status_counts.index,
        title="Connector Status",
        color_discrete_map={'Active': '#4caf50', 'Inactive': '#f44336'}
    )
    
    st.plotly_chart(fig, use_container_width=True)

def create_data_table(data):
    """Creates data table."""
    if data is None or data.empty:
        return
    
    st.subheader("Detailed Data")
    
    # Filters
    col1, col2, col3 = st.columns(3)
    
    with col1:
        systems = ['All'] + list(data['source_system'].unique())
        selected_system = st.selectbox("Filter by System", systems)
    
    with col2:
        if 'type' in data.columns:
            types = ['All'] + list(data['type'].unique())
            selected_type = st.selectbox("Filter by Type", types)
        else:
            selected_type = 'All'
    
    with col3:
        min_amount = st.number_input("Minimum Amount (€)", min_value=0.0, value=0.0)
    
    # Apply filters
    filtered_data = data.copy()
    
    if selected_system != 'All':
        filtered_data = filtered_data[filtered_data['source_system'] == selected_system]
    
    if selected_type != 'All' and 'type' in filtered_data.columns:
        filtered_data = filtered_data[filtered_data['type'] == selected_type]
    
    if min_amount > 0:
        filtered_data = filtered_data[filtered_data['amount'] >= min_amount]
    
    # Show data
    st.write(f"Showing {len(filtered_data)} of {len(data)} records")
    st.dataframe(filtered_data, use_container_width=True)

def main():
    """Main dashboard function."""
    
    # Header
    st.markdown('<h1 class="main-header">📊 SDTI Dashboard</h1>', unsafe_allow_html=True)
    st.markdown("**Software-Defined Tax Intelligence - Control Panel**")
    
    # Sidebar
    st.sidebar.title("Settings")
    
    # Button to reload data
    if st.sidebar.button("🔄 Reload Data", type="primary"):
        st.cache_data.clear()
        st.rerun()
    
    # Load data
    with st.spinner("Loading SDTI data..."):
        data, trr, alert, connector_status = load_sdti_data()
        orchestrator = get_orchestrator()
    
    if data is None:
        st.error("Could not load data. Check logs for more details.")
        return
    
    # Tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 Overview", 
        "📈 Trends", 
        "🔌 Systems", 
        "📋 Data", 
        "⚙️ Status"
    ])
    
    with tab1:
        st.header("Main Metrics")
        create_overview_metrics(data, trr, alert)
        
        st.header("Data Summary")
        if not data.empty:
            st.write(f"**Period:** {data['date'].min()} to {data['date'].max()}")
            st.write(f"**Systems:** {', '.join(data['source_system'].unique())}")
            st.write(f"**Total Records:** {len(data):,}")
    
    with tab2:
        st.header("Transaction Trends")
        create_transaction_trends(data)
        
        st.header("Analysis by Type")
        create_type_analysis(data)
    
    with tab3:
        st.header("Breakdown by System")
        create_system_breakdown(data)
    
    with tab4:
        st.header("Detailed Data")
        create_data_table(data)
    
    with tab5:
        st.header("Connector Status")
        create_connector_status(connector_status)
        
        # Action buttons
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("🔄 Sync Data"):
                with st.spinner("Syncing..."):
                    if orchestrator:
                        end_date = datetime.now()
                        start_date = end_date - timedelta(days=30)
                        results = orchestrator.sync_all_systems({
                            "start_date": start_date,
                            "end_date": end_date
                        })
                        st.success("Sync completed!")
                        st.rerun()
        
        with col2:
            if st.button("📊 Calculate TRR"):
                with st.spinner("Calculating TRR..."):
                    if orchestrator:
                        end_date = datetime.now()
                        start_date = end_date - timedelta(days=30)
                        trr = orchestrator.calculate_tax_risk_ratio(start_date, end_date)
                        alert = orchestrator.check_tax_risk_alert(start_date, end_date)
                        st.success(f"TRR: {trr:.4f} - {alert['message']}")
        
        with col3:
            if st.button("📁 Export Data"):
                if not data.empty:
                    csv = data.to_csv(index=False)
                    st.download_button(
                        label="Download CSV",
                        data=csv,
                        file_name=f"sdti_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        mime="text/csv"
                    )
    
    # Footer
    st.markdown("---")
    st.markdown("**SDTI Dashboard** - Developed with ❤️ using Streamlit")

if __name__ == "__main__":
    main()
