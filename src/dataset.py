import random
import csv

# ---------------- CONSTANTS ----------------

VEHICLES = ["Bike", "Car", "Bus", "Truck"]
TRAFFIC = ["Low", "Moderate", "High"]
ROAD = ["Flat", "Moderate", "Hilly"]

EMISSION_FACTORS = {
    "Petrol": 2.31,
    "Diesel": 2.68,
    "CNG": 2.0,
    "Electric": 0.5
}

MILEAGE = {
    "Bike": {"Petrol": 50},
    "Car": {"Petrol": 15, "Diesel": 18, "CNG": 22, "Electric": 80},
    "Bus": {"Diesel": 4},
    "Truck": {"Diesel": 3}
}

TRAFFIC_FACTOR = {
    "Low": 0.85,
    "Moderate": 1.0,
    "High": 1.35
}

ROAD_FACTOR = {
    "Flat": 1.0,
    "Moderate": 1.1,
    "Hilly": 1.25
}

# ---------------- HELPERS ----------------

def get_fuel(vehicle):
    if vehicle == "Bike":
        return "Petrol"
    elif vehicle == "Car":
        return random.choice(["Petrol", "Diesel", "CNG", "Electric"])
    else:
        return "Diesel"

def get_load(vehicle):
    if vehicle == "Bike":
        return random.randint(1, 2)
    elif vehicle == "Car":
        return random.randint(1, 5)
    elif vehicle == "Bus":
        return random.randint(20, 60)
    else:
        return random.randint(500, 20000)

# ---------------- CORE LOGIC ----------------

def generate_row():
    vehicle = random.choice(VEHICLES)
    fuel = get_fuel(vehicle)
    traffic = random.choice(TRAFFIC)
    road = random.choice(ROAD)

    distance = random.uniform(10, 500)
    highway_pct = random.uniform(0, 100)
    load = get_load(vehicle)

    mileage = MILEAGE[vehicle][fuel]

    # ----- TIME + SPEED -----
    while True:
        trip_time_min = random.uniform(20, 600)
        base_time = trip_time_min / 60

        highway_factor = 1 - (0.0025 * highway_pct)
        adjusted_time = base_time * TRAFFIC_FACTOR[traffic] * highway_factor

        avg_speed = distance / adjusted_time

        if 20 <= avg_speed <= 120:
            break

    # ----- EMISSION -----
    fuel_used = distance / mileage

    if vehicle == "Truck":
        load_factor = 1 + (load / 20000)
    else:
        load_factor = 1 + (load / 10)

    co2 = (
        fuel_used *
        EMISSION_FACTORS[fuel] *
        TRAFFIC_FACTOR[traffic] *
        load_factor *
        ROAD_FACTOR[road] *
        highway_factor
    )

    return [
        round(distance, 2),
        round(trip_time_min, 2),
        round(avg_speed, 2),
        vehicle,
        fuel,
        mileage,
        traffic,
        round(highway_pct, 2),
        load,
        road,
        round(co2, 2)
    ]

# ---------------- GENERATE DATASET ----------------

def generate_dataset(rows=1000):
    header = [
        "distance_km", "trip_time_min", "avg_speed_kmh",
        "vehicle_type", "fuel_type", "mileage_kmpl",
        "traffic_level", "highway_pct", "load",
        "road_gradient", "co2_emission"
    ]

    with open("carbon_dataset.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)

        for _ in range(rows):
            writer.writerow(generate_row())

    print("Dataset generated: carbon_dataset.csv")

# ---------------- RUN ----------------

generate_dataset(5000)