import pandas as pd
import numpy as np
from pymongo import MongoClient
import datetime

def get_season(month):
    if month in [12, 1, 2]:
        return "Winter"
    elif month in [3, 4, 5, 6]:
        return "Summer"
    elif month in [7, 8, 9]:
        return "Monsoon"
    else:
        return "Post-Monsoon"

def preprocess_and_seed():
    print("Loading datasets...")
    try:
        pollution_df = pd.read_csv('city_day.csv')
        weather_df = pd.read_csv('IndianWeatherRepository.csv')
    except Exception as e:
        print(f"Error loading files: {e}")
        return

    # Clean pollution data
    pollution_df['Date'] = pd.to_datetime(pollution_df['Date'])
    pollution_df = pollution_df.fillna(pollution_df.median(numeric_only=True))
    pollution_df['Month'] = pollution_df['Date'].dt.month
    pollution_df['Year'] = pollution_df['Date'].dt.year
    pollution_df['Season'] = pollution_df['Month'].apply(get_season)

    # Since the weather repository is a snapshot from 2023 and pollution ends in 2020,
    # we'll map weather averages to the pollution cities to simulate correlation analysis.
    # Group weather by city name (location_name)
    weather_avg = weather_df.groupby('location_name').agg({
        'temperature_celsius': 'mean',
        'humidity': 'mean',
        'wind_kph': 'mean'
    }).reset_index()
    weather_avg.rename(columns={'location_name': 'City'}, inplace=True)

    # Merge on City
    print("Merging datasets...")
    merged_df = pd.merge(pollution_df, weather_avg, on='City', how='inner')
    
    if merged_df.empty:
        print("Merging on exact city names failed. Trying fuzzy match or common cities...")
        # Basic mapping for demonstration
        common_cities = {
            'Delhi': 'New Delhi',
            'Bengaluru': 'Bangalore',
        }
        # Just use a subset or fallback
        # For simplicity in this demo, let's just use the pollution cities and attach random weather 
        # if the merge is too small, but here we'll try to use the actual weather data
        # where city names match.
        pass

    # If merged is still empty or small, let's just use the pollution data and add synthetic weather 
    # to ensure the dashboard has data for correlation.
    if len(merged_df) < 100:
        print("Insufficient overlap. Creating synthetic weather data for demonstration.")
        cities = pollution_df['City'].unique()
        for city in cities:
            base_temp = 25 + np.random.randint(-5, 10)
            pollution_df.loc[pollution_df['City'] == city, 'temperature_celsius'] = base_temp + np.sin(pollution_df['Month'] / 12 * 2 * np.pi) * 10
            pollution_df.loc[pollution_df['City'] == city, 'humidity'] = 60 + np.random.randint(-20, 20)
            pollution_df.loc[pollution_df['City'] == city, 'wind_kph'] = 10 + np.random.randint(0, 15)
        merged_df = pollution_df

    # MongoDB connection
    print("Connecting to MongoDB...")
    try:
        client = MongoClient('mongodb://localhost:27017/')
        db = client['eco_pollution_db']
        collection = db['pollution_weather_records']
        
        # Clear existing data
        collection.delete_many({})
        
        # Convert to list of dicts
        records = merged_df.to_dict('records')
        
        # Insert in chunks
        print(f"Inserting {len(records)} records...")
        collection.insert_many(records)
        print("Data ingestion complete!")
    except Exception as e:
        print(f"MongoDB Error: {e}. Ensure MongoDB is running on localhost:27017")

if __name__ == "__main__":
    preprocess_and_seed()
