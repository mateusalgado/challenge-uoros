#!/usr/bin/env python3
"""
SDTI UDM Dashboard - Unified Data Model Analysis
Specialized dashboard for unified data analysis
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

def load_udm_data():
    """Loads data only from UDM."""
    try:
        if not os.path.exists('sdti_local.db'):
            return pd.DataFrame(), {}
        
        conn = sqlite3.connect('sdti_local.db')
        
        # Load transactions from UDM
        df = pd.read_sql_query("SELECT * FROM unified_transactions", conn)
        
        if df.empty:
            conn.close()
            return pd.DataFrame(), {}
        
        # Convert date column if it exists
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
        
        # Calculate metrics
        metrics = {
            'total_transactions': len(df),
            'total_amount': df['amount'].sum() if 'amount' in df.columns else 0,
            'systems': df['source_system'].nunique() if 'source_system' in df.columns else 0,
            'date_range': (df['date'].min(), df['date'].max()) if 'date' in df.columns else (None, None)
        }
        
        conn.close()
        return df, metrics
        
    except Exception as e:
        st.error(f"Error loading UDM data: {e}")
        return pd.DataFrame(), {}

def main():
    """Main UDM Dashboard function."""
    
    # Sidebar with controls
    st.sidebar.title("🎛️ UDM Dashboard Control")
    
    # Button to reload data
    if st.sidebar.button("🔄 Refresh Data", type="primary"):
        st.cache_data.clear()
        st.rerun()
    
    # Button to check database directly
    if st.sidebar.button("🔍 Check Database Directly"):
        try:
            conn = sqlite3.connect('sdti_core.db')
            cursor = conn.execute("SELECT COUNT(*) FROM unified_transactions")
            direct_count = cursor.fetchone()[0]
            conn.close()
            st.sidebar.success(f"Direct DB Count: {direct_count}")
        except Exception as e:
            st.sidebar.error(f"Database Error: {e}")
    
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
        st.metric("Total Amount", f"€{metrics['total_amount']:,.2f}")
    
    with col3:
        st.metric("Sistemas", metrics['systems'])
    
    with col4:
        st.metric("Period", f"{metrics['date_range'][0].strftime('%d/%m/%Y')} - {metrics['date_range'][1].strftime('%d/%m/%Y')}")
    
    # Analyses
    tab1, tab2, tab3 = st.tabs(["📈 Trends", "🔍 Analysis", "📋 Data"])
    
    with tab1:
        st.header("Transaction Trends")
        
        # Trend chart
        daily_data = data.groupby(data['date'].dt.date).agg({
            'amount': ['sum', 'count']
        }).reset_index()
        
        daily_data.columns = ['date', 'total_amount', 'count']
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=daily_data['date'],
            y=daily_data['total_amount'],
            mode='lines+markers',
            name='Total Amount',
            line=dict(color='#1f77b4', width=3)
        ))
        
        fig.update_layout(
            title="Total Amount Evolution",
            xaxis_title="Data",
            yaxis_title="Amount (€)",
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
                    title="Amount by Transaction Type"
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
