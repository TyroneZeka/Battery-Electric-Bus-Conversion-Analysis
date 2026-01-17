import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from math import radians, cos, sin, asin, sqrt
import os

# Set page config
st.set_page_config(page_title="BEB Conversion Analysis Dashboard", layout="wide", initial_sidebar_state="expanded")

# Custom styling
st.markdown("""
    <style>
    .main { padding-top: 0rem; }
    .metric-card { background-color: #f0f2f6; padding: 20px; border-radius: 10px; }
    </style>
    """, unsafe_allow_html=True)

# Title and description
st.title("🚌 Battery-Electric Bus (BEB) Conversion Priority Dashboard")
st.markdown("""
This interactive dashboard helps evaluate and prioritize bus routes for battery-electric conversion 
using TOPSIS (Technique for Order of Preference by Similarity to Ideal Solution) multi-criteria decision making.
""")

# Load data (cached for efficiency)
@st.cache_data
def load_gtfs_data():
    gtfs_path = r"C:\Users\mufas\Desktop\Battery Health Forecasting\PhD Application\output_dir\gtfs_stm"
    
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

# Sidebar controls
st.sidebar.header("⚙️ Configuration")

tab1, tab2, tab3 = st.tabs(["4-Criteria Analysis", "5-Criteria Analysis (with GHG)", "Route Details"])

with tab1:
    st.header("4-Criteria TOPSIS Analysis")
    
    # Weight sliders
    st.subheader("📊 Adjust Criteria Weights")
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
    
    # Visualization
    st.subheader("📈 Visualization")
    
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    
    # Scatter plot
    ax1 = axes[0, 0]
    scatter = ax1.scatter(route_metrics['daily_trips'], 
                          results_df_sorted.set_index('route_id').loc[route_metrics['route_id'], 'TOPSIS_Score'].values,
                          s=route_metrics['avg_trip_distance_km'] * 3,
                          c=route_metrics['low_income_area_percentage'],
                          cmap='RdYlGn', alpha=0.6, edgecolors='black', linewidth=0.5)
    ax1.set_xlabel('Daily Ridership (trips/day)', fontweight='bold')
    ax1.set_ylabel('TOPSIS Score', fontweight='bold')
    ax1.set_title('Route Priority Analysis\n(Size = Trip Distance, Color = Equity Index)', fontweight='bold')
    ax1.grid(True, alpha=0.3)
    plt.colorbar(scatter, ax=ax1, label='Equity Index (%)')
    
    # Top 15 routes
    ax2 = axes[0, 1]
    top_15 = results_df_sorted.head(15)
    colors_grad = plt.cm.RdYlGn(top_15['TOPSIS_Score'] / top_15['TOPSIS_Score'].max())
    ax2.barh(range(len(top_15)), top_15['TOPSIS_Score'], color=colors_grad, edgecolor='black', linewidth=1)
    ax2.set_yticks(range(len(top_15)))
    ax2.set_yticklabels([f"Rte {row['route_short_name']}" for _, row in top_15.iterrows()], fontsize=9)
    ax2.set_xlabel('TOPSIS Score', fontweight='bold')
    ax2.set_title('Top 15 Priority Routes', fontweight='bold')
    ax2.invert_yaxis()
    ax2.grid(axis='x', alpha=0.3)
    
    # Score distribution
    ax3 = axes[1, 0]
    ax3.hist(results_df_sorted['TOPSIS_Score'], bins=20, color='steelblue', alpha=0.7, edgecolor='black')
    ax3.axvline(results_df_sorted['TOPSIS_Score'].mean(), color='red', linestyle='--', linewidth=2, label='Mean')
    ax3.set_xlabel('TOPSIS Score', fontweight='bold')
    ax3.set_ylabel('Frequency', fontweight='bold')
    ax3.set_title('Score Distribution', fontweight='bold')
    ax3.legend()
    ax3.grid(axis='y', alpha=0.3)
    
    # Tier distribution
    top_tier_threshold = results_df_sorted['TOPSIS_Score'].mean() + 0.5 * results_df_sorted['TOPSIS_Score'].std()
    middle_tier_threshold = results_df_sorted['TOPSIS_Score'].mean() - 0.5 * results_df_sorted['TOPSIS_Score'].std()
    
    top_tier = len(results_df_sorted[results_df_sorted['TOPSIS_Score'] >= top_tier_threshold])
    middle_tier = len(results_df_sorted[(results_df_sorted['TOPSIS_Score'] < top_tier_threshold) & 
                                         (results_df_sorted['TOPSIS_Score'] >= middle_tier_threshold)])
    lower_tier = len(results_df_sorted[results_df_sorted['TOPSIS_Score'] < middle_tier_threshold])
    
    ax4 = axes[1, 1]
    tiers = ['Top Tier', 'Middle Tier', 'Lower Tier']
    counts = [top_tier, middle_tier, lower_tier]
    colors_tier = ['#2ecc71', '#f39c12', '#e74c3c']
    ax4.bar(tiers, counts, color=colors_tier, alpha=0.7, edgecolor='black', linewidth=2)
    ax4.set_ylabel('Number of Routes', fontweight='bold')
    ax4.set_title('Route Distribution by Priority Tier', fontweight='bold')
    ax4.grid(axis='y', alpha=0.3)
    
    for i, count in enumerate(counts):
        ax4.text(i, count + 0.5, str(count), ha='center', va='bottom', fontweight='bold', fontsize=12)
    
    plt.tight_layout()
    st.pyplot(fig)
    
    # Ranking table
    st.subheader("📋 Route Rankings")
    display_df = results_df_sorted[['Rank', 'route_short_name', 'route_long_name', 'TOPSIS_Score']].copy()
    display_df.columns = ['Rank', 'Route', 'Route Name', 'Score']
    display_df['Score'] = display_df['Score'].apply(lambda x: f"{x:.4f}")
    
    st.dataframe(display_df, use_container_width=True, height=400)

with tab2:
    st.header("5-Criteria TOPSIS Analysis (Including GHG Savings)")
    
    # Weight sliders
    st.subheader("📊 Adjust Criteria Weights")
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
    
    # Visualization
    st.subheader("📈 Visualization")
    
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    
    # Scatter plot
    ax1 = axes[0, 0]
    scatter = ax1.scatter(route_metrics['daily_trips'], 
                          results_df_5_sorted.set_index('route_id').loc[route_metrics['route_id'], 'TOPSIS_Score'].values,
                          s=route_metrics['ghg_savings_annual'] / 2,
                          c=route_metrics['low_income_area_percentage'],
                          cmap='Greens', alpha=0.6, edgecolors='darkgreen', linewidth=0.5)
    ax1.set_xlabel('Daily Ridership (trips/day)', fontweight='bold')
    ax1.set_ylabel('TOPSIS Score', fontweight='bold')
    ax1.set_title('Route Priority (5 Criteria)\n(Size = GHG Savings, Color = Equity Index)', fontweight='bold')
    ax1.grid(True, alpha=0.3)
    plt.colorbar(scatter, ax=ax1, label='Equity Index (%)')
    
    # Top 15 routes
    ax2 = axes[0, 1]
    top_15_5 = results_df_5_sorted.head(15)
    colors_grad = plt.cm.RdYlGn(top_15_5['TOPSIS_Score'] / top_15_5['TOPSIS_Score'].max())
    ax2.barh(range(len(top_15_5)), top_15_5['TOPSIS_Score'], color=colors_grad, edgecolor='black', linewidth=1)
    ax2.set_yticks(range(len(top_15_5)))
    ax2.set_yticklabels([f"Rte {row['route_short_name']}" for _, row in top_15_5.iterrows()], fontsize=9)
    ax2.set_xlabel('TOPSIS Score', fontweight='bold')
    ax2.set_title('Top 15 Priority Routes (5 Criteria)', fontweight='bold')
    ax2.invert_yaxis()
    ax2.grid(axis='x', alpha=0.3)
    
    # GHG savings by route
    ax3 = axes[1, 0]
    ghg_sorted = route_metrics.nlargest(20, 'ghg_savings_annual')
    colors_ghg = plt.cm.Greens(ghg_sorted['ghg_savings_annual'] / ghg_sorted['ghg_savings_annual'].max())
    ax3.barh(ghg_sorted['route_short_name'], ghg_sorted['ghg_savings_annual'], 
             color=colors_ghg, edgecolor='darkgreen', linewidth=1)
    ax3.set_xlabel('Annual GHG Savings (tonnes CO₂/year)', fontweight='bold')
    ax3.set_title('Top 20 Routes by GHG Savings Potential', fontweight='bold')
    ax3.grid(axis='x', alpha=0.3)
    
    # Score comparison
    ax4 = axes[1, 1]
    comparison_sample = results_df_sorted.head(10)
    comparison_sample['Score_5C'] = comparison_sample['route_id'].map(
        results_df_5_sorted.set_index('route_id')['TOPSIS_Score']
    )
    x_pos = np.arange(len(comparison_sample))
    width = 0.35
    ax4.bar(x_pos - width/2, comparison_sample['TOPSIS_Score'], width, label='4 Criteria', alpha=0.8, color='steelblue')
    ax4.bar(x_pos + width/2, comparison_sample['Score_5C'], width, label='5 Criteria (+ GHG)', alpha=0.8, color='coral')
    ax4.set_xlabel('Route', fontweight='bold')
    ax4.set_ylabel('TOPSIS Score', fontweight='bold')
    ax4.set_title('Score Comparison: Top 10 Routes', fontweight='bold')
    ax4.set_xticks(x_pos)
    ax4.set_xticklabels([f"Rte {r}" for r in comparison_sample['route_short_name']], fontsize=9)
    ax4.legend()
    ax4.grid(axis='y', alpha=0.3)
    
    plt.tight_layout()
    st.pyplot(fig)
    
    # Ranking table
    st.subheader("📋 Route Rankings (5 Criteria)")
    display_df_5 = results_df_5_sorted[['Rank', 'route_short_name', 'route_long_name', 'TOPSIS_Score']].copy()
    display_df_5.columns = ['Rank', 'Route', 'Route Name', 'Score']
    display_df_5['Score'] = display_df_5['Score'].apply(lambda x: f"{x:.4f}")
    
    st.dataframe(display_df_5, use_container_width=True, height=400)

with tab3:
    st.header("📍 Route Details")
    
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
        st.metric("TOPSIS Score (4C)", f"{score_4c:.4f}")
    with col2:
        st.metric("Rank (4C)", int(rank_4c))
    with col3:
        st.metric("TOPSIS Score (5C)", f"{score_5c:.4f}")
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
        format_func=lambda x: f"Route {x}"
    )
    
    if comparison_routes:
        comparison_data = route_metrics[route_metrics['route_short_name'].isin(comparison_routes)][
            ['route_short_name', 'daily_trips', 'avg_trip_distance_km', 'elevation_gain_m', 
             'low_income_area_percentage', 'ghg_savings_annual']
        ].copy()
        comparison_data.columns = ['Route', 'Daily Trips', 'Avg Distance (km)', 'Elevation (m)', 
                                    'Equity (%)', 'Annual GHG (tonnes)']
        st.dataframe(comparison_data, use_container_width=True)
        
        # Radar chart for comparison
        if len(comparison_routes) <= 3:
            from math import pi
            
            fig, axes = plt.subplots(1, len(comparison_routes), figsize=(6*len(comparison_routes), 5), 
                                     subplot_kw=dict(projection='polar'))
            if len(comparison_routes) == 1:
                axes = [axes]
            
            for idx, route in enumerate(comparison_routes):
                route_data = route_metrics[route_metrics['route_short_name'] == route].iloc[0]
                
                # Normalize metrics to 0-1 scale
                categories = ['Ridership', 'Distance', 'Elevation', 'Equity', 'GHG']
                values = [
                    route_data['daily_trips'] / route_metrics['daily_trips'].max(),
                    1 - (route_data['avg_trip_distance_km'] / route_metrics['avg_trip_distance_km'].max()),
                    1 - (route_data['elevation_gain_m'] / route_metrics['elevation_gain_m'].max()),
                    route_data['low_income_area_percentage'] / 100,
                    route_data['ghg_savings_annual'] / route_metrics['ghg_savings_annual'].max()
                ]
                values += values[:1]
                
                angles = [n / float(len(categories)) * 2 * pi for n in range(len(categories))]
                angles += angles[:1]
                
                axes[idx].plot(angles, values, 'o-', linewidth=2)
                axes[idx].fill(angles, values, alpha=0.25)
                axes[idx].set_xticks(angles[:-1])
                axes[idx].set_xticklabels(categories, size=9)
                axes[idx].set_ylim(0, 1)
                axes[idx].set_title(f"Route {route}", fontweight='bold', pad=20)
                axes[idx].grid(True)
            
            plt.tight_layout()
            st.pyplot(fig)

st.sidebar.markdown("---")
st.sidebar.markdown("""
### 📖 About TOPSIS
**TOPSIS** (Technique for Order of Preference by Similarity to Ideal Solution) is a multi-criteria 
decision-making method that ranks alternatives based on their distance from ideal and negative-ideal solutions.

### 🎯 Key Features
- **Interactive Weight Adjustment**: Modify criteria weights to see real-time ranking changes
- **4-Criteria & 5-Criteria Analysis**: Compare analyses with/without GHG savings
- **Route Comparison**: Compare multiple routes side-by-side
- **Radar Charts**: Visualize route performance across all criteria

### 📊 Criteria Explanation
- **Daily Ridership**: Higher priority for busy routes (higher is better)
- **Avg Distance**: Shorter routes easier to electrify (lower is better)
- **Elevation Gain**: Lower topography requires less energy (lower is better)
- **Equity Index**: Routes serving low-income areas receive priority (higher is better)
- **GHG Savings**: Annual CO₂ reduction potential (higher is better)
""")
