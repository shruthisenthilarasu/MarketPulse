"""Streamlit dashboard for MarketPulse analytics."""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from warehouse import create_warehouse, query_warehouse

# Page configuration
st.set_page_config(
    page_title="MarketPulse Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    </style>
""", unsafe_allow_html=True)


@st.cache_data
def load_data_from_warehouse(db_path: str = 'marketpulse.duckdb'):
    """Load data from DuckDB warehouse."""
    try:
        warehouse = create_warehouse(db_path)
        
        # Load metrics
        metrics_query = "SELECT * FROM metrics ORDER BY date"
        metrics_df = query_warehouse(warehouse, metrics_query)
        
        # Load anomalies
        anomalies_query = "SELECT * FROM anomalies ORDER BY date"
        anomalies_df = query_warehouse(warehouse, anomalies_query)
        
        # Load stock data
        stock_query = "SELECT * FROM stock_data ORDER BY date"
        stock_df = query_warehouse(warehouse, stock_query)
        
        warehouse.close()
        
        return metrics_df, anomalies_df, stock_df
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return None, None, None


def main():
    """Main dashboard application."""
    st.markdown('<div class="main-header">📊 MarketPulse Analytics Dashboard</div>', unsafe_allow_html=True)
    st.markdown("Equity analytics and risk monitoring pipeline")
    
    # Sidebar
    st.sidebar.title("Configuration")
    db_path = st.sidebar.text_input("Database Path", value="marketpulse.duckdb")
    load_button = st.sidebar.button("Load Data")
    
    if load_button or 'data_loaded' not in st.session_state:
        with st.spinner("Loading data from warehouse..."):
            metrics_df, anomalies_df, stock_df = load_data_from_warehouse(db_path)
            if metrics_df is not None:
                st.session_state.metrics_df = metrics_df
                st.session_state.anomalies_df = anomalies_df
                st.session_state.stock_df = stock_df
                st.session_state.data_loaded = True
                st.sidebar.success("Data loaded successfully!")
            else:
                st.session_state.data_loaded = False
    
    if not st.session_state.get('data_loaded', False):
        st.warning("Please load data from the sidebar to view analytics.")
        return
    
    metrics_df = st.session_state.metrics_df
    anomalies_df = st.session_state.anomalies_df
    stock_df = st.session_state.stock_df
    
    # Convert date columns
    if 'date' in metrics_df.columns:
        metrics_df['date'] = pd.to_datetime(metrics_df['date'])
    if 'date' in stock_df.columns:
        stock_df['date'] = pd.to_datetime(stock_df['date'])
    
    # Main tabs
    tab1, tab2, tab3, tab4 = st.tabs(["📈 Overview", "📊 Metrics", "⚠️ Anomalies", "🔍 Analysis"])
    
    with tab1:
        st.header("Key Performance Indicators")
        
        # KPI metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            if 'cumulative_return' in metrics_df.columns:
                latest_return = metrics_df['cumulative_return'].iloc[-1] * 100
                st.metric("Total Return", f"{latest_return:.2f}%")
        
        with col2:
            if 'drawdown' in metrics_df.columns:
                max_dd = metrics_df['drawdown'].min() * 100
                st.metric("Max Drawdown", f"{max_dd:.2f}%")
        
        with col3:
            if 'volatility_30d' in metrics_df.columns:
                latest_vol = metrics_df['volatility_30d'].iloc[-1] * 100
                st.metric("30d Volatility", f"{latest_vol:.2f}%")
        
        with col4:
            if not anomalies_df.empty:
                n_anomalies = len(anomalies_df)
                st.metric("Anomalies Detected", n_anomalies)
        
        # Price chart
        st.subheader("Price History")
        if 'close' in stock_df.columns and 'date' in stock_df.columns:
            fig = px.line(
                stock_df,
                x='date',
                y='close',
                title='Closing Price Over Time',
                labels={'close': 'Price ($)', 'date': 'Date'}
            )
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
        
        # Returns distribution
        st.subheader("Daily Returns Distribution")
        if 'daily_return' in metrics_df.columns:
            fig = px.histogram(
                metrics_df,
                x='daily_return',
                nbins=50,
                title='Distribution of Daily Returns',
                labels={'daily_return': 'Daily Return', 'count': 'Frequency'}
            )
            fig.update_layout(height=300)
            st.plotly_chart(fig, use_container_width=True)
    
    with tab2:
        st.header("Financial Metrics")
        
        # Volatility metrics
        st.subheader("Rolling Volatility")
        vol_cols = [col for col in metrics_df.columns if col.startswith('volatility_')]
        if vol_cols:
            fig = go.Figure()
            for col in vol_cols:
                fig.add_trace(go.Scatter(
                    x=metrics_df['date'],
                    y=metrics_df[col] * 100,
                    mode='lines',
                    name=col.replace('volatility_', '').replace('d', ' days')
                ))
            fig.update_layout(
                title='Rolling Volatility (Annualized)',
                xaxis_title='Date',
                yaxis_title='Volatility (%)',
                height=400
            )
            st.plotly_chart(fig, use_container_width=True)
        
        # Drawdown chart
        st.subheader("Drawdown Analysis")
        if 'drawdown' in metrics_df.columns:
            fig = px.area(
                metrics_df,
                x='date',
                y='drawdown',
                title='Drawdown Over Time',
                labels={'drawdown': 'Drawdown (%)', 'date': 'Date'}
            )
            fig.update_traces(line_color='red', fill='tozeroy')
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
        
        # Cumulative returns
        st.subheader("Cumulative Returns")
        if 'cumulative_return' in metrics_df.columns:
            fig = px.line(
                metrics_df,
                x='date',
                y='cumulative_return',
                title='Cumulative Returns',
                labels={'cumulative_return': 'Cumulative Return (%)', 'date': 'Date'}
            )
            fig.update_traces(line_color='green')
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
    
    with tab3:
        st.header("Anomaly Detection")
        
        if anomalies_df.empty:
            st.info("No anomalies detected.")
        else:
            st.subheader(f"Detected Anomalies: {len(anomalies_df)}")
            
            # Anomaly summary table
            st.dataframe(anomalies_df, use_container_width=True)
            
            # Anomaly timeline
            if 'date' in anomalies_df.columns:
                st.subheader("Anomaly Timeline")
                anomaly_counts = anomalies_df.groupby(anomalies_df['date'].dt.date).size().reset_index()
                anomaly_counts.columns = ['date', 'count']
                anomaly_counts['date'] = pd.to_datetime(anomaly_counts['date'])
                
                fig = px.bar(
                    anomaly_counts,
                    x='date',
                    y='count',
                    title='Anomalies Over Time',
                    labels={'count': 'Number of Anomalies', 'date': 'Date'}
                )
                fig.update_layout(height=300)
                st.plotly_chart(fig, use_container_width=True)
            
            # Anomaly types
            if 'anomaly_type' in anomalies_df.columns:
                st.subheader("Anomaly Types")
                type_counts = anomalies_df['anomaly_type'].value_counts()
                fig = px.pie(
                    values=type_counts.values,
                    names=type_counts.index,
                    title='Distribution of Anomaly Types'
                )
                st.plotly_chart(fig, use_container_width=True)
    
    with tab4:
        st.header("Custom Analysis")
        
        # SQL query interface
        st.subheader("SQL Query Interface")
        query = st.text_area(
            "Enter SQL query:",
            value="SELECT * FROM metrics LIMIT 10",
            height=100
        )
        
        if st.button("Execute Query"):
            try:
                warehouse = create_warehouse(db_path)
                result_df = query_warehouse(warehouse, query)
                warehouse.close()
                
                st.dataframe(result_df, use_container_width=True)
                st.success(f"Query returned {len(result_df)} rows")
            except Exception as e:
                st.error(f"Query failed: {e}")
        
        # Example queries
        st.subheader("Example Queries")
        example_queries = {
            "Recent metrics": "SELECT * FROM metrics ORDER BY date DESC LIMIT 20",
            "High volatility days": "SELECT date, volatility_30d FROM metrics WHERE volatility_30d > 0.3 ORDER BY volatility_30d DESC",
            "Worst drawdowns": "SELECT date, drawdown FROM metrics WHERE drawdown < -0.1 ORDER BY drawdown ASC LIMIT 10",
            "Anomaly details": "SELECT * FROM anomalies ORDER BY date DESC LIMIT 20"
        }
        
        for name, query in example_queries.items():
            with st.expander(name):
                st.code(query, language='sql')
                if st.button(f"Run: {name}", key=name):
                    try:
                        warehouse = create_warehouse(db_path)
                        result_df = query_warehouse(warehouse, query)
                        warehouse.close()
                        st.dataframe(result_df, use_container_width=True)
                    except Exception as e:
                        st.error(f"Query failed: {e}")


if __name__ == '__main__':
    main()

