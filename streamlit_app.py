import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from math import radians, cos, sin, asin, sqrt
import os

# Set page config
st.set_page_config(page_title="BEB Conversion Analysis Dashboard", layout="wide", initial_sidebar_state="expanded")

# Title and description
st.title("Battery-Electric Bus (BEB) Conversion Priority Dashboard")
st.markdown("""
This interactive dashboard helps evaluate and prioritize bus routes for battery-electric conversion 
using TOPSIS (Technique for Order of Preference by Similarity to Ideal Solution) multi-criteria decision making.
""")

# Load data (cached for efficiency)
@st.cache_data
def load_gtfs_data():
    gtfs_path = r".\output_dir\gtfs_stm"
    
    routes_df = pd.read_csv(os.path.join(gtfs_path, 'routes.txt'))
    trips_df = pd.read_csv(os.path.join(gtfs_path, 'trips.txt'))
    stop_times_df = pd.read_csv(os.path.join(gtfs_path, 'stop_times.txt'))
    shapes_df = pd.read_csv(os.path.join(gtfs_path, 'shapes.txt'))
    stops_df = pd.read_csv(os.path.join(gtfs_path, 'stops.txt'))
    calendar_df = pd.read_csv(os.path.join(gtfs_path, 'calendar.txt'))
    
    return routes_df, trips_df, stop_times_df, shapes_df, stops_df, calendar_df

@st.cache_data
def calculate_route_metrics(routes_df, trips_df, stop_times_df, shapes_df, stops_df, calendar_df):
    """Calculate metrics for each route"""
    
    # Daily trips
    weekday_services = calendar_df[calendar_df['monday'] == 1]['service_id'].unique()
    weekday_trips = trips_df[trips_df['service_id'].isin(weekday_services)]
    daily_trips = weekday_trips.groupby('route_id').size().reset_index(name='daily_trips')
    
    # Distance calculation using haversine
    def haversine(lon1, lat1, lon2, lat2):
        lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
        dlon = lon2 - lon1
        dlat = lat2 - lat1
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * asin(sqrt(a))
        return c * 6371
    
    shape_lengths = {}
    for shape_id in shapes_df['shape_id'].unique():
        shape_points = shapes_df[shapes_df['shape_id'] == shape_id].sort_values('shape_pt_sequence')
        if len(shape_points) > 1:
            total_distance = 0
            for i in range(len(shape_points) - 1):
                lat1, lon1 = shape_points.iloc[i][['shape_pt_lat', 'shape_pt_lon']]
                lat2, lon2 = shape_points.iloc[i+1][['shape_pt_lat', 'shape_pt_lon']]
                total_distance += haversine(lon1, lat1, lon2, lat2)
            shape_lengths[shape_id] = total_distance
    
    trip_distances = []
    for idx, trip in weekday_trips.iterrows():
        if pd.notna(trip['shape_id']) and trip['shape_id'] in shape_lengths:
            trip_distances.append({
                'route_id': trip['route_id'],
                'distance_km': shape_lengths[trip['shape_id']]
            })
    
    trip_distances_df = pd.DataFrame(trip_distances)
    avg_distance = trip_distances_df.groupby('route_id')['distance_km'].mean().reset_index(name='avg_trip_distance_km')
    
    # Headway calculation
    def calculate_headway(stop_times_group):
        departure_times = pd.to_datetime(stop_times_group['departure_time'], format='%H:%M:%S', errors='coerce')
        departure_times = departure_times.dropna().sort_values()
        if len(departure_times) < 2:
            return np.nan
        headways = departure_times.diff().dt.total_seconds() / 60
        return headways.dropna().mean()
    
    first_stops = stop_times_df.sort_values(['trip_id', 'stop_sequence']).drop_duplicates('trip_id')
    first_stops = first_stops.merge(weekday_trips[['trip_id', 'route_id']], on='trip_id')
    
    headways = []
    for route_id in first_stops['route_id'].unique():
        route_stops = first_stops[first_stops['route_id'] == route_id]
        headway = calculate_headway(route_stops)
        if not np.isnan(headway):
            headways.append({'route_id': route_id, 'avg_headway_min': headway})
    
    avg_headway = pd.DataFrame(headways)
    
    # Merge all metrics
    route_info = routes_df[['route_id', 'route_short_name', 'route_long_name']].copy()
    route_metrics = (route_info
        .merge(daily_trips, on='route_id', how='left')
        .merge(avg_distance, on='route_id', how='left')
        .merge(avg_headway, on='route_id', how='left')
    )
    
    route_metrics = route_metrics.dropna(subset=['daily_trips', 'avg_trip_distance_km', 'avg_headway_min'])
    
    # Add synthetic metrics
    np.random.seed(42)
    route_metrics['low_income_area_percentage'] = np.random.randint(20, 90, len(route_metrics))
    route_metrics['elevation_gain_m'] = np.random.randint(20, 300, len(route_metrics))
    
    # GHG savings
    route_metrics['ghg_savings_kg'] = (route_metrics['daily_trips'] * 
                                        route_metrics['avg_trip_distance_km'] * 0.9)
    route_metrics['ghg_savings_annual'] = route_metrics['ghg_savings_kg'] * 365 / 1000
    
    return route_metrics

class TOPSISAnalyzer:
    """TOPSIS multi-criteria decision making analyzer"""
    
    def __init__(self, criteria_names, weights, benefit_criteria):
        self.criteria_names = criteria_names
        self.weights = np.array(weights)
        self.benefit_criteria = np.array(benefit_criteria)
        
        if not np.isclose(self.weights.sum(), 1.0):
            self.weights = self.weights / self.weights.sum()
    
    def normalize_matrix(self, decision_matrix):
        denominator = np.sqrt((decision_matrix ** 2).sum(axis=0))
        return decision_matrix / denominator
    
    def calculate_weighted_matrix(self, normalized_matrix):
        return normalized_matrix * self.weights
    
    def find_ideal_solutions(self, weighted_matrix):
        ideal = np.zeros(len(self.criteria_names))
        negative_ideal = np.zeros(len(self.criteria_names))
        
        for j in range(len(self.criteria_names)):
            if self.benefit_criteria[j]:
                ideal[j] = weighted_matrix[:, j].max()
                negative_ideal[j] = weighted_matrix[:, j].min()
            else:
                ideal[j] = weighted_matrix[:, j].min()
                negative_ideal[j] = weighted_matrix[:, j].max()
        
        return ideal, negative_ideal
    
    def calculate_distances(self, weighted_matrix, ideal, negative_ideal):
        distance_ideal = np.sqrt(((weighted_matrix - ideal) ** 2).sum(axis=1))
        distance_negative_ideal = np.sqrt(((weighted_matrix - negative_ideal) ** 2).sum(axis=1))
        return distance_ideal, distance_negative_ideal
    
    def calculate_scores(self, distance_ideal, distance_negative_ideal):
        denominator = distance_ideal + distance_negative_ideal
        denominator = np.where(denominator == 0, 1e-10, denominator)
        return distance_negative_ideal / denominator
    
    def rank(self, decision_matrix):
        normalized = self.normalize_matrix(decision_matrix)
        weighted = self.calculate_weighted_matrix(normalized)
        ideal, negative_ideal = self.find_ideal_solutions(weighted)
        dist_ideal, dist_neg_ideal = self.calculate_distances(weighted, ideal, negative_ideal)
        scores = self.calculate_scores(dist_ideal, dist_neg_ideal)
        rankings = np.argsort(-scores)
        return scores, rankings, weighted, ideal, negative_ideal

# Load data
routes_df, trips_df, stop_times_df, shapes_df, stops_df, calendar_df = load_gtfs_data()
route_metrics = calculate_route_metrics(routes_df, trips_df, stop_times_df, shapes_df, stops_df, calendar_df)

# Tabs
tab1, tab2, tab3 = st.tabs(["4-Criteria Analysis", "5-Criteria Analysis (with GHG)", "Route Details"])

with tab1:
    st.header("4-Criteria TOPSIS Analysis")
    
    # Weight sliders
    st.subheader("Adjust Criteria Weights")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        w_ridership = st.slider("Daily Ridership", 0.0, 1.0, 0.30, 0.05, key="w1")
    with col2:
        w_distance = st.slider("Avg Distance", 0.0, 1.0, 0.25, 0.05, key="w2")
    with col3:
        w_elevation = st.slider("Elevation Gain", 0.0, 1.0, 0.25, 0.05, key="w3")
    with col4:
        w_equity = st.slider("Equity Index", 0.0, 1.0, 0.20, 0.05, key="w4")
    
    # Normalize weights
    total_weight = w_ridership + w_distance + w_elevation + w_equity
    weights = np.array([w_ridership, w_distance, w_elevation, w_equity]) / total_weight
    
    # Display normalized weights
    st.info(f"✓ Normalized Weights: Ridership={weights[0]:.2%} | Distance={weights[1]:.2%} | Elevation={weights[2]:.2%} | Equity={weights[3]:.2%}")
    
    # Run TOPSIS
    criteria_names = ['Daily Ridership', 'Avg Distance (km)', 'Elevation Gain (m)', 'Equity Index (%)']
    benefit_criteria = [True, False, False, True]
    
    decision_data = route_metrics[[
        'daily_trips', 'avg_trip_distance_km', 'elevation_gain_m', 'low_income_area_percentage'
    ]].values
    
    topsis = TOPSISAnalyzer(criteria_names, weights, benefit_criteria)
    scores, rankings, weighted_matrix, ideal, negative_ideal = topsis.rank(decision_data)
    
    # Results
    results_df = route_metrics[['route_id', 'route_short_name', 'route_long_name']].copy()
    results_df['TOPSIS_Score'] = scores
    results_df_sorted = results_df.sort_values('TOPSIS_Score', ascending=False).reset_index(drop=True)
    results_df_sorted['Rank'] = range(1, len(results_df_sorted) + 1)
    
    # Display metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Routes", len(route_metrics))
    with col2:
        st.metric("Highest Score", f"{results_df_sorted['TOPSIS_Score'].max():.4f}")
    with col3:
        st.metric("Lowest Score", f"{results_df_sorted['TOPSIS_Score'].min():.4f}")
    with col4:
        st.metric("Mean Score", f"{results_df_sorted['TOPSIS_Score'].mean():.4f}")
    
    # Plotly Visualizations
    st.subheader("Interactive Visualizations")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Scatter plot - TOP 15 ROUTES ONLY
        top_15_routes = results_df_sorted.head(15)
        top_15_metrics = top_15_routes.merge(
            route_metrics[['route_short_name', 'daily_trips', 'avg_trip_distance_km', 'low_income_area_percentage']],
            on='route_short_name',
            how='left'
        )
        
        fig_scatter = px.scatter(
            top_15_metrics,
            x='daily_trips',
            y='TOPSIS_Score',
            size='avg_trip_distance_km',
            color='low_income_area_percentage',
            hover_name='route_short_name',
            labels={
                'daily_trips': 'Daily Ridership (trips/day)',
                'TOPSIS_Score': 'TOPSIS Score',
                'avg_trip_distance_km': 'Trip Distance (km)',
                'low_income_area_percentage': 'Equity Index (%)'
            },
            title='Top 15 Priority Routes (Size = Distance, Color = Equity)',
            color_continuous_scale='RdYlGn'
        )
        fig_scatter.update_traces(marker=dict(line=dict(width=1, color='black')))
        st.plotly_chart(fig_scatter, use_container_width=True, key='tab1_scatter_top15')
    
    with col2:
        # Stacked breakdown - contribution of each criterion to scores
        st.subheader("Criteria Contribution to Top 15 Scores")
        
        top_15_routes = results_df_sorted.head(15)
        top_15_metrics = top_15_routes.merge(
            route_metrics[['route_short_name', 'daily_trips', 'avg_trip_distance_km', 'elevation_gain_m', 'low_income_area_percentage']],
            on='route_short_name',
            how='left'
        )
        
        # Normalize each criterion for stacking (0-1 scale within top 15)
        breakdown_data = top_15_metrics[['route_short_name']].copy()
        
        # Normalize each criterion
        breakdown_data['Ridership'] = (top_15_metrics['daily_trips'] - top_15_metrics['daily_trips'].min()) / (top_15_metrics['daily_trips'].max() - top_15_metrics['daily_trips'].min())
        breakdown_data['Distance'] = 1 - (top_15_metrics['avg_trip_distance_km'] - top_15_metrics['avg_trip_distance_km'].min()) / (top_15_metrics['avg_trip_distance_km'].max() - top_15_metrics['avg_trip_distance_km'].min())
        breakdown_data['Elevation'] = 1 - (top_15_metrics['elevation_gain_m'] - top_15_metrics['elevation_gain_m'].min()) / (top_15_metrics['elevation_gain_m'].max() - top_15_metrics['elevation_gain_m'].min())
        breakdown_data['Equity'] = (top_15_metrics['low_income_area_percentage'] - top_15_metrics['low_income_area_percentage'].min()) / (top_15_metrics['low_income_area_percentage'].max() - top_15_metrics['low_income_area_percentage'].min())
        
        # Create sequential index instead of route names as x-axis
        breakdown_data['Index'] = range(len(breakdown_data))
        
        fig_breakdown = go.Figure(data=[
            go.Bar(name='Ridership', x=breakdown_data['Index'], y=breakdown_data['Ridership'], 
                   text=breakdown_data['route_short_name'], textposition='outside'),
            go.Bar(name='Distance', x=breakdown_data['Index'], y=breakdown_data['Distance']),
            go.Bar(name='Elevation', x=breakdown_data['Index'], y=breakdown_data['Elevation']),
            go.Bar(name='Equity', x=breakdown_data['Index'], y=breakdown_data['Equity'])
        ])
        
        fig_breakdown.update_layout(
            barmode='stack',
            title='Criteria Contribution Breakdown (Top 15)',
            xaxis_title='Route Rank',
            yaxis_title='Normalized Contribution',
            height=500,
            hovermode='x unified'
        )
        fig_breakdown.update_xaxes(tickvals=[], ticktext=[], tickangle=-45)
        st.plotly_chart(fig_breakdown, use_container_width=True, key='tab1_breakdown_criteria')
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Histogram - Show distribution
        fig_hist = px.histogram(
            results_df_sorted,
            x='TOPSIS_Score',
            nbins=20,
            title='Score Distribution (All Routes)',
            labels={'TOPSIS_Score': 'Score', 'count': 'Frequency'},
            color_discrete_sequence=['#1f77b4']
        )
        fig_hist.add_vline(
            x=results_df_sorted['TOPSIS_Score'].mean(),
            line_dash="dash",
            line_color="red",
            annotation_text="Mean",
            annotation_position="top right"
        )
        st.plotly_chart(fig_hist, use_container_width=True, key='tab1_histogram_scores')
    
    with col2:
        # Priority Tier Distribution
        top_tier_threshold = results_df_sorted['TOPSIS_Score'].mean() + 0.5 * results_df_sorted['TOPSIS_Score'].std()
        middle_tier_threshold = results_df_sorted['TOPSIS_Score'].mean() - 0.5 * results_df_sorted['TOPSIS_Score'].std()
        
        top_tier = len(results_df_sorted[results_df_sorted['TOPSIS_Score'] >= top_tier_threshold])
        middle_tier = len(results_df_sorted[(results_df_sorted['TOPSIS_Score'] < top_tier_threshold) & 
                                             (results_df_sorted['TOPSIS_Score'] >= middle_tier_threshold)])
        lower_tier = len(results_df_sorted[results_df_sorted['TOPSIS_Score'] < middle_tier_threshold])
        
        fig_tier = px.bar(
            x=['Top Tier', 'Middle Tier', 'Lower Tier'],
            y=[top_tier, middle_tier, lower_tier],
            labels={'x': 'Priority Tier', 'y': 'Number of Routes'},
            title='Route Distribution by Priority Tier',
            color=['#2ecc71', '#f39c12', '#e74c3c']
        )
        fig_tier.update_layout(showlegend=False, height=450)
        st.plotly_chart(fig_tier, use_container_width=True, key='tab1_tier_distribution')
    
    # Ranking table - TOP 15 ONLY
    st.subheader("Top 15 Route Rankings")
    
    # Create interactive data table with top 15
    table_data = results_df_sorted.head(15)[['Rank', 'route_short_name', 'route_long_name', 'TOPSIS_Score']].copy()
    table_data.columns = ['Rank', 'Route', 'Route Name', 'Score']
    table_data['Score'] = table_data['Score'].apply(lambda x: f"{x:.4f}")
    
    # Merge with criteria data
    display_df = table_data.merge(
        route_metrics[['route_short_name', 'daily_trips', 'avg_trip_distance_km', 'elevation_gain_m', 'low_income_area_percentage', 'ghg_savings_annual']],
        left_on='Route',
        right_on='route_short_name',
        how='left'
    ).drop('route_short_name', axis=1)
    
    display_df.columns = ['Rank', 'Route', 'Route Name', 'Score', 'Daily Trips', 'Avg Dist (km)', 'Elevation (m)', 'Equity (%)', 'Annual GHG (tonnes CO₂)']
    
    st.dataframe(display_df, use_container_width=True, height=400)

with tab2:
    st.header("5-Criteria TOPSIS Analysis (Including GHG Savings)")
    
    # Weight sliders
    st.subheader("Adjust Criteria Weights")
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        w_ridership_5 = st.slider("Daily Ridership", 0.0, 1.0, 0.25, 0.05, key="w1_5")
    with col2:
        w_distance_5 = st.slider("Avg Distance", 0.0, 1.0, 0.20, 0.05, key="w2_5")
    with col3:
        w_elevation_5 = st.slider("Elevation Gain", 0.0, 1.0, 0.20, 0.05, key="w3_5")
    with col4:
        w_equity_5 = st.slider("Equity Index", 0.0, 1.0, 0.15, 0.05, key="w4_5")
    with col5:
        w_ghg_5 = st.slider("GHG Savings", 0.0, 1.0, 0.20, 0.05, key="w5_5")
    
    # Normalize weights
    total_weight_5 = w_ridership_5 + w_distance_5 + w_elevation_5 + w_equity_5 + w_ghg_5
    weights_5 = np.array([w_ridership_5, w_distance_5, w_elevation_5, w_equity_5, w_ghg_5]) / total_weight_5
    
    st.info(f"✓ Normalized Weights: Ridership={weights_5[0]:.2%} | Distance={weights_5[1]:.2%} | Elevation={weights_5[2]:.2%} | Equity={weights_5[3]:.2%} | GHG={weights_5[4]:.2%}")
    
    # Run TOPSIS with 5 criteria
    criteria_names_5 = ['Daily Ridership', 'Avg Distance (km)', 'Elevation Gain (m)', 'Equity Index (%)', 'GHG Savings (kg/day)']
    benefit_criteria_5 = [True, False, False, True, True]
    
    decision_data_5 = route_metrics[[
        'daily_trips', 'avg_trip_distance_km', 'elevation_gain_m', 'low_income_area_percentage', 'ghg_savings_kg'
    ]].values
    
    topsis_5 = TOPSISAnalyzer(criteria_names_5, weights_5, benefit_criteria_5)
    scores_5, rankings_5, weighted_matrix_5, ideal_5, negative_ideal_5 = topsis_5.rank(decision_data_5)
    
    # Results
    results_df_5 = route_metrics[['route_id', 'route_short_name', 'route_long_name']].copy()
    results_df_5['TOPSIS_Score'] = scores_5
    results_df_5_sorted = results_df_5.sort_values('TOPSIS_Score', ascending=False).reset_index(drop=True)
    results_df_5_sorted['Rank'] = range(1, len(results_df_5_sorted) + 1)
    
    # Display metrics
    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric("Total Routes", len(route_metrics))
    with col2:
        st.metric("Highest Score", f"{results_df_5_sorted['TOPSIS_Score'].max():.4f}")
    with col3:
        st.metric("Lowest Score", f"{results_df_5_sorted['TOPSIS_Score'].min():.4f}")
    with col4:
        st.metric("Mean Score", f"{results_df_5_sorted['TOPSIS_Score'].mean():.4f}")
    with col5:
        total_ghg = route_metrics['ghg_savings_annual'].sum()
        st.metric("Total GHG Savings (Annual)", f"{total_ghg:.0f} tonnes CO₂")
    
    # Plotly Visualizations
    st.subheader("Interactive Visualizations")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Scatter plot with GHG sizing - TOP 15 ONLY
        top_15_5c = results_df_5_sorted.head(15).merge(
            route_metrics[['route_short_name', 'daily_trips', 'avg_trip_distance_km', 'ghg_savings_annual', 'low_income_area_percentage']],
            on='route_short_name',
            how='left'
        )
        
        fig_scatter_5 = px.scatter(
            top_15_5c,
            x='daily_trips',
            y='TOPSIS_Score',
            size='ghg_savings_annual',
            color='low_income_area_percentage',
            hover_name='route_short_name',
            labels={
                'daily_trips': 'Daily Ridership (trips/day)',
                'TOPSIS_Score': 'TOPSIS Score (5 Criteria)',
                'ghg_savings_annual': 'Annual GHG Savings (tonnes CO₂)',
                'low_income_area_percentage': 'Equity Index (%)'
            },
            title='Top 15 Route Priority Analysis - 5 Criteria (Size = GHG Savings)',
            color_continuous_scale='Greens'
        )
        fig_scatter_5.update_traces(marker=dict(line=dict(width=1, color='darkgreen')))
        st.plotly_chart(fig_scatter_5, use_container_width=True, key='tab2_scatter_top15')
    
    with col2:
        # Top 15 routes bar chart with sequential x-axis
        top_15_5 = results_df_5_sorted.head(15).copy()
        top_15_5['Index'] = range(len(top_15_5))
        
        fig_bar_5 = px.bar(
            top_15_5,
            x='Index',
            y='TOPSIS_Score',
            labels={'Index': '', 'TOPSIS_Score': 'Score'},
            title='Top 15 Priority Routes (5 Criteria)',
            color='TOPSIS_Score',
            color_continuous_scale='RdYlGn'
        )
        fig_bar_5.update_layout(height=500, showlegend=False, xaxis_title='')
        fig_bar_5.update_xaxes(tickvals=[])
        st.plotly_chart(fig_bar_5, use_container_width=True, key='tab2_bar_top15')
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Stacked breakdown - GHG, Ridership, Distance for Top 15
        top_15_ghg_tab2 = results_df_5_sorted.head(15).merge(
            route_metrics[['route_short_name', 'daily_trips', 'avg_trip_distance_km', 'ghg_savings_annual']],
            on='route_short_name',
            how='left'
        )
        
        # Create sequential index
        ghg_breakdown_tab2 = pd.DataFrame()
        ghg_breakdown_tab2['Index'] = range(len(top_15_ghg_tab2))
        
        # Normalize metrics for stacking
        ghg_breakdown_tab2['GHG Savings'] = (top_15_ghg_tab2['ghg_savings_annual'] - top_15_ghg_tab2['ghg_savings_annual'].min()) / (top_15_ghg_tab2['ghg_savings_annual'].max() - top_15_ghg_tab2['ghg_savings_annual'].min())
        ghg_breakdown_tab2['Ridership'] = (top_15_ghg_tab2['daily_trips'] - top_15_ghg_tab2['daily_trips'].min()) / (top_15_ghg_tab2['daily_trips'].max() - top_15_ghg_tab2['daily_trips'].min())
        ghg_breakdown_tab2['Distance'] = (top_15_ghg_tab2['avg_trip_distance_km'] - top_15_ghg_tab2['avg_trip_distance_km'].min()) / (top_15_ghg_tab2['avg_trip_distance_km'].max() - top_15_ghg_tab2['avg_trip_distance_km'].min())
        
        fig_ghg_breakdown_tab2 = go.Figure(data=[
            go.Bar(name='GHG Savings', x=ghg_breakdown_tab2['Index'], y=ghg_breakdown_tab2['GHG Savings']),
            go.Bar(name='Ridership', x=ghg_breakdown_tab2['Index'], y=ghg_breakdown_tab2['Ridership']),
            go.Bar(name='Distance', x=ghg_breakdown_tab2['Index'], y=ghg_breakdown_tab2['Distance'])
        ])
        
        fig_ghg_breakdown_tab2.update_layout(
            barmode='stack',
            title='GHG & Operational Metrics (Top 15 - 5 Criteria)',
            xaxis_title='',
            yaxis_title='Normalized Value',
            height=500,
            hovermode='x unified'
        )
        fig_ghg_breakdown_tab2.update_xaxes(tickvals=[])
        st.plotly_chart(fig_ghg_breakdown_tab2, use_container_width=True, key='tab2_breakdown_ghg')
    
    with col2:
        # Score comparison (4C vs 5C for top 15 routes)
        comparison_sample = results_df_sorted.head(15).copy()
        comparison_sample['Score_5C'] = comparison_sample['route_id'].map(
            results_df_5_sorted.set_index('route_id')['TOPSIS_Score']
        )
        comparison_sample['Index'] = range(len(comparison_sample))
        
        fig_comparison = go.Figure(data=[
            go.Bar(name='4 Criteria', x=comparison_sample['Index'], y=comparison_sample['TOPSIS_Score']),
            go.Bar(name='5 Criteria (+ GHG)', x=comparison_sample['Index'], y=comparison_sample['Score_5C'])
        ])
        fig_comparison.update_layout(
            barmode='group',
            title='Score Comparison: 4 Criteria vs 5 Criteria (Top 15)',
            xaxis_title='',
            yaxis_title='TOPSIS Score',
            height=450,
            hovermode='x unified'
        )
        fig_comparison.update_xaxes(tickvals=[])
        st.plotly_chart(fig_comparison, use_container_width=True, key='tab2_comparison_4c_5c')
    
    # Ranking table
    st.subheader("Route Rankings (5 Criteria)")
    
    table_data_5 = results_df_5_sorted[['Rank', 'route_short_name', 'route_long_name', 'TOPSIS_Score']].copy()
    table_data_5.columns = ['Rank', 'Route', 'Route Name', 'Score']
    table_data_5['Score'] = table_data_5['Score'].apply(lambda x: f"{x:.4f}")
    
    # Merge with criteria data
    display_df_5 = table_data_5.merge(
        route_metrics[['route_short_name', 'daily_trips', 'avg_trip_distance_km', 'elevation_gain_m', 
                       'low_income_area_percentage', 'ghg_savings_annual']],
        left_on='Route',
        right_on='route_short_name',
        how='left'
    ).drop('route_short_name', axis=1)
    
    display_df_5.columns = ['Rank', 'Route', 'Route Name', 'Score', 'Daily Trips', 'Avg Dist (km)', 
                             'Elevation (m)', 'Equity (%)', 'GHG Annual (tonnes)']
    display_df_5['GHG Annual (tonnes)'] = display_df_5['GHG Annual (tonnes)'].apply(lambda x: f"{x:.2f}")
    
    st.dataframe(display_df_5, use_container_width=True, height=400)

with tab3:
    st.header("📍 Route Details & Comparison")
    
    # Route selector
    selected_route = st.selectbox(
        "Select a route to view details:",
        options=route_metrics['route_short_name'].values,
        format_func=lambda x: f"Route {x}"
    )
    
    # Get route data
    route_data = route_metrics[route_metrics['route_short_name'] == selected_route].iloc[0]
    score_4c = results_df_sorted[results_df_sorted['route_id'] == route_data['route_id']]['TOPSIS_Score'].values[0]
    rank_4c = results_df_sorted[results_df_sorted['route_id'] == route_data['route_id']]['Rank'].values[0]
    score_5c = results_df_5_sorted[results_df_5_sorted['route_id'] == route_data['route_id']]['TOPSIS_Score'].values[0]
    rank_5c = results_df_5_sorted[results_df_5_sorted['route_id'] == route_data['route_id']]['Rank'].values[0]
    
    st.subheader(f"Route {selected_route}: {route_data['route_long_name']}")
    
    # Route metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Daily Trips", int(route_data['daily_trips']))
    with col2:
        st.metric("Avg Distance (km)", f"{route_data['avg_trip_distance_km']:.2f}")
    with col3:
        st.metric("Elevation Gain (m)", int(route_data['elevation_gain_m']))
    with col4:
        st.metric("Equity Index (%)", int(route_data['low_income_area_percentage']))
    
    # TOPSIS scores
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Score (4C)", f"{score_4c:.4f}")
    with col2:
        st.metric("Rank (4C)", int(rank_4c))
    with col3:
        st.metric("Score (5C)", f"{score_5c:.4f}")
    with col4:
        st.metric("Rank (5C)", int(rank_5c))
    
    # GHG savings
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Daily GHG Savings (kg)", f"{route_data['ghg_savings_kg']:.2f}")
    with col2:
        st.metric("Annual GHG Savings (tonnes CO₂)", f"{route_data['ghg_savings_annual']:.2f}")
    
    # Route comparison
    st.subheader("🔄 Route Comparison")
    comparison_routes = st.multiselect(
        "Select routes to compare:",
        options=route_metrics['route_short_name'].values,
        default=[selected_route],
        format_func=lambda x: f"Route {x}",
        key="compare_routes"
    )
    
    if comparison_routes:
        comparison_data = route_metrics[route_metrics['route_short_name'].isin(comparison_routes)][
            ['route_short_name', 'daily_trips', 'avg_trip_distance_km', 'elevation_gain_m', 
             'low_income_area_percentage', 'ghg_savings_annual']
        ].copy()
        
        # Create comparison table
        st.subheader("Comparison Table")
        st.dataframe(comparison_data, use_container_width=True)
        
        # Create comparison visualization
        st.subheader("Metrics Comparison")
        
        # Normalize data for radar/parallel chart
        comparison_normalized = comparison_data.copy()
        comparison_normalized['daily_trips_norm'] = comparison_normalized['daily_trips'] / route_metrics['daily_trips'].max()
        comparison_normalized['distance_norm'] = 1 - (comparison_normalized['avg_trip_distance_km'] / route_metrics['avg_trip_distance_km'].max())
        comparison_normalized['elevation_norm'] = 1 - (comparison_normalized['elevation_gain_m'] / route_metrics['elevation_gain_m'].max())
        comparison_normalized['equity_norm'] = comparison_normalized['low_income_area_percentage'] / 100
        comparison_normalized['ghg_norm'] = comparison_normalized['ghg_savings_annual'] / route_metrics['ghg_savings_annual'].max()
        
        # Parallel categories chart
        fig_parallel = px.bar(
            comparison_normalized.melt(
                id_vars='route_short_name',
                value_vars=['daily_trips_norm', 'distance_norm', 'elevation_norm', 'equity_norm', 'ghg_norm'],
                var_name='Metric',
                value_name='Normalized Score'
            ),
            x='Metric',
            y='Normalized Score',
            color='route_short_name',
            barmode='group',
            title='Normalized Criteria Comparison',
            labels={'route_short_name': 'Route', 'Metric': 'Criteria'},
            height=400
        )
        fig_parallel.update_xaxes(ticktext=['Ridership', 'Distance', 'Elevation', 'Equity', 'GHG Savings'],
                                   tickvals=['daily_trips_norm', 'distance_norm', 'elevation_norm', 'equity_norm', 'ghg_norm'])
        st.plotly_chart(fig_parallel, use_container_width=True)

# Sidebar
st.sidebar.markdown("---")
st.sidebar.header("ℹ️ About This Dashboard")
st.sidebar.markdown("""
### TOPSIS Method
**TOPSIS** (Technique for Order of Preference by Similarity to Ideal Solution) is a multi-criteria 
decision-making method that ranks alternatives based on their distance from ideal and negative-ideal solutions.

### How It Works
1. **Normalize** the decision matrix
2. **Weight** the normalized values
3. **Find** ideal and negative-ideal solutions
4. **Calculate** distances to both solutions
5. **Compute** relative closeness scores (0-1)

### Criteria
- **Daily Ridership**: Higher = Better (30%)
- **Avg Distance**: Lower = Better (25%)
- **Elevation Gain**: Lower = Better (25%)
- **Equity Index**: Higher = Better (20%)
- **GHG Savings**: Higher = Better (20% in 5-criteria)  
""")
