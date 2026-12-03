# src/preprocessing.py

import os
import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler


# ---------------- LOAD DATA ----------------

def load_data(path="data/raw/carbon_dataset.csv"):
    return pd.read_csv(path)


# ---------------- CLEAN DATA ----------------

def clean_data(df):
    df = df.dropna()
    df = df.drop_duplicates()
    return df


# ---------------- FEATURE + TARGET ----------------

def split_features_target(df):
    X = df.drop("co2_emission", axis=1)
    y = df["co2_emission"]
    return X, y


# ---------------- ENCODING ----------------

def encode_data(X):
    categorical_cols = [
        "vehicle_type",
        "fuel_type",
        "traffic_level",
        "road_gradient"
    ]

    X = pd.get_dummies(X, columns=categorical_cols)
    return X


# ---------------- SPLIT ----------------

def split_data(X, y):
    return train_test_split(
        X, y,
        test_size=0.2,
        random_state=42
    )


# ---------------- SCALING ----------------

def scale_data(X_train, X_test):
    scaler = StandardScaler()

    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    return X_train_scaled, X_test_scaled, scaler


# ---------------- SAVE ARTIFACTS ----------------

def save_artifacts(scaler, columns):
    os.makedirs("models", exist_ok=True)

    joblib.dump(scaler, "models/scaler.pkl")
    joblib.dump(columns, "models/columns.pkl")

    print("Scaler and columns saved!")


# ---------------- FULL PIPELINE ----------------

def get_processed_data(path="data/raw/carbon_dataset.csv"):

    print("Loading dataset...")
    df = load_data(path)

    print("Cleaning data...")
    df = clean_data(df)

    print("Splitting features and target...")
    X, y = split_features_target(df)

    print("Encoding categorical variables...")
    X = encode_data(X)

    columns = X.columns

    print("Splitting dataset...")
    X_train, X_test, y_train, y_test = split_data(X, y)

    print("Scaling features...")
    X_train_scaled, X_test_scaled, scaler = scale_data(X_train, X_test)

    print("Saving preprocessing artifacts...")
    save_artifacts(scaler, columns)

    print("Preprocessing completed!\n")

    return X_train_scaled, X_test_scaled, y_train, y_test


# ---------------- RUN ----------------

if __name__ == "__main__":
    get_processed_data()