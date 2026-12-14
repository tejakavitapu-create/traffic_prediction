import os
import pandas as pd
import joblib
from django.conf import settings
from datetime import datetime, timedelta
import warnings

# Suppress statsmodels warnings
warnings.filterwarnings("ignore")

try:
    from statsmodels.tsa.arima.model import ARIMA
except ImportError:
    pass

def get_dataset_path():
    return os.path.join(settings.BASE_DIR, 'media', 'historical_traffic.csv')

def get_model_path(route_id):
    return os.path.join(settings.BASE_DIR, 'media', f'arima_model_{route_id}.joblib')

def get_route_id_for_coords(start_lat, start_lon, end_lat, end_lon):
    """
    Map arbitrary route coordinates to one of our simulated historical routes.
    This allows us to provide consistent forecasting for the same mapped paths.
    Returns: 'route_A', 'route_B', 'route_C', 'route_D', or 'route_E'
    """
    try:
        combined_seed = int((abs(start_lat) + abs(start_lon) + abs(end_lat) + abs(end_lon)) * 10000)
    except:
        combined_seed = 0
    route_index = combined_seed % 5
    return f'route_{chr(65 + route_index)}'

def train_or_load_arima(route_id):
    """
    Loads an existing ARIMA model for the route_id if it exists.
    Otherwise, filters the dataset for the route_id, trains the model, and saves it.
    Returns the fitted model.
    """
    model_path = get_model_path(route_id)
    if os.path.exists(model_path):
        return joblib.load(model_path)
    
    csv_path = get_dataset_path()
    if not os.path.exists(csv_path):
        return None
        
    df = pd.read_csv(csv_path)
    # Filter by route
    df_route = df[df['route_id'] == route_id].copy()
    if df_route.empty:
        return None
        
    # Preprocess datetime
    df_route['datetime'] = pd.to_datetime(df_route['datetime'])
    df_route = df_route.sort_values('datetime')
    df_route.set_index('datetime', inplace=True)
    
    # We use an hourly frequency. Fill missing values just in case
    # Provide explicit frequency to avoid warnings if possible
    series = df_route['traffic_level'].asfreq('H', method='pad')
    
    # Train ARIMA model
    # (2, 1, 2) is a decent generic parameter set for continuous cyclic data
    model = ARIMA(series, order=(2, 1, 2))
    fitted_model = model.fit()
    
    # Save for future use
    joblib.dump(fitted_model, model_path)
    
    return fitted_model

def predict_future_traffic(route_id, target_datetime_str):
    """
    Predicts the traffic level for a specific future datetime.
    target_datetime_str format: "YYYY-MM-DD HH:MM"
    """
    try:
        target_dt = pd.to_datetime(target_datetime_str)
        # Round the target datetime to the nearest hour for forecasting
        target_dt = target_dt.round('H')
        
        # We need the last timestamp of training data to offset our forecast steps
        csv_path = get_dataset_path()
        df = pd.read_csv(csv_path)
        df['datetime'] = pd.to_datetime(df['datetime'])
        last_dt = df[df['route_id'] == route_id]['datetime'].max()
        
        if pd.isna(last_dt):
            return {"level": 50, "category": "Medium", "message": "No historical data to predict."}
            
        model = train_or_load_arima(route_id)
        if not model:
            return {"level": 50, "category": "Medium", "message": "Failed to load forecast model."}
        
        # Calculate steps into the future
        hours_diff = int((target_dt - last_dt).total_seconds() / 3600)
        
        if hours_diff <= 0:
            # It's in the past or exactly at the last point, look it up or just forecast 1 step
            hours_diff = 1
            
        forecast = model.forecast(steps=hours_diff)
        predicted_value = forecast.iloc[-1]
        
        # Clip value to 0-100 logically
        predicted_value = max(0, min(100, float(predicted_value)))
        
        if predicted_value <= 40:
            category = "Low"
            message = "Low traffic expected. Great time to travel!"
            color = "#22c55e" # green
        elif predicted_value <= 75:
            category = "Medium"
            message = "Moderate traffic expected. Some delays possible."
            color = "#f59e0b" # yellow/orange
        else:
            category = "High"
            message = "High traffic expected! Consider an alternate route."
            color = "#ef4444" # red
            
        return {
            "level": round(predicted_value, 2),
            "category": category,
            "message": message,
            "color": color
        }
        
    except Exception as e:
        print(f"ARIMA prediction error: {e}")
        return {"level": 50, "category": "Medium", "message": "Unable to forecast at this time.", "color": "#f59e0b"}
