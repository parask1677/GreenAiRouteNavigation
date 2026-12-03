# app/app.py

import sys
import os
import streamlit as st
import folium
from streamlit_folium import st_folium
from dotenv import load_dotenv

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

load_dotenv()

from src.route_service import get_multiple_routes
from src.feature_engineering import calculate_avg_speed, get_mileage
from src.predict import predict_co2
from src.map_utils import decode_polyline

# ── Page config ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="GreenRoute",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Global CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Space+Grotesk:wght@400;600;700&display=swap');

/* ── Reset & base ── */
html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
    background-color: #0a0f0a !important;
    color: #e8f0e8 !important;
}

.stApp {
    background: linear-gradient(135deg, #0a0f0a 0%, #0d1a0f 50%, #0a120d 100%) !important;
}

/* ── Hide default streamlit chrome ── */
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding: 2rem 3rem 4rem 3rem !important; max-width: 1400px !important; }

/* ── Hero header ── */
.hero {
    text-align: center;
    padding: 3rem 0 2.5rem 0;
    border-bottom: 1px solid #1e3a1e;
    margin-bottom: 2.5rem;
}
.hero-badge {
    display: inline-block;
    background: linear-gradient(90deg, #1a3a1a, #0f2a0f);
    border: 1px solid #2d5a2d;
    border-radius: 20px;
    padding: 4px 16px;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: #4caf50;
    margin-bottom: 1.2rem;
}
.hero-title {
    font-family: 'Space Grotesk', sans-serif;
    font-size: clamp(2.4rem, 5vw, 4rem);
    font-weight: 700;
    line-height: 1.1;
    margin: 0 0 0.8rem 0;
    background: linear-gradient(135deg, #a8d5a2 0%, #4caf50 50%, #81c784 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}
.hero-sub {
    font-size: 1.05rem;
    color: #6b8f6b;
    font-weight: 300;
    letter-spacing: 0.3px;
}

/* ── Section label ── */
.section-label {
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 2.5px;
    text-transform: uppercase;
    color: #4caf50;
    margin-bottom: 0.6rem;
    opacity: 0.8;
}

/* ── Input panel ── */
.input-panel {
    background: linear-gradient(135deg, #0f1f0f, #111a11);
    border: 1px solid #1e3a1e;
    border-radius: 16px;
    padding: 2rem;
    margin-bottom: 1.5rem;
}

/* ── Streamlit widget overrides ── */
.stTextInput > div > div > input {
    background: #0a150a !important;
    border: 1px solid #2a4a2a !important;
    border-radius: 10px !important;
    color: #e8f0e8 !important;
    font-size: 0.95rem !important;
    padding: 0.65rem 1rem !important;
    transition: border-color 0.2s;
}
.stTextInput > div > div > input:focus {
    border-color: #4caf50 !important;
    box-shadow: 0 0 0 2px rgba(76,175,80,0.15) !important;
}
.stTextInput label, .stSelectbox label, .stNumberInput label {
    color: #6b8f6b !important;
    font-size: 0.8rem !important;
    font-weight: 500 !important;
    letter-spacing: 0.5px !important;
    text-transform: uppercase !important;
}
.stSelectbox > div > div {
    background: #0a150a !important;
    border: 1px solid #2a4a2a !important;
    border-radius: 10px !important;
    color: #e8f0e8 !important;
}
.stNumberInput > div > div > input {
    background: #0a150a !important;
    border: 1px solid #2a4a2a !important;
    border-radius: 10px !important;
    color: #e8f0e8 !important;
}

/* ── Button ── */
.stButton > button {
    width: 100%;
    background: linear-gradient(135deg, #2e7d32, #4caf50) !important;
    color: #fff !important;
    border: none !important;
    border-radius: 12px !important;
    padding: 0.85rem 2rem !important;
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 1rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.5px !important;
    cursor: pointer !important;
    transition: all 0.2s !important;
    margin-top: 0.5rem !important;
}
.stButton > button:hover {
    background: linear-gradient(135deg, #388e3c, #66bb6a) !important;
    transform: translateY(-1px) !important;
    box-shadow: 0 6px 20px rgba(76,175,80,0.3) !important;
}

/* ── Route cards ── */
.route-card {
    border-radius: 14px;
    padding: 1.4rem 1.6rem;
    margin-bottom: 1rem;
    border: 1px solid;
    position: relative;
    overflow: hidden;
}
.route-card-eco {
    background: linear-gradient(135deg, #0a2010, #0f2a14);
    border-color: #2e7d32;
}
.route-card-alt {
    background: linear-gradient(135deg, #0f1520, #101820);
    border-color: #1e3050;
}
.route-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 2px;
}
.route-card-eco::before { background: linear-gradient(90deg, #2e7d32, #81c784); }
.route-card-alt::before { background: linear-gradient(90deg, #1565c0, #42a5f5); }

.card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 1rem;
}
.card-title {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 0.95rem;
    font-weight: 600;
    color: #e8f0e8;
}
.eco-badge {
    background: linear-gradient(90deg, #2e7d32, #4caf50);
    color: white;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    padding: 3px 10px;
    border-radius: 20px;
}
.co2-value {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 2rem;
    font-weight: 700;
    line-height: 1;
}
.co2-eco { color: #4caf50; }
.co2-alt { color: #42a5f5; }
.co2-unit { font-size: 0.85rem; font-weight: 400; color: #6b8f6b; margin-left: 4px; }

.stats-row {
    display: flex;
    gap: 1.5rem;
    margin-top: 0.8rem;
    flex-wrap: wrap;
}
.stat-item { display: flex; flex-direction: column; gap: 2px; }
.stat-val {
    font-size: 0.95rem;
    font-weight: 600;
    color: #c8e6c9;
}
.stat-lbl {
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    color: #4a6a4a;
}

/* ── Map container ── */
.map-wrap {
    border-radius: 16px;
    overflow: hidden;
    border: 1px solid #1e3a1e;
    margin-top: 0.5rem;
}

/* ── Divider ── */
.divider {
    height: 1px;
    background: linear-gradient(90deg, transparent, #1e3a1e, transparent);
    margin: 2rem 0;
}

/* ── Spinner ── */
.stSpinner > div { border-top-color: #4caf50 !important; }

/* ── Subheader override ── */
h2, h3 {
    font-family: 'Space Grotesk', sans-serif !important;
    color: #c8e6c9 !important;
}
</style>
""", unsafe_allow_html=True)

# ── Hero ─────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
    <div class="hero-badge">🌿 AI-Powered Carbon Intelligence</div>
    <h1 class="hero-title">GreenRoute</h1>
    <p class="hero-sub">Find the most eco-friendly path between any two points</p>
</div>
""", unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────────────────────────
if "results"   not in st.session_state: st.session_state.results   = None
if "eco_route" not in st.session_state: st.session_state.eco_route = None

# ── Input panel ───────────────────────────────────────────────────────────────
with st.container():
    st.markdown('<div class="input-panel">', unsafe_allow_html=True)
    st.markdown('<div class="section-label">Route Details</div>', unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        origin      = st.text_input("Origin", placeholder="e.g. Mumbai")
    with col2:
        destination = st.text_input("Destination", placeholder="e.g. Pune")

    col3, col4, col5, col6 = st.columns(4)
    with col3:
        vehicle = st.selectbox("Vehicle", ["Bike", "Car", "Bus", "Truck"])
    with col4:
        fuel    = st.selectbox("Fuel", ["Petrol", "Diesel", "CNG", "Electric"])
    with col5:
        load    = st.number_input("Load (kg)", min_value=1.0, value=2.0)
    with col6:
        road    = st.selectbox("Road Gradient", ["Flat", "Moderate", "Hilly"])

    _, btn_col, _ = st.columns([2, 3, 2])
    with btn_col:
        calculate = st.button("⚡ Calculate Emissions")

    st.markdown('</div>', unsafe_allow_html=True)

# ── Calculation ───────────────────────────────────────────────────────────────
if calculate:
    if not origin.strip() or not destination.strip():
        st.error("Please enter both origin and destination.")
    else:
        with st.spinner("Analysing routes and calculating emissions..."):
            routes = get_multiple_routes(origin, destination)

        if not routes:
            st.error("No routes found. Check that origin and destination are valid.")
            st.session_state.results   = None
            st.session_state.eco_route = None
        else:
            results = []
            for i, route in enumerate(routes):
                distance    = route["distance"]
                time        = route["time"]
                traffic     = route["traffic"]
                highway_pct = route["highway_pct"]

                avg_speed = calculate_avg_speed(distance, time, traffic, highway_pct)
                mileage   = get_mileage(vehicle, fuel)

                input_data = {
                    "distance_km":   distance,
                    "trip_time_min": time,
                    "avg_speed_kmh": avg_speed,
                    "vehicle_type":  vehicle,
                    "fuel_type":     fuel,
                    "mileage_kmpl":  mileage,
                    "traffic_level": traffic,
                    "highway_pct":   highway_pct,
                    "load":          load,
                    "road_gradient": road,
                }

                co2 = predict_co2(input_data)
                results.append({
                    "index":    i,
                    "co2":      co2,
                    "polyline": route["polyline"],
                    "distance": distance,
                    "time":     time,
                    "traffic":  traffic,
                    "highway_pct": highway_pct,
                })

            st.session_state.results   = results
            st.session_state.eco_route = min(results, key=lambda x: x["co2"])

# ── Results ───────────────────────────────────────────────────────────────────
if st.session_state.results:
    results   = st.session_state.results
    eco_route = st.session_state.eco_route

    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

    left_col, right_col = st.columns([1, 1.6], gap="large")

    # ── Left: route cards ────────────────────────────────────────────────────
    with left_col:
        st.markdown('<div class="section-label">Route Analysis</div>', unsafe_allow_html=True)

        for r in results:
            is_eco       = r["index"] == eco_route["index"]
            label        = "🌱 Eco Route — Best Pick" if is_eco else f"Route {r['index'] + 1}"
            traffic_icon = {"Low": "🟢", "Moderate": "🟡", "High": "🔴"}.get(r["traffic"], "⚪")
            co2_color    = "#4caf50" if is_eco else "#42a5f5"
            border_color = "#2e7d32" if is_eco else "#1565c0"
            bg_color     = "rgba(10,32,16,0.8)" if is_eco else "rgba(15,21,32,0.8)"

            # Build a self-contained HTML string with no nested f-strings
            co2_str      = f"{r['co2']:.2f}"
            dist_str     = f"{r['distance']:.1f}"
            time_str     = f"{r['time']:.0f}"
            hwy_str      = f"{r['highway_pct']:.0f}"
            traffic_str  = r["traffic"]

            html = (
                f'<div style="background:{bg_color};border:1px solid {border_color};' +
                'border-radius:14px;padding:1.3rem 1.5rem;margin-bottom:1rem;' +
                'border-top:2px solid ' + co2_color + ';'  +
                'font-family:Inter,sans-serif;">' +
                f'<div style="font-size:0.82rem;font-weight:600;color:#a0c4a0;' +
                f'letter-spacing:0.4px;margin-bottom:0.6rem;">{label}</div>' +
                f'<div style="font-size:2rem;font-weight:700;color:{co2_color};' +
                f'font-family:Space Grotesk,sans-serif;line-height:1;">{co2_str}' +
                '<span style="font-size:0.85rem;font-weight:400;color:#6b8f6b;margin-left:6px;">kg CO₂</span></div>' +
                '<div style="display:flex;gap:1.4rem;margin-top:0.9rem;flex-wrap:wrap;">' +
                f'<div><div style="font-size:0.95rem;font-weight:600;color:#c8e6c9;">{dist_str} km</div>' +
                '<div style="font-size:10px;letter-spacing:1.5px;text-transform:uppercase;color:#4a6a4a;">Distance</div></div>' +
                f'<div><div style="font-size:0.95rem;font-weight:600;color:#c8e6c9;">{time_str} min</div>' +
                '<div style="font-size:10px;letter-spacing:1.5px;text-transform:uppercase;color:#4a6a4a;">Duration</div></div>' +
                f'<div><div style="font-size:0.95rem;font-weight:600;color:#c8e6c9;">{traffic_icon} {traffic_str}</div>' +
                '<div style="font-size:10px;letter-spacing:1.5px;text-transform:uppercase;color:#4a6a4a;">Traffic</div></div>' +
                f'<div><div style="font-size:0.95rem;font-weight:600;color:#c8e6c9;">{hwy_str}%</div>' +
                '<div style="font-size:10px;letter-spacing:1.5px;text-transform:uppercase;color:#4a6a4a;">Highway</div></div>' +
                '</div></div>'
            )
            st.markdown(html, unsafe_allow_html=True)

    # ── Right: map ───────────────────────────────────────────────────────────
    with right_col:
        st.markdown('<div class="section-label">Live Route Map</div>', unsafe_allow_html=True)

        ROUTE_COLORS = ["#4caf50", "#ff9800", "#2196f3", "#e040fb"]
        ROUTE_STYLES = [
            {"weight": 6, "dash": None,  "opacity": 0.95},
            {"weight": 5, "dash": "10 6","opacity": 0.85},
            {"weight": 5, "dash": "4 8", "opacity": 0.80},
            {"weight": 5, "dash": "14 4","opacity": 0.80},
        ]

        def offset_coords(coords, offset_m):
            """Shift coords slightly east so overlapping routes are visually distinct."""
            # 1 degree longitude ≈ 111,320 m at equator — tiny nudge
            deg = offset_m / 111320.0
            return [(lat, lon + deg) for lat, lon in coords]

        eco_coords = decode_polyline(eco_route["polyline"])
        mid        = eco_coords[len(eco_coords) // 2]

        m = folium.Map(location=mid, zoom_start=10)

        # Sort: non-eco first so eco renders on top
        sorted_results = sorted(results, key=lambda x: x["index"] == eco_route["index"])

        for draw_idx, r in enumerate(sorted_results):
            is_eco  = r["index"] == eco_route["index"]
            color   = "#4caf50" if is_eco else ROUTE_COLORS[1 + (r["index"] % (len(ROUTE_COLORS)-1))]
            style   = ROUTE_STYLES[0] if is_eco else ROUTE_STYLES[1 + (r["index"] % (len(ROUTE_STYLES)-1))]
            label   = "🌱 Eco Route" if is_eco else f"Route {r['index']+1}"
            tooltip = f"{label} — {r['distance']:.1f} km · {r['time']:.0f} min · {r['co2']:.2f} kg CO₂"

            coords = decode_polyline(r["polyline"])

            # Offset non-eco routes slightly so they're visible when paths overlap
            if not is_eco:
                coords = offset_coords(coords, offset_m=draw_idx * 18)

            folium.PolyLine(
                coords,
                color=color,
                weight=style["weight"],
                dash_array=style["dash"],
                opacity=style["opacity"],
                tooltip=folium.Tooltip(tooltip, sticky=True),
            ).add_to(m)

        # Start / End markers on eco route
        folium.CircleMarker(eco_coords[0],  radius=9, color="#fff", weight=2,
                            fill=True, fill_color="#4caf50", fill_opacity=1,
                            tooltip="📍 Start").add_to(m)
        folium.CircleMarker(eco_coords[-1], radius=9, color="#fff", weight=2,
                            fill=True, fill_color="#f44336", fill_opacity=1,
                            tooltip="🏁 End").add_to(m)

        # Legend
        legend_rows = ""
        for r in results:
            is_eco = r["index"] == eco_route["index"]
            color  = "#4caf50" if is_eco else ROUTE_COLORS[1 + (r["index"] % (len(ROUTE_COLORS)-1))]
            lbl    = "🌱 Eco Route" if is_eco else f"Route {r['index']+1}"
            dash   = "━━" if is_eco else "╌╌"
            legend_rows += (
                f'<div style="display:flex;align-items:center;gap:8px;margin-bottom:4px;">' +
                f'<span style="color:{color};font-size:16px;">{dash}</span>' +
                f'<span>{lbl} &nbsp;<span style="color:#6b8f6b;">{r["co2"]:.2f} kg</span></span></div>'
            )

        m.get_root().html.add_child(folium.Element(f"""
        <div style="position:fixed;bottom:24px;left:24px;z-index:9999;
                    background:rgba(10,15,10,0.94);backdrop-filter:blur(10px);
                    padding:14px 18px;border-radius:12px;
                    border:1px solid #1e3a1e;font-size:12px;
                    font-family:Inter,sans-serif;color:#c8e6c9;line-height:1.6;
                    min-width:200px;">
            <div style="font-weight:700;letter-spacing:1.5px;font-size:10px;
                        text-transform:uppercase;color:#4caf50;margin-bottom:10px;">All Routes</div>
            {legend_rows}
        </div>
        """))

        st.markdown('<div class="map-wrap">', unsafe_allow_html=True)
        st_folium(m, width=None, height=520, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)