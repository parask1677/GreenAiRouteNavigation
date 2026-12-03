# src/evaluate.py

from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import numpy as np


# ---------------- EVALUATE MODEL ----------------

def evaluate_model(model, X_test, y_test):
    """
    Calculate regression metrics for a model
    """

    # Predictions
    y_pred = model.predict(X_test)

    # Metrics
    mae = mean_absolute_error(y_test, y_pred)
    mse = mean_squared_error(y_test, y_pred)
    rmse = np.sqrt(mse)
    r2 = r2_score(y_test, y_pred)

    return {
        "MAE": mae,
        "MSE": mse,
        "RMSE": rmse,
        "R2": r2
    }


# ---------------- PRINT METRICS ----------------

def print_metrics(model_name, metrics):
    """
    Print formatted results
    """

    print(f"--- {model_name} ---")
    print(f"MAE : {metrics['MAE']:.4f}")
    print(f"MSE : {metrics['MSE']:.4f}")
    print(f"RMSE: {metrics['RMSE']:.4f}")
    print(f"R2  : {metrics['R2']:.4f}")
    print("-" * 40)