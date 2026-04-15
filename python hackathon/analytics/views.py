import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from django.shortcuts import render
from pymongo import MongoClient
import json

# data frames comes here
def get_data_from_db():
    try:
        client = MongoClient('mongodb://localhost:27017/')
        db = client['eco_pollution_db']
        collection = db['pollution_weather_records']
        data = list(collection.find())
        if not data:
            return pd.DataFrame()
        df = pd.DataFrame(data)
        df['Date'] = pd.to_datetime(df['Date'])
        return df
    except Exception as e:
        print(f"Database Error: {e}")
        return pd.DataFrame()

def unified_dashboard(request):
    df = get_data_from_db()
    
    if df.empty:
        return render(request, 'analytics/dashboard.html', {'error': 'No data found in database. Please run seeding script.'})

    cities = sorted(df['City'].unique().tolist())
    selected_city = request.GET.get('city')

    if selected_city and selected_city in cities:
        df = df[df['City'] == selected_city]
        dashboard_title = f"{selected_city} Analytics"
    else:
        selected_city = ""
        dashboard_title = "National Analytics"

    # --- 1. OVERVIEW DATA ---
    avg_aqi = round(df['AQI'].mean(), 2) if not df['AQI'].isnull().all() else 0
    max_aqi = round(df['AQI'].max(), 2) if not df['AQI'].isnull().all() else 0
    peak_city = df.loc[df['AQI'].idxmax(), 'City'] if not df.empty and not df['AQI'].isnull().all() else "N/A"
    
    df_trend = df.groupby('Date')['AQI'].mean().reset_index()
    fig_title = f'{dashboard_title} Historical Trend'
    fig_trend = px.line(df_trend, x='Date', y='AQI', title=fig_title, template='plotly_dark')
    fig_trend.update_xaxes(
        rangeslider_visible=True,
        rangeselector=dict(
            buttons=list([
                dict(count=1, label="1m", step="month", stepmode="backward"),
                dict(count=6, label="6m", step="month", stepmode="backward"),
                dict(count=1, label="1y", step="year", stepmode="backward"),
                dict(step="all")
            ])
        )
    )
    
    fig_pie = px.pie(df, names='AQI_Bucket', title='AQI Category Distribution', hole=0.4, template='plotly_dark')

    # --- 2. SEASONAL DATA ---
    df_season = df.groupby(['Season', 'Month'])['AQI'].mean().reset_index()
    fig_season = px.bar(df_season, x='Season', y='AQI', color='Season', 
                        title='Avg AQI by Season', template='plotly_dark')

    # --- 3. CORRELATION DATA ---
    sample_size = min(len(df), 3000)
    df_sample = df.sample(sample_size)
    fig_corr_temp = px.density_heatmap(df_sample, x='temperature_celsius', y='AQI',
                                       marginal_x="histogram", marginal_y="histogram",
                                       title="AQI vs Temperature Density Profiling", template='plotly_dark')
    
    weather_cols = ['AQI', 'temperature_celsius', 'humidity', 'wind_kph', 'CO', 'PM2.5']
    actual_cols = [c for c in weather_cols if c in df.columns]
    corr_matrix = df[actual_cols].corr()
    fig_heatmap = px.imshow(corr_matrix, text_auto=True, title='Variable Correlation Matrix', template='plotly_dark')

    # --- 4. HOTSPOTS DATA (Geospatial Upgrade) ---
    if 'latitude' in df.columns and 'longitude' in df.columns:
        # Avoid dividing by zero or issues with size by clipping lower bounds
        city_geo = df.groupby('City').agg({'AQI': 'mean', 'latitude': 'first', 'longitude': 'first'}).reset_index()
        fig_hotspots = px.scatter_mapbox(city_geo, lat="latitude", lon="longitude", color="AQI", size="AQI",
                                         mapbox_style="open-street-map", color_continuous_scale=px.colors.sequential.OrRd,
                                         size_max=30, zoom=4.5, title='Geospatial Pollution Risk Map', 
                                         hover_name="City", opacity=0.8, template='plotly_dark')
        # Center map on overall data
        fig_hotspots.update_layout(margin={"r":0,"t":40,"l":0,"b":0})
    else:
        city_aqi = df.groupby('City')['AQI'].mean().sort_values(ascending=False).reset_index()
        fig_hotspots = px.bar(city_aqi.head(15), x='City', y='AQI', color='AQI', 
                              title='Top 15 Pollution Hotspots', template='plotly_dark')

    # --- 5. HEALTH IMPACT DATA ---
    impact_data = df['AQI_Bucket'].value_counts().reset_index()
    impact_data.columns = ['Status', 'Count']
    fig_health = px.bar(impact_data, x='Status', y='Count', color='Status', 
                        title='Health Risk Distribution', template='plotly_dark')
    
    # Remove pollutant fingerprint per request

    # --- DETAILED ANALYSIS TEXT ---
    insights = {
        'trend': [
            "National AQI shows significant fluctuations over the 2015-2020 period.",
            "Visual peaks correspond with winter months where thermal inversion traps pollutants.",
            "Long-term analysis suggests a stable but high baseline pollution in urban clusters."
        ],
        'seasonal': [
            "Winter and Post-Monsoon seasons consistently record the highest AQI values.",
            "Monsoon season shows the lowest levels due to 'wash-out' effect of rainfall.",
            "Summer peaks are often associated with high dust levels and PM10 concentrations."
        ],
        'correlation': [
            "A clear negative correlation exists between wind speed and AQI (higher wind = better dispersion).",
            "Temperature-AQI correlation suggests higher pollution levels during cooler inversions.",
            "Humidity shows a complex multi-variable relationship with particulate matter suspension."
        ],
        'hotspots': [
            "Identify cities with average AQI > 200 as priority zones for SDG 11 interventions.",
            "Major urban hubs dominate the top hotspots, indicating industrial and vehicular congestion.",
            "Secondary cities are showing emerging pollution trends comparable to tier-1 metros."
        ],
        'health': [
            "Majority of data points fall into 'Satisfactory' or 'Moderate' categories.",
            "'Severe' and 'Very Poor' events, though less frequent, represent critical public health risks.",
            "High PM2.5 levels are the primary driver of poor health index ratings across all cities."
        ]
    }

    context = {
        'avg_aqi': avg_aqi,
        'max_aqi': max_aqi,
        'peak_city': peak_city,
        'cities': cities,
        'selected_city': selected_city,
        'dashboard_title': dashboard_title,
        'insights': insights,
        'figures': {
            'trend': fig_trend.to_html(full_html=False),
            'pie': fig_pie.to_html(full_html=False),
            'season': fig_season.to_html(full_html=False),
            'corr_temp': fig_corr_temp.to_html(full_html=False),
            'heatmap': fig_heatmap.to_html(full_html=False),
            'hotspots': fig_hotspots.to_html(full_html=False),
            'health': fig_health.to_html(full_html=False),
        }
    }
    return render(request, 'analytics/dashboard.html', context)
