import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta

def generate_historical_traffic():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    target_file = os.path.join(base_dir, 'media', 'historical_traffic.csv')

    # Ensure media directory exists
    os.makedirs(os.path.join(base_dir, 'media'), exist_ok=True)

    route_ids = ['route_A', 'route_B', 'route_C', 'route_D', 'route_E']
    
    # 60 days of data, hourly
    start_time = datetime(2026, 2, 1)
    end_time = datetime(2026, 4, 15)
    
    current_time = start_time
    data = []

    while current_time <= end_time:
        for route in route_ids:
            # Base traffic cycle
            hour = current_time.hour
            weekday = current_time.weekday()
            
            # Simple rush hour logic
            base = 30
            if weekday < 5: # Mon-Fri
                if 7 <= hour <= 10:
                    base = 80
                elif 17 <= hour <= 20:
                    base = 85
                elif 10 < hour < 17:
                    base = 50
                else:
                    base = 20
            else: # Weekend
                if 10 <= hour <= 22:
                    base = 60
                else:
                    base = 20

            # Add some noise and route variation
            route_noise = (len(route) * 5) % 15 - 7
            random_noise = np.random.normal(0, 10)
            
            traffic_level = base + route_noise + random_noise
            traffic_level = max(0, min(100, traffic_level)) # clip between 0-100

            data.append({
                'datetime': current_time.strftime("%Y-%m-%d %H:00:00"),
                'route_id': route,
                'traffic_level': round(traffic_level, 2)
            })

        current_time += timedelta(hours=1)

    df = pd.DataFrame(data)
    df.to_csv(target_file, index=False)
    print(f"Dataset generated at: {target_file}")

if __name__ == "__main__":
    generate_historical_traffic()
