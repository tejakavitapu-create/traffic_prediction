
import io
import base64
from pathlib import Path

from django.conf import settings
from django.shortcuts import render


# CSV file location
file_path = Path(settings.BASE_DIR) / 'media' / 'historical_traffic.csv'


def get_training_context(custom_input=None):

    # Load libraries only when prediction is requested
    import pandas as pd

    import matplotlib
    matplotlib.use('Agg')

    import matplotlib.pyplot as plt

    if not file_path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {file_path}"
        )

    df = pd.read_csv(file_path)

    if df.empty:
        raise ValueError("The traffic dataset is empty.")

    # ----------------------------------
    # TIME SERIES MODEL - ARIMA
    # ----------------------------------

    if 'datetime' in df.columns:

        from statsmodels.tsa.arima.model import ARIMA

        required_columns = ['datetime', 'route_id', 'traffic_level']

        for column in required_columns:
            if column not in df.columns:
                raise ValueError(f"Missing column: {column}")

        df['datetime'] = pd.to_datetime(
            df['datetime'], errors='coerce'
        )

        df = df.dropna(subset=['datetime'])

        df = df.sort_values('datetime')

        df = df[df['route_id'] == 'route_A']

        df = df[['datetime', 'traffic_level']].dropna()

        if len(df) < 10:
            raise ValueError(
                "Not enough traffic records for ARIMA prediction."
            )

        df.set_index('datetime', inplace=True)

        split_idx = int(len(df) * 0.8)

        train = df.iloc[:split_idx]
        test = df.iloc[split_idx:]

        if test.empty:
            raise ValueError("Not enough test data.")

        model = ARIMA(
            train['traffic_level'],
            order=(2, 1, 2)
        )

        model_fit = model.fit()

        predictions = model_fit.forecast(
            steps=len(test)
        )

        y_test = test['traffic_level']

        custom_prediction = None

        title1 = "Historical Traffic vs Predicted Traffic (ARIMA)"
        xlabel1 = "Time"
        ylabel1 = "Traffic Level"
        xlabel2 = "Predicted Traffic Level"

        is_time_series = True

    # ----------------------------------
    # RANDOM FOREST MODEL
    # ----------------------------------

    else:

        from sklearn.ensemble import RandomForestRegressor

        features = [
            'source_lat',
            'source_lng',
            'dest_lat',
            'dest_lng',
            'distance_km',
            'avg_speed_kmph',
            'eta_minutes'
        ]

        target = 'congestion_score'

        required_columns = features + [target]

        for column in required_columns:
            if column not in df.columns:
                raise ValueError(f"Missing column: {column}")

        df_clean = df[required_columns].dropna()

        if len(df_clean) < 5:
            raise ValueError(
                "Not enough records for Random Forest prediction."
            )

        X = df_clean[features]
        y = df_clean[target]

        split_idx = int(len(df_clean) * 0.8)

        X_train = X.iloc[:split_idx]
        X_test = X.iloc[split_idx:]

        y_train = y.iloc[:split_idx]
        y_test = y.iloc[split_idx:]

        if X_test.empty:
            raise ValueError("Not enough test data.")

        model = RandomForestRegressor(
            n_estimators=50,
            random_state=42,
            n_jobs=1
        )

        model.fit(X_train, y_train)

        predictions = pd.Series(
            model.predict(X_test),
            index=y_test.index
        )

        custom_prediction = None

        if custom_input:
            try:
                pred_df = pd.DataFrame(
                    [custom_input],
                    columns=features
                )

                custom_prediction = round(
                    float(model.predict(pred_df)[0]), 3
                )

            except Exception as e:
                custom_prediction = f"Error: {e}"

        title1 = "Actual vs Predicted Congestion Score (RF)"
        xlabel1 = "Test Samples"
        ylabel1 = "Congestion Score"
        xlabel2 = "Predicted Congestion Score"

        is_time_series = False

    # ----------------------------------
    # MODEL EVALUATION
    # ----------------------------------

    residuals = y_test - predictions

    mae = float(residuals.abs().mean())

    mse = float((residuals ** 2).mean())

    sse = float((residuals ** 2).sum())

    sst = float(
        ((y_test - y_test.mean()) ** 2).sum()
    )

    r2 = float(1 - (sse / sst)) if sst != 0 else 0.0

    # ----------------------------------
    # GRAPH 1: ACTUAL VS PREDICTED
    # ----------------------------------

    fig1, ax1 = plt.subplots(figsize=(10, 6))

    if is_time_series:

        ax1.plot(
            y_test.index,
            y_test.values,
            label='Historical Traffic'
        )

        ax1.plot(
            predictions.index,
            predictions.values,
            label='Predicted Traffic'
        )

    else:

        ax1.plot(
            range(len(y_test)),
            y_test.values,
            label='Actual'
        )

        ax1.plot(
            range(len(predictions)),
            predictions.values,
            label='Predicted'
        )

        if isinstance(custom_prediction, (int, float)):
            ax1.scatter(
                [len(predictions)],
                [custom_prediction],
                marker='*',
                s=200,
                label='Your Route Prediction'
            )

    ax1.set_title(title1)
    ax1.set_xlabel(xlabel1)
    ax1.set_ylabel(ylabel1)
    ax1.legend()

    fig1.tight_layout()

    buf1 = io.BytesIO()

    fig1.savefig(buf1, format='png')

    buf1.seek(0)

    graph1_b64 = base64.b64encode(
        buf1.read()
    ).decode('utf-8')

    plt.close(fig1)

    # ----------------------------------
    # GRAPH 2: RESIDUAL PLOT
    # ----------------------------------

    fig2, ax2 = plt.subplots(figsize=(10, 6))

    ax2.scatter(
        predictions.values,
        residuals.values
    )

    ax2.axhline(
        y=0,
        linestyle='--'
    )

    ax2.set_title("Residuals vs Predicted Values")
    ax2.set_xlabel(xlabel2)
    ax2.set_ylabel("Residuals")

    fig2.tight_layout()

    buf2 = io.BytesIO()

    fig2.savefig(buf2, format='png')

    buf2.seek(0)

    graph2_b64 = base64.b64encode(
        buf2.read()
    ).decode('utf-8')

    plt.close(fig2)

    return {
        'mae': mae,
        'mse': mse,
        'r2': r2,
        'graph1': graph1_b64,
        'graph2': graph2_b64,
        'custom_prediction': custom_prediction,
        'custom_input': custom_input
    }


# ----------------------------------
# TASK 2: CUSTOM PREDICTION
# ----------------------------------

def train_vehicles_model(request):

    try:

        custom_input = None

        if request.method == 'POST':

            try:

                custom_input = {
                    'source_lat': float(
                        request.POST.get('source_lat', 17.3850)
                    ),
                    'source_lng': float(
                        request.POST.get('source_lng', 78.4867)
                    ),
                    'dest_lat': float(
                        request.POST.get('dest_lat', 16.5062)
                    ),
                    'dest_lng': float(
                        request.POST.get('dest_lng', 80.6480)
                    ),
                    'distance_km': float(
                        request.POST.get('distance_km', 300)
                    ),
                    'avg_speed_kmph': float(
                        request.POST.get('avg_speed_kmph', 60)
                    ),
                    'eta_minutes': float(
                        request.POST.get('eta_minutes', 300)
                    )
                }

                request.session['last_prediction_inputs'] = custom_input

            except ValueError:
                raise ValueError("Please enter valid numeric values.")

        else:

            custom_input = request.session.get(
                'last_prediction_inputs'
            )

        context = get_training_context(custom_input)

        return render(
            request,
            'users/task2.html',
            context
        )

    except Exception as e:

        return render(
            request,
            'users/task2.html',
            {'error': str(e)}
        )


# ----------------------------------
# TASK 1: MODEL TRAINING
# ----------------------------------

def training(request):

    try:

        context = get_training_context()

        return render(
            request,
            'users/task1.html',
            context
        )

    except Exception as e:

        print(f"Error in training function: {e}")

        return render(
            request,
            'users/task1.html',
            {'error': str(e)}
        )
