# src/train_mlp.py

import joblib
from sklearn.neural_network import MLPRegressor

from src.preprocessing import get_processed_data
from src.evaluate import evaluate_model, print_metrics


# Load data
X_train, X_test, y_train, y_test = get_processed_data()

# Model
model = MLPRegressor(
    hidden_layer_sizes=(64, 32),
    max_iter=500,
    random_state=42
)

# Train
model.fit(X_train, y_train)

# Evaluate
metrics = evaluate_model(model, X_test, y_test)
print_metrics("MLP Regressor", metrics)

# Save
joblib.dump(model, "models/mlp_model.pkl")

print("MLP model saved!")