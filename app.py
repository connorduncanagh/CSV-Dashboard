import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
from datetime import datetime
import os

# Page configuration
st.set_page_config(
    page_title="KPI Analytics Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for professional styling
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        text-align: center;
        margin-bottom: 2rem;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.1);
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1rem;
        border-radius: 15px;
        color: white;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        margin-bottom: 1rem;
    }
    .sidebar .sidebar-content {
        background: linear-gradient(180deg, #f8f9fa 0%, #e9ecef 100%);
    }
    .stSelectbox > div > div {
        background-color: #f8f9fa;
    }
    .plot-container {
        border: 1px solid #e0e0e0;
        border-radius: 10px;
        padding: 1rem;
        margin: 1rem 0;
        background: white;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
</style>
""", unsafe_allow_html=True)

def load_and_process_kpi_data(uploaded_file):
    """
    Process the KPI CSV file with your specific format
    """
    try:
        # Read the entire CSV without headers
        df_raw = pd.read_csv(uploaded_file, header=None)
        
        # Find the row with WEEK headers
        week_header_row = None
        for i, row in df_raw.iterrows():
            if any('WEEK' in str(cell) for cell in row.values if pd.notna(cell)):
                week_header_row = i
                break
        
        if week_header_row is None:
            st.error("Could not find the WEEK header row in the file")
            return None
        
        # Extract column headers
        week_headers = df_raw.iloc[week_header_row].fillna('')
        
        # Create clean column names
        clean_columns = ['KPI_Name']
        for col in week_headers[1:]:
            if 'WEEK' in str(col):
                clean_columns.append(str(col))
            elif str(col).strip():
                clean_columns.append(str(col))
            else:
                clean_columns.append(f'Week_{len(clean_columns)}')
        
        # Process data rows
        data_rows = []
        for i in range(week_header_row + 2, len(df_raw)):
            row = df_raw.iloc[i]
            
            # Skip empty rows or section headers
            first_cell = str(row.iloc[0]).strip() if pd.notna(row.iloc[0]) else ''
            
            # Skip section headers or empty rows
            if (first_cell.isupper() and len(first_cell.split()) <= 4) or first_cell == '':
                continue
            
            # Process KPI rows
            if first_cell:
                row_data = [first_cell]
                for j in range(1, len(clean_columns)):
                    if j < len(row):
                        cell_value = row.iloc[j]
                        if pd.isna(cell_value) or str(cell_value).strip() == '':
                            row_data.append(np.nan)
                        else:
                            # Clean numeric values
                            cleaned = str(cell_value).replace('$', '').replace(',', '').strip()
                            try:
                                numeric_val = float(cleaned) if cleaned else np.nan
                                row_data.append(numeric_val)
                            except:
                                row_data.append(np.nan)
                    else:
                        row_data.append(np.nan)
                
                # Add row if it has numeric data
                if any(isinstance(x, (int, float)) and not np.isnan(x) for x in row_data[1:]):
                    data_rows.append(row_data)
        
        if not data_rows:
            st.error("No valid KPI data found")
            return None
        
        # Create DataFrame
        df_clean = pd.DataFrame(data_rows, columns=clean_columns[:len(data_rows[0])])
        df_clean.set_index('KPI_Name', inplace=True)
        
        # Clean up
        df_clean = df_clean.dropna(axis=1, how='all')
        df_clean = df_clean.dropna(axis=0, how='all')
        
        st.success(f"Successfully processed {len(df_clean)} KPI rows and {len(df_clean.columns)} weeks")
        
        return df_clean
        
    except Exception as e:
        st.error(f"Error processing file: {str(e)}")
        return None

def parse_week_dates(column_names):
    """
    Parse week date ranges and return cleaner labels
    """
    parsed_dates = []
    for col in column_names:
        col_str = str(col)
        if 'WEEK' in col_str and col_str.count(' ') <= 2:
            parsed_dates.append(col_str)
        elif ' - ' in col_str:
            start_date = col_str.split(' - ')[0].strip()
            try:
                parsed_date = pd.to_datetime(start_date, format='%m/%d/%y')
                parsed_dates.append(f"Week {parsed_date.strftime('%m/%d')}")
            except:
                parsed_dates.append(col_str)
        else:
            parsed_dates.append(col_str)
    return parsed_dates

def create_summary_metrics(df, selected_kpis):
    """
    Create summary metric cards for selected KPIs
    """
    if df is None or df.empty or not selected_kpis:
        return
    
    cols = st.columns(min(len(selected_kpis), 4))
    
    for idx, kpi in enumerate(selected_kpis[:4]):
        if kpi in df.index:
            with cols[idx]:
                kpi_data = df.loc[kpi].dropna()
                if not kpi_data.empty:
                    current_value = kpi_data.iloc[-1]
                    previous_value = kpi_data.iloc[-2] if len(kpi_data) > 1 else current_value
                    
                    # Calculate change
                    if previous_value != 0:
                        change = ((current_value - previous_value) / abs(previous_value)) * 100
                    else:
                        change = 0
                    
                    # Format value
                    if current_value >= 1000000:
                        formatted_value = f"${current_value/1000000:.1f}M"
                    elif current_value >= 1000:
                        formatted_value = f"${current_value/1000:.1f}K"
                    else:
                        formatted_value = f"${current_value:.0f}"
                    
                    st.metric(
                        label=kpi,
                        value=formatted_value,
                        delta=f"{change:+.1f}%"
                    )

def create_enhanced_line_chart(df, kpi_name):
    """
    Create an enhanced line chart
    """
    if kpi_name not in df.index:
        st.warning(f"KPI '{kpi_name}' not found in data")
        return None
    
    kpi_data = df.loc[kpi_name].dropna()
    if kpi_data.empty:
        st.warning(f"No data available for '{kpi_name}'")
        return None
    
    x_labels = parse_week_dates(kpi_data.index)
    
    fig = go.Figure()
    
    # Main line
    fig.add_trace(go.Scatter(
        x=x_labels,
        y=kpi_data.values,
        mode='lines+markers',
        name=kpi_name,
        line=dict(color='#667eea', width=4),
        marker=dict(size=8, color='#667eea', line=dict(width=2, color='white')),
        hovertemplate='<b>%{y:,.0f}</b><br>Week: %{x}<br><extra></extra>',
    ))
    
    # Add trend line
    if len(kpi_data) > 2:
        z = np.polyfit(range(len(kpi_data)), kpi_data.values, 1)
        p = np.poly1d(z)
        trend_line = p(range(len(kpi_data)))
        
        fig.add_trace(go.Scatter(
            x=x_labels,
            y=trend_line,
            mode='lines',
            name='Trend',
            line=dict(color='red', width=3, dash='dash'),
            opacity=0.8
        ))
    
    # Add average line
    avg_value = kpi_data.mean()
    fig.add_hline(
        y=avg_value,
        line_dash="dot",
        line_color="green",
        opacity=0.7,
        annotation_text=f"Avg: {avg_value:,.0f}",
        annotation_position="top right"
    )
    
    fig.update_layout(
        title=dict(text=f'<b>{kpi_name} - Weekly Performance</b>', font=dict(size=20)),
        xaxis=dict(title='Week', showgrid=True, tickangle=45),
        yaxis=dict(title=kpi_name, showgrid=True, tickformat=',.0f'),
        hovermode='x unified',
        plot_bgcolor='white',
        height=500
    )
    
    return fig

def create_comparison_dashboard(df, selected_kpis):
    """
    Create multi-KPI comparison
    """
    if not selected_kpis or df is None:
        return
    
    fig = make_subplots(
        rows=len(selected_kpis),
        cols=1,
        subplot_titles=[f"<b>{kpi}</b>" for kpi in selected_kpis],
        vertical_spacing=0.08,
        shared_xaxes=True
    )
    
    colors = ['#667eea', '#764ba2', '#f093fb', '#f5576c', '#4facfe', '#00f2fe']
    
    for idx, kpi in enumerate(selected_kpis):
        if kpi in df.index:
            kpi_data = df.loc[kpi].dropna()
            if not kpi_data.empty:
                x_labels = parse_week_dates(kpi_data.index)
                
                fig.add_trace(
                    go.Scatter(
                        x=x_labels,
                        y=kpi_data.values,
                        mode='lines+markers',
                        name=kpi,
                        line=dict(color=colors[idx % len(colors)], width=3),
                        marker=dict(size=6),
                        hovertemplate=f'<b>{kpi}</b><br>%{{y:,.0f}}<br>%{{x}}<extra></extra>'
                    ),
                    row=idx+1,
                    col=1
                )
    
    fig.update_layout(
        title='<b>Multi-KPI Comparison Dashboard</b>',
        height=300 * len(selected_kpis),
        showlegend=False
    )
    
    return fig

def create_correlation_heatmap(df, selected_kpis):
    """
    Create correlation heatmap
    """
    if len(selected_kpis) < 2:
        st.info("Select at least 2 KPIs to see correlations")
        return None
    
    subset_df = df.loc[selected_kpis].T
    correlation_matrix = subset_df.corr()
    
    fig = go.Figure(data=go.Heatmap(
        z=correlation_matrix.values,
        x=correlation_matrix.columns,
        y=correlation_matrix.index,
        colorscale='RdBu',
        zmid=0,
        text=np.around(correlation_matrix.values, decimals=2),
        texttemplate="%{text}",
        textfont={"size": 12}
    ))
    
    fig.update_layout(
        title='<b>KPI Correlation Matrix</b>',
        width=600,
        height=500
    )
    
    return fig

def main():
    """
    Main dashboard function
    """
    st.markdown('<h1 class="main-header">📊 KPI Analytics Dashboard</h1>', unsafe_allow_html=True)
    
    # Sidebar
    st.sidebar.header("📁 Data Upload")
    uploaded_file = st.sidebar.file_uploader(
        "Upload your KPI CSV file",
        type=['csv'],
        help="Upload the CSV file with your weekly KPI data"
    )
    
    if uploaded_file is not None:
        # Load data
        with st.spinner('Processing your data...'):
            df = load_and_process_kpi_data(uploaded_file)
        
        if df is not None and not df.empty:
            st.success(f"✅ Data loaded! Found {len(df)} KPIs across {len(df.columns)} weeks")
            
            # Controls
            st.sidebar.header("🎛️ Dashboard Controls")
            
            available_kpis = list(df.index)
            selected_kpis = st.sidebar.multiselect(
                "Select KPIs to analyze:",
                available_kpis,
                default=available_kpis[:3] if len(available_kpis) >= 3 else available_kpis
            )
            
            if selected_kpis:
                # Summary metrics
                st.header("📈 Key Metrics Overview")
                create_summary_metrics(df, selected_kpis)
                
                # Tabs
                tab1, tab2, tab3, tab4 = st.tabs(["📊 Individual Charts", "🔄 Comparison", "🌡️ Correlation", "📋 Data"])
                
                with tab1:
                    st.header("Individual KPI Analysis")
                    
                    selected_single = st.selectbox("Choose KPI:", selected_kpis)
                    
                    if selected_single:
                        fig = create_enhanced_line_chart(df, selected_single)
                        if fig:
                            st.plotly_chart(fig, use_container_width=True)
                            
                            # Insights
                            kpi_data = df.loc[selected_single].dropna()
                            col1, col2, col3, col4 = st.columns(4)
                            
                            with col1:
                                st.metric("Highest", f"{kpi_data.max():,.0f}")
                            with col2:
                                st.metric("Lowest", f"{kpi_data.min():,.0f}")
                            with col3:
                                st.metric("Average", f"{kpi_data.mean():,.0f}")
                            with col4:
                                volatility = (kpi_data.std() / kpi_data.mean()) * 100
                                st.metric("Volatility", f"{volatility:.1f}%")
                
                with tab2:
                    st.header("Multi-KPI Comparison")
                    comparison_fig = create_comparison_dashboard(df, selected_kpis)
                    if comparison_fig:
                        st.plotly_chart(comparison_fig, use_container_width=True)
                
                with tab3:
                    st.header("Correlation Analysis")
                    correlation_fig = create_correlation_heatmap(df, selected_kpis)
                    if correlation_fig:
                        col1, col2 = st.columns([2, 1])
                        with col1:
                            st.plotly_chart(correlation_fig, use_container_width=True)
                        with col2:
                            st.info("""
                            **How to read:**
                            - +1: Strong positive correlation
                            - -1: Strong negative correlation  
                            - 0: No correlation
                            """)
                
                with tab4:
                    st.header("Raw Data View")
                    st.dataframe(df.loc[selected_kpis], use_container_width=True, height=400)
                    
                    csv = df.loc[selected_kpis].to_csv()
                    st.download_button("📥 Download CSV", csv, "filtered_kpi_data.csv", "text/csv")
            
            else:
                st.warning("Please select at least one KPI")
    
    else:
        st.info("👆 Upload your KPI CSV file to get started")

if __name__ == "__main__":
    main()
