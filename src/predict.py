# src/predict.py

import joblib
import pandas as pd

model = joblib.load("models/carbon_model.pkl")
scaler = joblib.load("models/scaler.pkl")
columns = joblib.load("models/columns.pkl")


def preprocess_input(input_data):

    df = pd.DataFrame([input_data])
    df = pd.get_dummies(df)

    for col in columns:
        if col not in df.columns:
            df[col] = 0

    df = df[columns]

    df_scaled = scaler.transform(df)

    return df_scaled


def predict_co2(input_data):

    processed_input = preprocess_input(input_data)

    prediction = model.predict(processed_input)

    return float(prediction[0])