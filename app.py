import streamlit as st
import heapq
import math
import csv
import io
import re
import requests
import networkx as nx
import matplotlib.pyplot as plt

# ---------------------------------------------------------
# KONFIGURASI HALAMAN
# ---------------------------------------------------------
st.set_page_config(
    page_title="Optimasi Rute Kurir",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
    <style>
        /* Reset & Tipografi */
        .stApp {
            background-color: #ffffff;
            color: #111827;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        }
        section[data-testid="stSidebar"] {
            background-color: #f9fafb;
            border-right: 1px solid #e5e7eb;
        }
        .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
            max-width: 1200px;
        }

        /* Header */
        .app-header {
            border-bottom: 1px solid #e5e7eb;
            padding-bottom: 14px;
            margin-bottom: 20px;
        }
        .app-title {
            font-size: 1.5rem;
            font-weight: 600;
            color: #111827;
            letter-spacing: -0.02em;
            margin: 0;
        }
        .app-subtitle {
            font-size: 0.9rem;
            color: #6b7280;
            margin: 4px 0 0 0;
        }

        /* Metrik Baris Datar */
        .kpi-strip {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            border: 1px solid #e5e7eb;
            border-radius: 8px;
            background: #ffffff;
            margin-bottom: 20px;
            overflow: hidden;
        }
        .kpi-cell {
            padding: 16px 20px;
            border-right: 1px solid #e5e7eb;
        }
        .kpi-cell:last-child {
            border-right: none;
        }
        .kpi-label {
            font-size: 0.78rem;
            font-weight: 500;
            color: #6b7280;
            margin-bottom: 4px;
        }
        .kpi-value {
            font-size: 1.45rem;
            font-weight: 600;
            color: #111827;
            font-variant-numeric: tabular-nums;
            line-height: 1.2;
        }
        .kpi-meta {
            font-size: 0.78rem;
            color: #9ca3af;
            margin-top: 4px;
            font-variant-numeric: tabular-nums;
        }

        /* Urutan Rute */
        .route-bar {
            background: #f9fafb;
            border: 1px solid #e5e7eb;
            border-radius: 6px;
            padding: 12px 16px;
            font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
            font-size: 0.9rem;
            color: #111827;
            margin-bottom: 16px;
        }
        .route-bar strong {
            color: #1d4ed8;
        }

        /* Daftar Segmen */
        .leg-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 10px 0;
            border-bottom: 1px solid #f3f4f6;
            font-size: 0.88rem;
            font-variant-numeric: tabular-nums;
        }
        .leg-row:last-child {
            border-bottom: none;
        }
        .leg-route {
            color: #111827;
            font-weight: 500;
        }
        .leg-stats {
            color: #6b7280;
            font-size: 0.84rem;
        }
        .leg-stats b {
            color: #111827;
            font-weight: 600;
        }

        /* Legenda Peta */
        .map-legend {
            display: flex;
            gap: 16px;
            font-size: 0.8rem;
            color: #6b7280;
            margin-top: 8px;
        }
        .legend-dot {
            display: inline-block;
            width: 9px;
            height: 9px;
            border-radius: 50%;
            margin-right: 5px;
            vertical-align: middle;
        }

        /* Tag Multiselect Sidebar */
        div[data-testid="stSidebar"] .stMultiSelect span[data-baseweb="tag"] {
            background-color: #111827 !important;
            color: #ffffff !important;
            border-radius: 4px !important;
        }

        /* Tombol */
        .stButton > button, .stDownloadButton > button {
            border-radius: 6px;
            border: 1px solid #d1d5db;
            font-size: 0.84rem;
            font-weight: 500;
        }

        /* Tabs */
        button[data-baseweb="tab"] {
            font-size: 0.88rem;
            font-weight: 500;
        }
    </style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# DATA LINK & KOORDINAT (GUDANG + 5 RUMAH)
# ---------------------------------------------------------
LOCATION_LINKS = {
    "Gudang": "https://www.google.com/maps?q=-6.1150,106.1650",
    "R1": "https://maps.app.goo.gl/6cwirP7mS7EQHbyQ7",
    "R2": "https://www.google.com/maps?q=-6.1260,106.1490",
    "R3": "https://www.google.com/maps?q=-6.1120,106.1440",
    "R4": "https://www.google.com/maps?q=-6.1030,106.1580",
    "R5": "https://www.google.com/maps?q=-6.1340,106.1620",
}

FALLBACK_COORDS = {
    "Gudang": (-6.1150, 106.1650),
    "R1": (-6.1185, 106.1540),
    "R2": (-6.1260, 106.1490),
    "R3": (-6.1120, 106.1440),
    "R4": (-6.1030, 106.1580),
    "R5": (-6.1340, 106.1620),
}

@st.cache_data(show_spinner=False)
def resolve_url_coords(url: str, fallback: tuple[float, float]) -> tuple[float, float]:
    # Jika URL sudah memuat koordinat langsung
    direct = re.search(r"[?&]q=(-?\d+\.\d+),(-?\d+\.\d+)", url)
    if direct:
        return float(direct.group(1)), float(direct.group(2))

    try:
        resp = requests.get(url, allow_redirects=True, timeout=5)
        final_url = resp.url
        match = (
            re.search(r"@(-?\d+\.\d+),(-?\d+\.\d+)", final_url)
            or re.search(r"!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)", final_url)
            or re.search(r"[?&]q=(-?\d+\.\d+),(-?\d+\.\d+)", final_url)
        )
        if match:
            return float(match.group(1)), float(match.group(2))
    except Exception:
        pass
    return fallback

COORDS = {
    name: resolve_url_coords(LOCATION_LINKS[name], FALLBACK_COORDS[name])
    for name in FALLBACK_COORDS
}

def haversine_km(u, v, coords=COORDS):
    lat1, lon1 = coords[u]
    lat2, lon2 = coords[v]
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)

# Graf lengkap berbobot jarak Haversine (km)
CITY_GRAPH = {
    u: {v: haversine_km(u, v) for v in COORDS if v != u}
    for u in COORDS
}

# Posisi untuk matplotlib menggunakan (lon, lat)
NODE_POSITIONS = {name: (lon, lat) for name, (lat, lon) in COORDS.items()}

VEHICLE_PROFILES = {
    "Motor Kurir (40 km/L)": 40.0,
    "Mobil Van (12 km/L)": 12.0,
    "Truk Box Kecil (8 km/L)": 8.0,
    "Custom": 25.0
}

# ---------------------------------------------------------
# CLASS & ALGORITMA
# ---------------------------------------------------------
class CourierRoutingSystem:
    def __init__(self, graph, coords=None):
        self.graph = graph
        self.coords = coords or {}

    def heuristic(self, node, goal):
        if node not in self.coords or goal not in self.coords:
            return 0.0
        return haversine_km(node, goal, self.coords)

    def a_star(self, start, goal):
        if start == goal:
            return [start], 0.0

        open_set = []
        h_start = self.heuristic(start, goal)
        heapq.heappush(open_set, (h_start, 0.0, start, [start]))
        g_costs = {start: 0.0}

        while open_set:
            _, g, current, path = heapq.heappop(open_set)

            if current == goal:
                return path, round(g, 2)

            if current not in self.graph:
                continue

            for neighbor, weight in self.graph[current].items():
                tentative_g = g + weight
                if neighbor not in g_costs or tentative_g < g_costs[neighbor]:
                    g_costs[neighbor] = tentative_g
                    f_cost = tentative_g + self.heuristic(neighbor, goal)
                    heapq.heappush(open_set, (f_cost, tentative_g, neighbor, path + [neighbor]))

        return None, float('inf')

    def greedy_tsp_route(self, depot, destinations, distance_matrix):
        unvisited = sorted(destinations)
        current_location = depot
        route = [depot]
        total_distance = 0.0
        leg_details = []

        while unvisited:
            next_stop = min(unvisited, key=lambda loc: (distance_matrix(current_location, loc), loc))
            dist = distance_matrix(current_location, next_stop)

            total_distance += dist
            leg_details.append((current_location, next_stop, dist))

            route.append(next_stop)
            unvisited.remove(next_stop)
            current_location = next_stop

        return_dist = distance_matrix(current_location, depot)
        total_distance += return_dist
        leg_details.append((current_location, depot, return_dist))
        route.append(depot)

        return route, round(total_distance, 2), leg_details

routing_system = CourierRoutingSystem(CITY_GRAPH, COORDS)

@st.cache_data
def compute_shortest_path(graph_items, coords_items, u, v):
    graph = {k: dict(v_dict) for k, v_dict in graph_items}
    coords = dict(coords_items)
    system = CourierRoutingSystem(graph, coords)
    return system.a_star(u, v)

def get_shortest_path_and_dist(u, v):
    graph_items = tuple((k, tuple(sorted(v_dict.items()))) for k, v_dict in sorted(CITY_GRAPH.items()))
    coords_items = tuple(sorted(COORDS.items()))
    return compute_shortest_path(graph_items, coords_items, u, v)

def get_shortest_dist(u, v):
    _, d = get_shortest_path_and_dist(u, v)
    return d

# ---------------------------------------------------------
# SIDEBAR
# ---------------------------------------------------------
with st.sidebar:
    st.markdown("#### Parameter Rute")
    all_nodes = list(CITY_GRAPH.keys())
    depot_node = st.selectbox("Depot (Awal & Akhir)", all_nodes, index=0)

    available_destinations = [node for node in all_nodes if node != depot_node]
    if "selected_destinations" not in st.session_state:
        st.session_state.selected_destinations = list(available_destinations)
    else:
        st.session_state.selected_destinations = [
            n for n in st.session_state.selected_destinations if n in available_destinations
        ]

    def select_all_destinations():
        st.session_state["selected_destinations"] = list(available_destinations)

    def clear_destinations():
        st.session_state["selected_destinations"] = []

    selected_destinations = st.multiselect(
        "Tujuan Pengiriman",
        options=available_destinations,
        key="selected_destinations"
    )

    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        st.button("Pilih semua", use_container_width=True, on_click=select_all_destinations)
    with col_btn2:
        st.button("Kosongkan", use_container_width=True, on_click=clear_destinations)

    st.divider()
    st.markdown("#### Kendaraan & BBM")
    vehicle_type = st.selectbox("Profil Kendaraan", list(VEHICLE_PROFILES.keys()), index=0)

    if "last_vehicle_type" not in st.session_state or st.session_state.last_vehicle_type != vehicle_type:
        st.session_state.last_vehicle_type = vehicle_type
        st.session_state.fuel_efficiency = VEHICLE_PROFILES[vehicle_type]

    fuel_efficiency = st.number_input(
        "Konsumsi (km / liter)",
        min_value=0.1,
        step=0.5,
        key="fuel_efficiency"
    )

    fuel_price = st.number_input(
        "Harga BBM (Rp / liter)",
        min_value=0,
        value=10000,
        step=500
    )

    tank_capacity = st.number_input(
        "Batas tangki (L, 0 = bebas)",
        min_value=0.0,
        value=0.0,
        step=1.0
    )

    st.divider()
    st.caption("Metode: Greedy Nearest Neighbor untuk urutan stop, A* Haversine (km) untuk jalur terpendek.")

# ---------------------------------------------------------
# HEADER UTAMA
# ---------------------------------------------------------
st.markdown("""
    <div class="app-header">
        <h1 class="app-title">Optimasi Rute Kurir</h1>
        <p class="app-subtitle">Urutan pengiriman, jalur terpendek berbasis koordinat, dan kalkulasi kebutuhan bahan bakar.</p>
    </div>
""", unsafe_allow_html=True)

if not selected_destinations:
    st.info("Pilih minimal satu lokasi tujuan di panel kiri untuk menghitung rute.")
else:
    route, total_km, legs = routing_system.greedy_tsp_route(
        depot_node, selected_destinations, get_shortest_dist
    )

    total_fuel_liters = total_km / fuel_efficiency
    total_fuel_cost = total_fuel_liters * fuel_price

    # Strip Metrik (Datar & Sejajar)
    st.markdown(f"""
        <div class="kpi-strip">
            <div class="kpi-cell">
                <div class="kpi-label">Total Jarak</div>
                <div class="kpi-value">{total_km:.2f} km</div>
                <div class="kpi-meta">Haversine · {len(legs)} segmen</div>
            </div>
            <div class="kpi-cell">
                <div class="kpi-label">Kebutuhan BBM</div>
                <div class="kpi-value">{total_fuel_liters:.2f} L</div>
                <div class="kpi-meta">{fuel_efficiency:.1f} km/L</div>
            </div>
            <div class="kpi-cell">
                <div class="kpi-label">Estimasi Biaya</div>
                <div class="kpi-value">Rp {total_fuel_cost:,.0f}</div>
                <div class="kpi-meta">Rp {fuel_price:,.0f} / L</div>
            </div>
            <div class="kpi-cell">
                <div class="kpi-label">Titik Tujuan</div>
                <div class="kpi-value">{len(selected_destinations)} titik</div>
                <div class="kpi-meta">Depot: {depot_node}</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

    if tank_capacity > 0 and total_fuel_liters > tank_capacity:
        selisih = total_fuel_liters - tank_capacity
        st.warning(f"Kebutuhan BBM ({total_fuel_liters:.2f} L) melebihi batas tangki ({tank_capacity:.2f} L) sebesar {selisih:.2f} L.")

    tab1, tab2, tab3 = st.tabs(["Peta & Urutan Rute", "Peta Koordinat", "Tabel Segmen"])

    with tab1:
        col_left, col_right = st.columns([1.05, 1.15], gap="large")

        with col_left:
            st.markdown("##### Urutan Kunjungan")
            formatted_route = " &rarr; ".join(
                f"<strong>{n}</strong>" if n == depot_node else n for n in route
            )
            st.markdown(f'<div class="route-bar">{formatted_route}</div>', unsafe_allow_html=True)

            st.markdown("##### Rincian Segmen")
            rows_html = []
            for idx, (src, dst, d_km) in enumerate(legs, 1):
                leg_fuel = d_km / fuel_efficiency
                leg_cost = leg_fuel * fuel_price
                rows_html.append(f"""
                    <div class="leg-row">
                        <span class="leg-route">{idx}. {src} &rarr; {dst}</span>
                        <span class="leg-stats"><b>{d_km:.2f} km</b> &nbsp;·&nbsp; {leg_fuel:.2f} L &nbsp;·&nbsp; Rp {leg_cost:,.0f}</span>
                    </div>
                """)
            st.markdown("".join(rows_html), unsafe_allow_html=True)

        with col_right:
            st.markdown("##### Peta Jaringan (Koordinat)")

            G = nx.Graph()
            for node, neighbors in CITY_GRAPH.items():
                for neighbor, weight in neighbors.items():
                    G.add_edge(node, neighbor, weight=weight)

            fig, ax = plt.subplots(figsize=(6.4, 4.2))
            fig.patch.set_facecolor('#ffffff')
            ax.set_facecolor('#ffffff')

            nx.draw_networkx_edges(G, NODE_POSITIONS, width=1.0, alpha=0.25, edge_color='#cbd5e1', ax=ax)

            route_edges = set()
            for i in range(len(route) - 1):
                path, _ = get_shortest_path_and_dist(route[i], route[i + 1])
                if path:
                    for j in range(len(path) - 1):
                        edge = tuple(sorted((path[j], path[j + 1])))
                        route_edges.add(edge)

            nx.draw_networkx_edges(G, NODE_POSITIONS, edgelist=list(route_edges), width=2.8, edge_color='#1d4ed8', ax=ax)

            active_edge_labels = {
                e: f"{G[e[0]][e[1]]['weight']:.2f} km" for e in route_edges
            }
            nx.draw_networkx_edge_labels(
                G, NODE_POSITIONS, edge_labels=active_edge_labels,
                font_size=7.5, font_color='#1e3a8a',
                bbox=dict(boxstyle='round,pad=0.15', facecolor='#ffffff', edgecolor='none'),
                ax=ax
            )

            nx.draw_networkx_nodes(G, NODE_POSITIONS, node_size=620, node_color='#f3f4f6', edgecolors='#9ca3af', linewidths=1.2, ax=ax)
            nx.draw_networkx_nodes(G, NODE_POSITIONS, nodelist=selected_destinations, node_size=660, node_color='#ffffff', edgecolors='#1d4ed8', linewidths=2.0, ax=ax)
            nx.draw_networkx_nodes(G, NODE_POSITIONS, nodelist=[depot_node], node_size=820, node_color='#111827', edgecolors='#111827', linewidths=1.5, ax=ax)

            other_labels = {n: n for n in CITY_GRAPH if n != depot_node}
            nx.draw_networkx_labels(G, NODE_POSITIONS, labels=other_labels, font_size=8.5, font_weight='bold', font_color='#111827', ax=ax)
            nx.draw_networkx_labels(G, NODE_POSITIONS, labels={depot_node: depot_node}, font_size=8, font_weight='bold', font_color='#ffffff', ax=ax)

            lons = [p[0] for p in NODE_POSITIONS.values()]
            lats = [p[1] for p in NODE_POSITIONS.values()]
            pad_x = (max(lons) - min(lons)) * 0.18
            pad_y = (max(lats) - min(lats)) * 0.22
            ax.set_xlim(min(lons) - pad_x, max(lons) + pad_x)
            ax.set_ylim(min(lats) - pad_y, max(lats) + pad_y)
            plt.axis('off')
            plt.tight_layout()
            st.pyplot(fig)
            plt.close(fig)

            st.markdown("""
                <div class="map-legend">
                    <span><span class="legend-dot" style="background:#111827;"></span>Depot</span>
                    <span><span class="legend-dot" style="background:#ffffff; border:2px solid #1d4ed8;"></span>Tujuan</span>
                    <span><span class="legend-dot" style="background:#1d4ed8;"></span>Jalur aktif</span>
                </div>
            """, unsafe_allow_html=True)

    with tab2:
        import pydeck as pdk
        import streamlit.components.v1 as components

        st.markdown("##### Sebaran Titik Koordinat (Marker Terpisah)")
        active_names = [depot_node] + [n for n in selected_destinations if n != depot_node]
        map_rows = [
            {
                "name": name,
                "role": "Depot" if name == depot_node else "Tujuan",
                "lat": COORDS[name][0],
                "lon": COORDS[name][1],
                "color": [17, 24, 39, 230] if name == depot_node else [220, 38, 38, 230],
            }
            for name in active_names
        ]

        center_lat, center_lon = COORDS[depot_node]
        layer = pdk.Layer(
            "ScatterplotLayer",
            data=map_rows,
            get_position=["lon", "lat"],
            get_color="color",
            get_radius=18,          # kecil agar tidak menutupi 1 wilayah
            radius_min_pixels=6,
            radius_max_pixels=12,
            pickable=True,
        )
        view_state = pdk.ViewState(latitude=center_lat, longitude=center_lon, zoom=15, pitch=0)
        st.pydeck_chart(
            pdk.Deck(
                map_style=None,
                initial_view_state=view_state,
                layers=[layer],
                tooltip={"text": "{name} ({role})\n{lat}, {lon}"},
            ),
            use_container_width=True,
        )

        st.markdown("##### Pratinjau Pin Google Maps")
        focus_node = st.selectbox("Pilih titik untuk ditampilkan", active_names, key="gmaps_focus_node")
        lat, lon = COORDS[focus_node]
        embed_url = f"https://www.google.com/maps?q={lat},{lon}&z=17&output=embed"
        components.iframe(embed_url, height=360)

    with tab3:
        table_data = []
        for idx, (src, dst, d_km) in enumerate(legs, 1):
            path, _ = get_shortest_path_and_dist(src, dst)
            path_str = " -> ".join(path) if path else "-"
            leg_fuel = d_km / fuel_efficiency
            leg_cost = leg_fuel * fuel_price
            table_data.append({
                "Segmen": idx,
                "Asal": src,
                "Tujuan": dst,
                "Jarak (km)": round(d_km, 2),
                "BBM (L)": round(leg_fuel, 3),
                "Biaya (Rp)": int(round(leg_cost, 0)),
                "Jalur A*": path_str,
                "Google Maps": LOCATION_LINKS.get(dst, "")
            })

        st.dataframe(
            table_data,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Google Maps": st.column_config.LinkColumn("Google Maps", display_text="Buka Pin")
            }
        )

        csv_buffer = io.StringIO()
        writer = csv.DictWriter(csv_buffer, fieldnames=list(table_data[0].keys()))
        writer.writeheader()
        writer.writerows(table_data)

        st.download_button(
            label="Unduh CSV",
            data=csv_buffer.getvalue(),
            file_name="rute_kurir_bbm.csv",
            mime="text/csv"
        )