import streamlit as st
import heapq
import math
import csv
import io
import networkx as nx
import matplotlib.pyplot as plt

# ---------------------------------------------------------
# KONFIGURASI HALAMAN
# ---------------------------------------------------------
st.set_page_config(
    page_title="Sistem Optimasi Rute Kurir",
    page_icon="🚚",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
    <style>
        .stApp {
            background: linear-gradient(180deg, #f1f5f9 0%, #f8fafc 45%, #ffffff 100%);
        }
        .hero-card {
            background: linear-gradient(135deg, #0f172a 0%, #1e293b 65%, #0f766e 100%);
            color: #ffffff;
            padding: 24px 28px;
            border-radius: 16px;
            box-shadow: 0 10px 25px rgba(15, 23, 42, 0.12);
            margin-bottom: 18px;
        }
        .hero-card h1 {
            margin: 0 0 6px 0;
            font-size: 1.85rem;
            color: #ffffff;
        }
        .hero-card p {
            margin: 0;
            color: #cbd5e1;
            font-size: 0.98rem;
        }
        .kpi-card {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-top: 4px solid #0d9488;
            border-radius: 14px;
            padding: 16px 18px;
            box-shadow: 0 4px 12px rgba(15, 23, 42, 0.04);
        }
        .kpi-label {
            font-size: 0.82rem;
            color: #64748b;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }
        .kpi-value {
            font-size: 1.7rem;
            font-weight: 700;
            color: #0f172a;
            margin: 4px 0 2px 0;
        }
        .kpi-sub {
            font-size: 0.82rem;
            color: #475569;
        }
        .route-stepper {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 8px;
            background: #ecfdf5;
            border: 1px solid #a7f3d0;
            padding: 14px 16px;
            border-radius: 12px;
            margin-bottom: 14px;
        }
        .route-node {
            background: #059669;
            color: #ffffff;
            font-weight: 600;
            padding: 5px 12px;
            border-radius: 999px;
            font-size: 0.9rem;
        }
        .route-node.depot {
            background: #dc2626;
        }
        .route-arrow {
            color: #047857;
            font-weight: 700;
        }
        .leg-card {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-left: 4px solid #0d9488;
            border-radius: 10px;
            padding: 10px 14px;
            margin-bottom: 8px;
            font-size: 0.93rem;
        }
        .panel-card {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 14px;
            padding: 16px 18px;
            box-shadow: 0 4px 12px rgba(15, 23, 42, 0.04);
        }
        div[data-testid="stSidebar"] .stMultiSelect span[data-baseweb="tag"] {
            background-color: #0f766e !important;
            color: #ffffff !important;
        }
    </style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# CLASS & ALGORITMA
# ---------------------------------------------------------
class CourierRoutingSystem:
    def __init__(self, graph, positions=None):
        self.graph = graph
        self.positions = positions or {}

    def heuristic(self, node, goal):
        if node not in self.positions or goal not in self.positions:
            return 0.0
        x1, y1 = self.positions[node]
        x2, y2 = self.positions[goal]
        return math.hypot(x2 - x1, y2 - y1)

    def a_star(self, start, goal):
        if start == goal:
            return [start], 0

        open_set = []
        h_start = self.heuristic(start, goal)
        heapq.heappush(open_set, (h_start, 0, start, [start]))
        g_costs = {start: 0}

        while open_set:
            _, g, current, path = heapq.heappop(open_set)

            if current == goal:
                return path, g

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
        total_distance = 0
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

        return route, total_distance, leg_details

# ---------------------------------------------------------
# DATA GRAF & PROFIL BAHAN BAKAR
# ---------------------------------------------------------
CITY_GRAPH = {
    'Depot': {'A': 2, 'B': 5},
    'A': {'Depot': 2, 'B': 1, 'C': 4},
    'B': {'Depot': 5, 'A': 1, 'C': 2, 'D': 7},
    'C': {'A': 4, 'B': 2, 'D': 1, 'E': 3},
    'D': {'B': 7, 'C': 1, 'E': 2},
    'E': {'C': 3, 'D': 2}
}

NODE_POSITIONS = {
    'Depot': (0, 2),
    'A': (2, 3),
    'B': (2, 1),
    'C': (4, 2),
    'D': (6, 1),
    'E': (6, 3)
}

VEHICLE_PROFILES = {
    "Motor Kurir (40 km/L)": 40.0,
    "Mobil Van (12 km/L)": 12.0,
    "Truk Box Kecil (8 km/L)": 8.0,
    "Custom": 25.0
}

routing_system = CourierRoutingSystem(CITY_GRAPH, NODE_POSITIONS)

@st.cache_data
def compute_shortest_path(graph_items, pos_items, u, v):
    graph = {k: dict(v_dict) for k, v_dict in graph_items}
    positions = dict(pos_items)
    system = CourierRoutingSystem(graph, positions)
    return system.a_star(u, v)

def get_shortest_path_and_dist(u, v):
    graph_items = tuple((k, tuple(sorted(v_dict.items()))) for k, v_dict in sorted(CITY_GRAPH.items()))
    pos_items = tuple(sorted(NODE_POSITIONS.items()))
    return compute_shortest_path(graph_items, pos_items, u, v)

def get_shortest_dist(u, v):
    _, d = get_shortest_path_and_dist(u, v)
    return d

# ---------------------------------------------------------
# SIDEBAR
# ---------------------------------------------------------
with st.sidebar:
    st.markdown("### 🚚 Panel Kontrol")
    st.caption("Konfigurasi rute, kendaraan, dan estimasi BBM.")

    all_nodes = list(CITY_GRAPH.keys())
    depot_node = st.selectbox("📍 Titik Depot (Awal & Akhir)", all_nodes, index=0)

    available_destinations = [node for node in all_nodes if node != depot_node]
    if "selected_destinations" not in st.session_state:
        st.session_state.selected_destinations = available_destinations[:3]
    else:
        st.session_state.selected_destinations = [
            n for n in st.session_state.selected_destinations if n in available_destinations
        ]

    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        if st.button("Pilih Semua", use_container_width=True):
            st.session_state.selected_destinations = available_destinations
            st.rerun()
    with col_btn2:
        if st.button("Reset", use_container_width=True):
            st.session_state.selected_destinations = []
            st.rerun()

    selected_destinations = st.multiselect(
        "📦 Lokasi Tujuan Pengiriman",
        options=available_destinations,
        key="selected_destinations"
    )

    st.divider()
    st.markdown("### ⛽ Pengaturan Bahan Bakar")
    vehicle_type = st.selectbox("Jenis Kendaraan", list(VEHICLE_PROFILES.keys()), index=0)

    if "last_vehicle_type" not in st.session_state or st.session_state.last_vehicle_type != vehicle_type:
        st.session_state.last_vehicle_type = vehicle_type
        st.session_state.fuel_efficiency = VEHICLE_PROFILES[vehicle_type]

    fuel_efficiency = st.number_input(
        "Konsumsi BBM (km / liter)",
        min_value=0.1,
        step=0.5,
        key="fuel_efficiency"
    )

    unit_to_km = st.number_input(
        "Faktor Konversi (km / unit)",
        min_value=0.1,
        value=1.0,
        step=0.5
    )

    fuel_price = st.number_input(
        "Harga BBM per Liter (Rp)",
        min_value=0,
        value=10000,
        step=500
    )

    tank_capacity = st.number_input(
        "Batas Tangki / Budget (L, 0 = bebas)",
        min_value=0.0,
        value=0.0,
        step=1.0
    )

    st.divider()
    st.caption("Greedy menentukan urutan stop • A* mencari jalur terpendek • BBM dihitung dari total km.")

# ---------------------------------------------------------
# HERO HEADER
# ---------------------------------------------------------
st.markdown("""
    <div class="hero-card">
        <h1>🚚 Sistem Optimasi Rute Kurir</h1>
        <p>Penjadwalan urutan kiriman (Greedy), navigasi jalur fisik terpendek (A*), serta estimasi konsumsi & biaya BBM.</p>
    </div>
""", unsafe_allow_html=True)

if not selected_destinations:
    st.warning("⚠️ Pilih minimal satu lokasi tujuan pengiriman di panel kontrol sebelah kiri.")
else:
    route, total_dist, legs = routing_system.greedy_tsp_route(
        depot_node, selected_destinations, get_shortest_dist
    )

    total_km = total_dist * unit_to_km
    total_fuel_liters = total_km / fuel_efficiency
    total_fuel_cost = total_fuel_liters * fuel_price

    # KPI Cards
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(f"""
            <div class="kpi-card">
                <div class="kpi-label">Total Jarak</div>
                <div class="kpi-value">{total_km:.1f} km</div>
                <div class="kpi-sub">{total_dist} unit graf • {len(legs)} segmen</div>
            </div>
        """, unsafe_allow_html=True)
    with c2:
        st.markdown(f"""
            <div class="kpi-card" style="border-top-color:#0284c7;">
                <div class="kpi-label">Estimasi BBM</div>
                <div class="kpi-value">{total_fuel_liters:.2f} L</div>
                <div class="kpi-sub">Efisiensi {fuel_efficiency:.1f} km/L</div>
            </div>
        """, unsafe_allow_html=True)
    with c3:
        st.markdown(f"""
            <div class="kpi-card" style="border-top-color:#d97706;">
                <div class="kpi-label">Estimasi Biaya BBM</div>
                <div class="kpi-value">Rp {total_fuel_cost:,.0f}</div>
                <div class="kpi-sub">@ Rp {fuel_price:,.0f} / liter</div>
            </div>
        """, unsafe_allow_html=True)
    with c4:
        st.markdown(f"""
            <div class="kpi-card" style="border-top-color:#6366f1;">
                <div class="kpi-label">Lokasi Tujuan</div>
                <div class="kpi-value">{len(selected_destinations)} Titik</div>
                <div class="kpi-sub">Depot: {depot_node}</div>
            </div>
        """, unsafe_allow_html=True)

    if tank_capacity > 0 and total_fuel_liters > tank_capacity:
        selisih = total_fuel_liters - tank_capacity
        st.error(f"⚠️ Estimasi BBM ({total_fuel_liters:.2f} L) melebihi batas/budget ({tank_capacity:.2f} L) sebesar {selisih:.2f} L.")

    st.write("")
    tab1, tab2 = st.tabs(["🗺️ Visualisasi & Urutan Rute", "📋 Rincian Segmen & Export"])

    with tab1:
        col_left, col_right = st.columns([1.15, 1])

        with col_left:
            st.markdown('<div class="panel-card">', unsafe_allow_html=True)
            st.subheader("Urutan Rute Kunjungan")

            chips = []
            for idx, node in enumerate(route):
                cls = "route-node depot" if node == depot_node else "route-node"
                chips.append(f'<span class="{cls}">{node}</span>')
                if idx < len(route) - 1:
                    chips.append('<span class="route-arrow">➔</span>')
            st.markdown(f'<div class="route-stepper">{"".join(chips)}</div>', unsafe_allow_html=True)

            st.markdown("#### Ringkasan per Segmen")
            for idx, (src, dst, d) in enumerate(legs, 1):
                leg_km = d * unit_to_km
                leg_fuel = leg_km / fuel_efficiency
                leg_cost = leg_fuel * fuel_price
                st.markdown(f"""
                    <div class="leg-card">
                        <strong>{idx}. {src} ➔ {dst}</strong><br>
                        <span style="color:#475569;">Jarak: <b>{leg_km:.1f} km</b> ({d} unit) • BBM: <b>{leg_fuel:.2f} L</b> • Biaya: <b>Rp {leg_cost:,.0f}</b></span>
                    </div>
                """, unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)

        with col_right:
            st.markdown('<div class="panel-card">', unsafe_allow_html=True)
            st.subheader("Peta Jaringan")

            G = nx.Graph()
            for node, neighbors in CITY_GRAPH.items():
                for neighbor, weight in neighbors.items():
                    G.add_edge(node, neighbor, weight=weight)

            fig, ax = plt.subplots(figsize=(6.2, 4.6))
            fig.patch.set_facecolor('#ffffff')
            ax.set_facecolor('#ffffff')

            nx.draw_networkx_edges(G, NODE_POSITIONS, width=1.4, alpha=0.35, edge_color='#94a3b8', ax=ax)
            edge_labels = nx.get_edge_attributes(G, 'weight')
            nx.draw_networkx_edge_labels(G, NODE_POSITIONS, edge_labels=edge_labels, font_size=8.5, ax=ax)

            route_edges = set()
            for i in range(len(route) - 1):
                path, _ = get_shortest_path_and_dist(route[i], route[i + 1])
                if path:
                    for j in range(len(path) - 1):
                        route_edges.add(tuple(sorted((path[j], path[j + 1]))))

            nx.draw_networkx_edges(G, NODE_POSITIONS, edgelist=list(route_edges), width=3.5, edge_color='#059669', ax=ax)
            nx.draw_networkx_nodes(G, NODE_POSITIONS, node_size=650, node_color='#e2e8f0', edgecolors='#64748b', linewidths=1.2, ax=ax)
            nx.draw_networkx_nodes(G, NODE_POSITIONS, nodelist=selected_destinations, node_size=700, node_color='#f59e0b', edgecolors='#b45309', linewidths=1.5, ax=ax)
            nx.draw_networkx_nodes(G, NODE_POSITIONS, nodelist=[depot_node], node_size=820, node_color='#ef4444', edgecolors='#991b1b', linewidths=1.8, ax=ax)
            nx.draw_networkx_labels(G, NODE_POSITIONS, font_size=9.5, font_weight='bold', font_color='#0f172a', ax=ax)

            ax.set_xlim(-0.8, 6.9)
            ax.set_ylim(0.2, 3.8)
            plt.axis('off')
            plt.tight_layout()
            st.pyplot(fig)
            plt.close(fig)

            st.caption("🔴 Depot  •  🟠 Tujuan terpilih  •  🟢 Jalur aktif A*")
            st.markdown('</div>', unsafe_allow_html=True)

    with tab2:
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        st.subheader("Detail Tabel Segmen & Jalur A*")

        table_data = []
        for idx, (src, dst, d) in enumerate(legs, 1):
            path, _ = get_shortest_path_and_dist(src, dst)
            path_str = " ➔ ".join(path) if path else "-"
            leg_km = d * unit_to_km
            leg_fuel = leg_km / fuel_efficiency
            leg_cost = leg_fuel * fuel_price
            table_data.append({
                "Segmen": idx,
                "Asal": src,
                "Tujuan": dst,
                "Jarak (Unit)": d,
                "Jarak (km)": round(leg_km, 2),
                "BBM (L)": round(leg_fuel, 3),
                "Biaya (Rp)": round(leg_cost, 0),
                "Jalur A*": path_str
            })

        st.dataframe(table_data, use_container_width=True, hide_index=True)

        csv_buffer = io.StringIO()
        writer = csv.DictWriter(csv_buffer, fieldnames=list(table_data[0].keys()))
        writer.writeheader()
        writer.writerows(table_data)

        st.download_button(
            label="⬇️ Unduh Rincian Rute (CSV)",
            data=csv_buffer.getvalue(),
            file_name="rute_kurir_bbm.csv",
            mime="text/csv"
        )
        st.markdown('</div>', unsafe_allow_html=True)