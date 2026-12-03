# src/route_service.py

import os
import requests
import polyline as polyline_lib
from dotenv import load_dotenv

load_dotenv()

GH_API_KEY   = os.getenv("GRAPHHOPPER_API_KEY")
ORS_API_KEY  = os.getenv("ORS_API_KEY")
TT_API_KEY   = os.getenv("TOMTOM_API_KEY")

# ── Key diagnostics (remove after confirming keys load correctly) ──
print(f"🔑 GH key loaded:     {'✅' if GH_API_KEY   else '❌ MISSING'}")
print(f"🔑 TomTom key loaded: {'✅' if TT_API_KEY   else '❌ MISSING — set TOMTOM_API_KEY in .env'}")
print(f"🔑 ORS key loaded:    {'✅' if ORS_API_KEY  else '❌ MISSING'}")

GH_ROUTE_URL = "https://graphhopper.com/api/1/route"
GH_GEO_URL   = "https://graphhopper.com/api/1/geocode"
ORS_GEO_URL  = "https://api.openrouteservice.org/geocode/search"
TT_FLOW_URL  = "https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json"


# ─────────────────────────── GEOCODING ────────────────────────────────────────

def geocode_location(place):
    """Return [longitude, latitude]. Priority: Nominatim → GraphHopper → ORS."""
    # 1. Nominatim
    try:
        r = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": place, "format": "json", "limit": 1},
            headers={"User-Agent": "carbon_emission_app"},
            timeout=15,
        )
        if r.status_code == 200 and r.json():
            hit = r.json()[0]
            lon, lat = float(hit["lon"]), float(hit["lat"])
            print(f"✅ Geocoded '{place}' via Nominatim: [{lon}, {lat}]")
            return [lon, lat]
    except Exception as e:
        print(f"⚠️ Nominatim failed: {e}")

    # 2. GraphHopper
    try:
        r = requests.get(GH_GEO_URL,
                         params={"q": place, "limit": 1, "key": GH_API_KEY},
                         timeout=15)
        if r.status_code == 200:
            hits = r.json().get("hits", [])
            if hits:
                pt = hits[0]["point"]
                print(f"✅ Geocoded '{place}' via GraphHopper")
                return [pt["lng"], pt["lat"]]
    except Exception as e:
        print(f"⚠️ GraphHopper geocoding failed: {e}")

    # 3. ORS
    try:
        r = requests.get(ORS_GEO_URL,
                         params={"api_key": ORS_API_KEY, "text": place, "size": 1},
                         timeout=20)
        if r.status_code == 200:
            features = r.json().get("features", [])
            if features:
                coords = features[0]["geometry"]["coordinates"]
                print(f"✅ Geocoded '{place}' via ORS")
                return coords
    except Exception as e:
        print(f"⚠️ ORS geocoding failed: {e}")

    print(f"❌ Could not geocode '{place}'.")
    return None


# ─────────────────────────── TOMTOM TRAFFIC ───────────────────────────────────

def get_traffic_level_tomtom(polyline_coords, num_samples=5):
    """
    Sample evenly-spaced points along the route and query TomTom Flow Segment
    Data for each. Returns (traffic_level, adjusted_duration_factor).

    adjusted_duration_factor: multiply base duration by this to get traffic-
    adjusted travel time (e.g. 1.4 = 40% longer due to congestion).
    """
    if not TT_API_KEY:
        print("⚠️ No TOMTOM_API_KEY — falling back to speed-based estimate.")
        return None, 1.0

    # Pick evenly spaced sample indices, skip start/end (likely off-road)
    n = len(polyline_coords)
    if n < 3:
        return None, 1.0

    step    = max(1, n // (num_samples + 1))
    indices = [step * i for i in range(1, num_samples + 1) if step * i < n]

    samples = []
    for idx in indices:
        lat, lon = polyline_coords[idx]
        try:
            r = requests.get(
                TT_FLOW_URL,
                params={"key": TT_API_KEY, "point": f"{lat},{lon}", "unit": "KMPH"},
                timeout=8,
            )
            if r.status_code == 200:
                data        = r.json().get("flowSegmentData", {})
                current     = data.get("currentSpeed", 0)
                free_flow   = data.get("freeFlowSpeed", 0)
                road_closed = data.get("roadClosure", False)
                print(f"  📡 TomTom ({lat:.4f},{lon:.4f}): current={current} freeFlow={free_flow} closed={road_closed}")

                if road_closed:
                    samples.append({"current": 0, "free_flow": free_flow or 1, "ratio": 0.0})
                elif current > 0:
                    ratio = (current / free_flow) if free_flow > 0 else 1.0
                    samples.append({"current": current, "free_flow": free_flow, "ratio": ratio})
            else:
                print(f"⚠️ TomTom flow error at ({lat},{lon}): {r.status_code}")
        except Exception as e:
            print(f"⚠️ TomTom request failed: {e}")

    if not samples:
        print("⚠️ No TomTom samples — falling back to speed estimate.")
        return None, 1.0

    avg_current   = sum(s["current"]   for s in samples) / len(samples)
    avg_free_flow = sum(s["free_flow"] for s in samples) / len(samples)
    avg_ratio     = sum(s["ratio"]     for s in samples) / len(samples)

    print(f"✅ TomTom avg: current={avg_current:.1f} freeFlow={avg_free_flow:.1f} ratio={avg_ratio:.2f}")

    # If TomTom has no live data (current == freeFlow for all points),
    # fall back to absolute speed thresholds which still reflect road conditions.
    has_live_data = any(s["ratio"] < 0.99 for s in samples)

    if has_live_data:
        # Use ratio — real congestion data available
        if avg_ratio >= 0.85:
            level, factor = "Low",      1.0
        elif avg_ratio >= 0.60:
            level, factor = "Moderate", round(1.0 / avg_ratio, 2)
        else:
            level, factor = "High",     round(1.0 / avg_ratio, 2)
    else:
        # No live congestion data — classify by absolute current speed
        # (reflects road type: motorway=80+, arterial=40-60, city<40)
        if avg_current >= 60:
            level, factor = "Low",      1.0
        elif avg_current >= 35:
            level, factor = "Moderate", 1.2
        else:
            level, factor = "High",     1.5

    print(f"  → Traffic: {level} (factor={factor}, live_data={has_live_data})")
    return level, factor


# ─────────────────────────── HIGHWAY % ────────────────────────────────────────

# GraphHopper road_class values considered highway-grade
HIGHWAY_ROAD_CLASSES = {"motorway", "trunk", "primary"}

def calculate_highway_percentage(path):
    """
    Use GraphHopper path details (road_class) for accurate highway detection.
    Each detail entry is [from_index, to_index, value].
    Falls back to instruction text parsing if details are unavailable.
    """
    details = path.get("details", {})
    road_class_details = details.get("road_class", [])
    coords = path.get("points", {}).get("coordinates", [])

    # ── Primary method: road_class details ──────────────────────────────────
    if road_class_details and coords:
        highway_dist = 0.0
        total_dist   = 0.0

        for entry in road_class_details:
            from_idx, to_idx, road_class = entry[0], entry[1], entry[2]

            # Sum up segment distance using coordinate pairs
            for i in range(from_idx, min(to_idx, len(coords) - 1)):
                lon1, lat1 = coords[i]
                lon2, lat2 = coords[i + 1]
                # Haversine approximation (fast, good enough for segments)
                dlat = (lat2 - lat1) * 111320
                dlon = (lon2 - lon1) * 111320 * abs(__import__('math').cos(__import__('math').radians((lat1+lat2)/2)))
                dist = (dlat**2 + dlon**2) ** 0.5
                total_dist   += dist
                if road_class in HIGHWAY_ROAD_CLASSES:
                    highway_dist += dist

        return (highway_dist / total_dist * 100) if total_dist else 0.0

    # ── Fallback: scan instruction text for road name hints ─────────────────
    print("⚠️ road_class details not available, falling back to text parsing.")
    highway_dist = 0
    total_dist   = 0
    instructions = path.get("instructions", [])
    for instr in instructions:
        dist = instr.get("distance", 0)
        total_dist += dist
        text = instr.get("text", "").lower()
        if any(kw in text for kw in ("motorway", "trunk", "highway", "expressway",
                                     "national highway", "nh-", "nh ", "sh-", "sh ")):
            highway_dist += dist
    return (highway_dist / total_dist * 100) if total_dist else 0.0


# ─────────────────────────── SPEED-BASED FALLBACK ────────────────────────────

def get_traffic_level_speed(distance_km, duration_min):
    """Fallback when TomTom is unavailable."""
    if duration_min <= 0:
        return "Low", 1.0
    avg_speed = (distance_km / duration_min) * 60
    if avg_speed >= 60:   return "Low",      1.0
    elif avg_speed >= 35: return "Moderate",  1.0
    else:                 return "High",      1.0


# ─────────────────────────── ENCODE GEOMETRY ──────────────────────────────────

def encode_gh_geometry(points):
    """[[lon,lat],...] → Google encoded polyline string."""
    return polyline_lib.encode([(pt[1], pt[0]) for pt in points])


# ─────────────────────────── MULTIPLE ROUTES ──────────────────────────────────

def get_multiple_routes(origin, destination):
    """
    Fetch up to 3 alternative driving routes via GraphHopper.
    Traffic level is derived from TomTom Flow Segment Data (real-time),
    with a speed-based heuristic as fallback.
    """
    if isinstance(origin, str) and not origin.strip():
        print("❌ Origin is empty."); return []
    if isinstance(destination, str) and not destination.strip():
        print("❌ Destination is empty."); return []

    if isinstance(origin, str):
        origin = geocode_location(origin)
        if not origin: return []
    if isinstance(destination, str):
        destination = geocode_location(destination)
        if not destination: return []

    body = {
        "points": [
            [origin[0],      origin[1]],
            [destination[0], destination[1]],
        ],
        "profile":        "car",
        "algorithm":      "alternative_route",
        "alternative_route.max_paths":         3,
        "alternative_route.max_weight_factor": 1.6,
        "alternative_route.max_share_factor":  0.7,
        "instructions":   True,
        "points_encoded": False,
        "locale":         "en",
        "details":        ["road_class", "road_environment"],
    }

    response = requests.post(
        GH_ROUTE_URL,
        json=body,
        params={"key": GH_API_KEY},
        timeout=30,
    )

    print("STATUS CODE:", response.status_code)

    if response.status_code != 200:
        print("❌ GraphHopper API ERROR:", response.text)
        return []

    paths = response.json().get("paths", [])
    if not paths:
        print("❌ No paths returned.")
        return []

    routes_data = []

    for path in paths:
        distance_km  = path.get("distance", 0) / 1000
        duration_sec = path.get("time", 0) / 1000
        duration_min = duration_sec / 60

        highway_pct  = calculate_highway_percentage(path)

        coords           = path["points"]["coordinates"]
        encoded_polyline = encode_gh_geometry(coords)

        # Decode back to (lat, lon) tuples for TomTom sampling
        decoded_coords = polyline_lib.decode(encoded_polyline)

        # Real-time traffic from TomTom
        traffic, duration_factor = get_traffic_level_tomtom(decoded_coords)

        # Fallback if TomTom unavailable
        if traffic is None:
            traffic, duration_factor = get_traffic_level_speed(distance_km, duration_min)

        # Adjust travel time with traffic factor
        adjusted_duration_min = round(duration_min * duration_factor, 1)

        routes_data.append({
            "distance":    round(distance_km, 2),
            "time":        adjusted_duration_min,
            "traffic":     traffic,
            "highway_pct": round(highway_pct, 1),
            "polyline":    encoded_polyline,
        })

    # Deduplicate routes within 2% distance
    unique = []
    for r in routes_data:
        if not any(abs(r["distance"] - u["distance"]) / max(u["distance"], 0.01) < 0.02
                   for u in unique):
            unique.append(r)
        else:
            print(f"⚠️ Dropping duplicate route ({r['distance']} km)")

    print(f"✅ Got {len(unique)} unique route(s).")
    return unique