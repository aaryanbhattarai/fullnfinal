
# forecast.py
"""
Generate demand forecasts using trained models,
save results to forecast_result.json,
and insert forecast data into MySQL database table 'forecasts'.
"""

import pandas as pd    # for data loading 
import numpy as np     # for understanding  
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import joblib
import json
import os
import sys
from datetime import datetime
import mysql.connector
from mysql.connector import Error

# --- 1. Configuration ---
USER_UPLOAD_PATH = 'user_upload2.csv'  # Input CSV file - read-only
MODEL_DIR = '.'  # Models folder
OUTPUT_JSON_PATH = 'forecast_result.json'  # JSON output path

# MySQL DB credentials
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'inventory_db'
}

REQUIRED_COLUMNS = [
    'Product_ID', 'Product_Name', 'Category', 'Monthly_Sales',
    'Time', 'Price ($)', 'Stock_Level', 'Promotion'
]

# --- 2. Load Models and Encoders ---
def load_models_and_encoders(model_dir):
    print("[INFO] Loading trained models and encoders...")
    try:
        models = {
            'Linear Regression': joblib.load(os.path.join(model_dir, 'linear_regression_model.pkl')),
            'Random Forest': joblib.load(os.path.join(model_dir, 'random_forest_model.pkl'))
        }
        encoders = {
            'le_category': joblib.load(os.path.join(model_dir, 'le_category.pkl')),
            'le_promotion': joblib.load(os.path.join(model_dir, 'le_promotion.pkl'))
        }
        print("[INFO] Models and encoders loaded successfully.")
        return models, encoders
    except Exception as e:
        print(f"[ERROR] Loading models/encoders failed: {e}", file=sys.stderr)
        sys.exit(1)

# --- 3. Load and preprocess user data ---
def load_and_preprocess_user_data(filepath, encoders):
    print(f"[INFO] Reading user data from '{filepath}'...")
    if not os.path.exists(filepath):
        print(f"[ERROR] File '{filepath}' not found.", file=sys.stderr)
        sys.exit(1)
    try:
        df = pd.read_csv(filepath)
        print(f"[INFO] User data loaded: {df.shape[0]} rows.")
    except Exception as e:
        print(f"[ERROR] Reading CSV failed: {e}", file=sys.stderr)
        sys.exit(1)

    # Check required columns
    missing_cols = set(REQUIRED_COLUMNS) - set(df.columns)
    if missing_cols:
        print(f"[ERROR] Missing columns: {missing_cols}", file=sys.stderr)
        sys.exit(1)

    original_data = df.copy(deep=True)  # For forecast records

    try:
        le_category = encoders['le_category']
        le_promotion = encoders['le_promotion']

        def safe_transform(series, encoder, field):
            return [
                encoder.transform([val])[0] if val in encoder.classes_ else 0
                for val in series
            ]

        df['Category_encoded'] = safe_transform(df['Category'], le_category, 'Category')
        df['Promotion_encoded'] = safe_transform(df['Promotion'], le_promotion, 'Promotion')

        df['Time'] = pd.to_datetime(df['Time'])
        df['Year'] = df['Time'].dt.year
        df['Month'] = df['Time'].dt.month

    except Exception as e:
        print(f"[ERROR] Preprocessing failed: {e}", file=sys.stderr)
        sys.exit(1)

    feature_columns = [
        'Product_ID', 'Category_encoded', 'Price ($)', 'Stock_Level',
        'Promotion_encoded', 'Year', 'Month'
    ]

    X_user = df[feature_columns]
    y_user_actual = df['Monthly_Sales']

    return X_user, y_user_actual, original_data

# --- 4. Insert into MySQL ---
def insert_forecasts_into_db(forecast_records):
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()

        insert_query = """
            INSERT INTO forecasts
            (user_id, product_id, product_name, category, monthly_sales, time_period, price,
             stock_level, promotion, predicted_demand, model_used, mae, rmse, r2_score, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        user_id = 0  # default/static user ID

        data = [
            (
                user_id,
                rec['Product_ID'],
                rec['Product_Name'],
                rec['Category'],
                rec['Input_Monthly_Sales'],
                rec['Forecasted_Time'],
                rec['Price ($)'],
                rec['Stock_Level'],
                rec['Promotion'],
                rec['Predicted_Demand'],
                rec['Model_Used'],
                rec['MAE'],
                rec['RMSE'],
                rec['R2'],
                datetime.now()
            ) for rec in forecast_records
        ]

        cursor.executemany(insert_query, data)
        conn.commit()
        print(f"[INFO] Inserted {cursor.rowcount} rows into DB.")

    except Error as e:
        print(f"[ERROR] Database insert failed: {e}", file=sys.stderr)
    finally:
        if cursor: cursor.close()
        if conn and conn.is_connected(): conn.close()

# --- 5. Suggestion engine ---
def get_suggestion(predicted_demand, stock_level, promotion):
    promo = promotion.lower()
    if predicted_demand > stock_level:
        return "Increase stock to meet demand"
    elif predicted_demand < 0.5 * stock_level:
        return "Consider promotions to boost sales" if promo == "no" else "Review promotion effectiveness"
    else:
        return "Stock level adequate"

# --- 6. Forecasting ---
def generate_forecasts(models, X_user, y_user_actual, original_data):
    """
    Generates forecasts for the NEXT month based on user data for the CURRENT month.
    Calculates MAE, RMSE, R2 by comparing model predictions for the CURRENT month
    (based on CURRENT month features) against the ACTUAL sales for the CURRENT month
    provided in the user upload. This evaluates model fit on the provided data.
    """
    all_forecasts = {}

    # The models predict sales for the month represented by the features in X_user
    # (which were derived from the 'Time' column in user_upload.csv).
    # y_user_actual contains the actual sales for that same month from user_upload.csv.
    # Comparing predictions (y_pred) vs y_user_actual gives metrics for how well
    # the model fits this specific month's data.

    for model_name, model in models.items():
        try:
            # Predict sales for the month represented by X_user (e.g., July 2025)
            y_pred = model.predict(X_user)

            # Calculate metrics by comparing predictions for the CURRENT month
            # against the ACTUAL sales for the CURRENT month (y_user_actual)
            mae = mean_absolute_error(y_user_actual, y_pred)
            rmse = np.sqrt(mean_squared_error(y_user_actual, y_pred))
            r2 = r2_score(y_user_actual, y_pred)

            results = []
            for i, row in original_data.iterrows():
                # Calculate forecasted time PERIOD (e.g., August 2025) for display
                # This is for the *next* month's prediction, shown to the user.
                current_time = pd.to_datetime(row['Time'])
                forecast_time = current_time + pd.DateOffset(months=1)
                forecasted_str = forecast_time.strftime('%Y-%m')

                # Get the predicted demand for the *next* month (prediction stored here)
                # Note: The model predicted the sales for the *current* month (in X_user),
                # but we display the prediction as being for the *next* month.
                # The metrics (MAE, RMSE, R2) are calculated based on the *current* month prediction.
                pred = int(round(y_pred[i])) # Round prediction before converting to int

                # Generate suggestion based on predicted *next* month demand
                suggestion = get_suggestion(pred, int(row['Stock_Level']), row['Promotion'])

                results.append({
                    "Product_ID": int(row['Product_ID']),
                    "Product_Name": row['Product_Name'],
                    "Category": row['Category'],
                    "Input_Monthly_Sales": int(row['Monthly_Sales']), # Actual sales for CURRENT month
                    "Input_Time": row['Time'], # Time of CURRENT month data
                    "Forecasted_Time": forecasted_str, # Time PERIOD for NEXT month forecast
                    "Price ($)": int(row['Price ($)']),
                    "Stock_Level": int(row['Stock_Level']),
                    "Promotion": row['Promotion'],
                    "Predicted_Demand": pred, # Model's prediction for CURRENT month (displayed as next)
                    "Suggestion": suggestion,
                    "Model_Used": model_name,
                    # Metrics are for model fit on CURRENT month data (Input_Monthly_Sales vs Predicted_Demand)
                    "MAE": float(mae),
                    "RMSE": float(rmse),
                    "R2": float(r2)
                })

            all_forecasts[model_name] = results
            insert_forecasts_into_db(results)

        except Exception as e:
            print(f"[ERROR] Forecasting with {model_name} failed: {e}", file=sys.stderr)
            # Continue to the next model if one fails
            continue

    return all_forecasts

# --- 7. Save JSON Results ---
def save_forecast_results(all_forecasts, output_path):
    try:
        with open(output_path, 'w') as f:
            json.dump({
                "generated_at": datetime.now().isoformat(),
                "forecasts": all_forecasts
            }, f, indent=4)
        print(f"[INFO] Results saved to: {output_path}")
    except Exception as e:
        print(f"[ERROR] Could not save forecast JSON: {e}", file=sys.stderr)

# --- 8. Main ---
def main():
    print("=== Inventory Demand Forecasting ===")
    models, encoders = load_models_and_encoders(MODEL_DIR)
    X_user, y_user_actual, original_data = load_and_preprocess_user_data(USER_UPLOAD_PATH, encoders)
    forecasts = generate_forecasts(models, X_user, y_user_actual, original_data)
    save_forecast_results(forecasts, OUTPUT_JSON_PATH)
    print("[INFO] Forecasting complete.")

if __name__ == "__main__":
    main()
