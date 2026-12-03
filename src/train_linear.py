# src/train_linear.py

import joblib
from sklearn.linear_model import LinearRegression

from src.preprocessing import get_processed_data
from src.evaluate import evaluate_model, print_metrics


# Load data
X_train, X_test, y_train, y_test = get_processed_data()

# Model
model = LinearRegression()

# Train
model.fit(X_train, y_train)

# Evaluate
metrics = evaluate_model(model, X_test, y_test)
print_metrics("Linear Regression", metrics)

# Save
joblib.dump(model, "models/linear_model.pkl")

print("Linear Regression model saved!")