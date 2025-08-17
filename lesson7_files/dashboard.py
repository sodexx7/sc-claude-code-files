"""
Professional E-commerce Sales Dashboard

A Streamlit dashboard for analyzing e-commerce sales performance with configurable
date filtering and comprehensive business metrics visualization.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, date
import warnings

from data_loader import EcommerceDataLoader
from business_metrics import *

warnings.filterwarnings('ignore')

# Page configuration
st.set_page_config(
    page_title="E-commerce Sales Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for professional styling
st.markdown("""
<style>
    .metric-card {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 0.5rem;
        border: 1px solid #e9ecef;
        text-align: center;
        height: 140px;
        display: flex;
        flex-direction: column;
        justify-content: center;
    }
    .metric-value {
        font-size: 2rem;
        font-weight: bold;
        color: #495057;
    }
    .metric-label {
        font-size: 0.9rem;
        color: #6c757d;
        margin-bottom: 0.5rem;
    }
    .trend-positive {
        color: #28a745;
        font-weight: bold;
    }
    .trend-negative {
        color: #dc3545;
        font-weight: bold;
    }
    .bottom-card {
        background-color: #f8f9fa;
        padding: 1.5rem;
        border-radius: 0.5rem;
        border: 1px solid #e9ecef;
        text-align: center;
        height: 160px;
        display: flex;
        flex-direction: column;
        justify-content: center;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    """Load and cache all datasets"""
    loader = EcommerceDataLoader()
    return {
        'sales_data': loader.get_sales_data(),
        'orders': loader.load_orders(),
        'products': loader.load_products(),
        'customers': loader.load_customers(),
        'reviews': loader.load_reviews()
    }

def format_number(value, format_type="currency"):
    """Format numbers for display"""
    if format_type == "currency":
        if value >= 1000000:
            return f"${value/1000000:.1f}M"
        elif value >= 1000:
            return f"${value/1000:.0f}K"
        else:
            return f"${value:.0f}"
    elif format_type == "percentage":
        return f"{value:.2f}%"
    elif format_type == "number":
        return f"{value:,.0f}"
    else:
        return str(value)

def create_trend_indicator(current, previous):
    """Create trend indicator with color and arrow"""
    if previous == 0:
        return "N/A", "black"
    
    change = ((current - previous) / previous) * 100
    if change > 0:
        return f"↗ +{change:.2f}%", "#28a745"
    elif change < 0:
        return f"↘ {change:.2f}%", "#dc3545"
    else:
        return f"→ {change:.2f}%", "#6c757d"

def main():
    # Load data
    data = load_data()
    sales_data = data['sales_data']
    
    # Header with title and date filter
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.title("E-commerce Sales Dashboard")
    
    with col2:
        # Get date range from data
        min_date = sales_data['order_purchase_timestamp'].min().date()
        max_date = sales_data['order_purchase_timestamp'].max().date()
        
        # Set default to 2023 year
        default_start = date(2023, 1, 1)
        default_end = date(2023, 12, 31)
        
        # Ensure defaults are within data range
        if default_start < min_date:
            default_start = min_date
        if default_end > max_date:
            default_end = max_date
        
        # Date range filter
        date_range = st.date_input(
            "Date Range Filter",
            value=(default_start, default_end),
            min_value=min_date,
            max_value=max_date,
            key="date_filter"
        )
        
        # Convert to datetime for filtering
        if len(date_range) == 2:
            start_date, end_date = date_range
            start_datetime = pd.to_datetime(start_date)
            end_datetime = pd.to_datetime(end_date) + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)
        else:
            start_datetime = pd.to_datetime(min_date)
            end_datetime = pd.to_datetime(max_date)
        
        # For year comparison, use same date range from previous year
        analysis_year = end_datetime.year
        comparison_year = analysis_year - 1
    
    # Filter data based on date range selection
    sales_filtered = sales_data[
        (sales_data['order_purchase_timestamp'] >= start_datetime) & 
        (sales_data['order_purchase_timestamp'] <= end_datetime)
    ]
    
    # Create comparison period (same date range, previous year)
    comp_start = start_datetime.replace(year=comparison_year)
    comp_end = end_datetime.replace(year=comparison_year)
    
    sales_comparison_filtered = sales_data[
        (sales_data['order_purchase_timestamp'] >= comp_start) & 
        (sales_data['order_purchase_timestamp'] <= comp_end)
    ]
    
    analysis_data = sales_filtered
    comparison_data = sales_comparison_filtered
    
    # Calculate metrics using filtered data
    current_revenue = analysis_data['price'].sum()
    comparison_revenue = comparison_data['price'].sum()
    revenue_growth = ((current_revenue - comparison_revenue) / comparison_revenue * 100) if comparison_revenue > 0 else 0
    
    current_orders = len(analysis_data.groupby('order_id'))
    comparison_orders = len(comparison_data.groupby('order_id'))
    order_growth = ((current_orders - comparison_orders) / comparison_orders * 100) if comparison_orders > 0 else 0
    
    current_aov = current_revenue / current_orders if current_orders > 0 else 0
    comparison_aov = comparison_revenue / comparison_orders if comparison_orders > 0 else 0
    aov_growth = ((current_aov - comparison_aov) / comparison_aov * 100) if comparison_aov > 0 else 0
    
    # Calculate monthly growth from filtered data
    monthly_growth = analysis_data.groupby('month')['price'].sum().pct_change() * 100
    
    # KPI Cards Row
    st.markdown("### Key Performance Indicators")
    
    kpi_col1, kpi_col2, kpi_col3, kpi_col4 = st.columns(4)
    
    with kpi_col1:
        revenue_trend, revenue_color = create_trend_indicator(current_revenue, comparison_revenue)
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Total Revenue</div>
            <div class="metric-value">{format_number(current_revenue)}</div>
            <div style="color: {revenue_color}; font-size: 0.8rem;">{revenue_trend}</div>
        </div>
        """, unsafe_allow_html=True)
    
    with kpi_col2:
        avg_monthly_growth = monthly_growth.mean() if not monthly_growth.empty else 0
        growth_color = "#28a745" if avg_monthly_growth > 0 else "#dc3545"
        growth_arrow = "↗" if avg_monthly_growth > 0 else "↘"
        
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Monthly Growth</div>
            <div class="metric-value">{avg_monthly_growth:.2f}%</div>
            <div style="color: {growth_color}; font-size: 0.8rem;">{growth_arrow} Average</div>
        </div>
        """, unsafe_allow_html=True)
    
    with kpi_col3:
        aov_trend, aov_color = create_trend_indicator(current_aov, comparison_aov)
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Average Order Value</div>
            <div class="metric-value">{format_number(current_aov)}</div>
            <div style="color: {aov_color}; font-size: 0.8rem;">{aov_trend}</div>
        </div>
        """, unsafe_allow_html=True)
    
    with kpi_col4:
        orders_trend, orders_color = create_trend_indicator(current_orders, comparison_orders)
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Total Orders</div>
            <div class="metric-value">{format_number(current_orders, 'number')}</div>
            <div style="color: {orders_color}; font-size: 0.8rem;">{orders_trend}</div>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Charts Grid (2x2)
    st.markdown("### Performance Analytics")
    
    chart_col1, chart_col2 = st.columns(2)
    
    with chart_col1:
        # Revenue Trend Line Chart
        st.subheader("Revenue Trend Comparison")
        
        # Prepare data for both years
        current_monthly = analysis_data.groupby('month')['price'].sum().reset_index()
        previous_monthly = comparison_data.groupby('month')['price'].sum().reset_index()
        
        fig_revenue = go.Figure()
        
        # Add current year line (solid)
        fig_revenue.add_trace(go.Scatter(
            x=current_monthly['month'],
            y=current_monthly['price'],
            mode='lines+markers',
            name=f'{analysis_year}',
            line=dict(color='#2E86C1', width=3),
            marker=dict(size=8)
        ))
        
        # Add previous year line (dashed)
        fig_revenue.add_trace(go.Scatter(
            x=previous_monthly['month'],
            y=previous_monthly['price'],
            mode='lines+markers',
            name=f'{comparison_year}',
            line=dict(color='#85C1E9', width=2, dash='dash'),
            marker=dict(size=6)
        ))
        
        fig_revenue.update_layout(
            height=420,
            xaxis_title="Month",
            yaxis_title="Revenue (USD)",
            showlegend=True,
            hovermode='x unified'
        )
        
        fig_revenue.update_xaxes(showgrid=True, gridwidth=1, gridcolor='lightgray')
        fig_revenue.update_yaxes(
            showgrid=True, 
            gridwidth=1, 
            gridcolor='lightgray',
            tickformat='$,.0f'
        )
        
        # Format Y-axis to show $300K instead of $300,000
        def format_currency_axis(fig):
            fig.update_yaxis(
                tickvals=fig.layout.yaxis.tickvals,
                ticktext=[f'${val/1000:.0f}K' if val >= 1000 else f'${val:.0f}' 
                         for val in fig.layout.yaxis.tickvals] if fig.layout.yaxis.tickvals else None
            )
        
        # Apply custom formatting
        fig_revenue.update_layout(
            yaxis=dict(
                tickmode='linear',
                dtick=50000,
                tickformat='.0f',
                tickprefix='$',
                ticksuffix='',
            )
        )
        
        # Override with custom formatter
        max_val = max(current_monthly['price'].max(), previous_monthly['price'].max())
        tick_interval = max_val // 6
        tick_vals = [i * tick_interval for i in range(7)]
        tick_texts = [f'${val/1000:.0f}K' if val >= 1000 else f'${val:.0f}' for val in tick_vals]
        
        fig_revenue.update_yaxes(
            tickvals=tick_vals,
            ticktext=tick_texts
        )
        
        st.plotly_chart(fig_revenue, use_container_width=True)
    
    with chart_col2:
        # Top 10 Categories Bar Chart
        st.subheader("Top 10 Product Categories")
        
        # Filter products data for selected date range
        category_performance = calculate_product_category_performance(analysis_data, data['products'], analysis_year)
        top_10_categories = category_performance.head(10)
        
        # Create blue gradient colors
        max_val = top_10_categories['price'].max()
        colors = [f'rgba(46, 134, 193, {0.3 + 0.7 * (val/max_val)})' for val in top_10_categories['price']]
        
        fig_categories = go.Figure(data=[
            go.Bar(
                y=top_10_categories['product_category_name'][::-1],  # Reverse for descending order
                x=top_10_categories['price'][::-1],
                orientation='h',
                marker_color=colors[::-1],
                text=[format_number(val) for val in top_10_categories['price'][::-1]],
                textposition='outside'
            )
        ])
        
        fig_categories.update_layout(
            height=420,
            xaxis_title="Revenue (USD)",
            yaxis_title="Product Category",
            showlegend=False
        )
        
        fig_categories.update_xaxes(showgrid=True, gridwidth=1, gridcolor='lightgray')
        
        # Format X-axis to show $300K and $2M format
        max_cat_val = top_10_categories['price'].max()
        tick_interval = max_cat_val // 5
        tick_vals = [i * tick_interval for i in range(6)]
        tick_texts = [format_number(val) for val in tick_vals]
        
        fig_categories.update_xaxes(
            tickvals=tick_vals,
            ticktext=tick_texts
        )
        
        st.plotly_chart(fig_categories, use_container_width=True)
    
    # Second row of charts
    chart_col3, chart_col4 = st.columns(2)
    
    with chart_col3:
        # Revenue by State Choropleth Map
        st.subheader("Revenue by State")
        
        # Filter geographic data for selected date range
        geographic_performance = calculate_geographic_performance(
            analysis_data, data['orders'], data['customers'], analysis_year
        )
        
        fig_map = px.choropleth(
            geographic_performance,
            locations='customer_state',
            color='price',
            locationmode='USA-states',
            scope='usa',
            color_continuous_scale='Blues',
            labels={'price': 'Revenue (USD)', 'customer_state': 'State'}
        )
        
        fig_map.update_layout(
            height=420,
            geo=dict(
                showframe=False,
                showcoastlines=True,
                projection_type='albers usa'
            )
        )
        
        st.plotly_chart(fig_map, use_container_width=True)
    
    with chart_col4:
        # Satisfaction vs Delivery Time
        st.subheader("Customer Satisfaction by Delivery Speed")
        
        # Filter satisfaction data for selected date range
        satisfaction_metrics = calculate_customer_satisfaction_metrics(analysis_data, data['reviews'], analysis_year)
        delivery_satisfaction = satisfaction_metrics['delivery_satisfaction_by_speed']
        
        categories = list(delivery_satisfaction.keys())
        scores = list(delivery_satisfaction.values())
        
        fig_satisfaction = go.Figure(data=[
            go.Bar(
                x=categories,
                y=scores,
                marker_color='#3498DB',
                text=[f'{score:.2f}' for score in scores],
                textposition='outside'
            )
        ])
        
        fig_satisfaction.update_layout(
            height=420,
            xaxis_title="Delivery Time Category",
            yaxis_title="Average Review Score",
            yaxis=dict(range=[3.8, 4.3]),
            showlegend=False
        )
        
        fig_satisfaction.update_yaxes(showgrid=True, gridwidth=1, gridcolor='lightgray')
        
        st.plotly_chart(fig_satisfaction, use_container_width=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Bottom Row Cards
    st.markdown("### Additional Metrics")
    
    bottom_col1, bottom_col2 = st.columns(2)
    
    with bottom_col1:
        # Average Delivery Time Card
        current_delivery = satisfaction_metrics['avg_delivery_time_days']
        
        # Calculate previous period delivery time for trend
        prev_satisfaction = calculate_customer_satisfaction_metrics(comparison_data, data['reviews'], comparison_year)
        previous_delivery = prev_satisfaction['avg_delivery_time_days']
        
        delivery_trend, delivery_color = create_trend_indicator(current_delivery, previous_delivery)
        
        st.markdown(f"""
        <div class="bottom-card">
            <div class="metric-label">Average Delivery Time</div>
            <div class="metric-value">{current_delivery:.1f} days</div>
            <div style="color: {delivery_color}; font-size: 0.9rem;">{delivery_trend}</div>
        </div>
        """, unsafe_allow_html=True)
    
    with bottom_col2:
        # Review Score Card
        avg_review = satisfaction_metrics['avg_review_score']
        stars = "★" * int(round(avg_review))
        
        st.markdown(f"""
        <div class="bottom-card">
            <div class="metric-label">Average Review Score</div>
            <div class="metric-value">{avg_review:.2f}/5.0</div>
            <div style="color: #f39c12; font-size: 1.2rem;">{stars}</div>
        </div>
        """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()