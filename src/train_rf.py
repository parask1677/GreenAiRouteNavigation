# src/train_rf.py

import joblib
from sklearn.ensemble import RandomForestRegressor

from src.preprocessing import get_processed_data
from src.evaluate import evaluate_model, print_metrics


# Load data
X_train, X_test, y_train, y_test = get_processed_data()

# Model
model = RandomForestRegressor(
    n_estimators=100,
    random_state=42
)

# Train
model.fit(X_train, y_train)

# Evaluate
metrics = evaluate_model(model, X_test, y_test)
print_metrics("Random Forest", metrics)

# Save
joblib.dump(model, "models/carbon_model.pkl")  # final model

print("Random Forest model saved!")