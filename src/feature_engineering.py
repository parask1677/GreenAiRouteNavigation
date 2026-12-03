# src/feature_engineering.py

from src.config import MILEAGE, TRAFFIC_FACTOR


def calculate_avg_speed(distance, time, traffic, highway_pct):

    base_time = time / 60

    highway_factor = 1 - (0.0025 * highway_pct)

    adjusted_time = base_time * TRAFFIC_FACTOR[traffic] * highway_factor

    avg_speed = distance / adjusted_time

    return avg_speed


def get_mileage(vehicle, fuel):
    return MILEAGE[vehicle][fuel]