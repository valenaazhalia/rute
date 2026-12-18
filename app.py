import streamlit as st
import heapq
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

# Styling tambahan agar tampilan lebih bersih
st.markdown("""
    <style>
        .main {
            background-color: #f8f9fa;
        }
        .stMetric {
            background-color: #ffffff;
            padding: 15px;
            border-radius: 8px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }
    </style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# CLASS & ALGORITMA
# ---------------------------------------------------------
class CourierRoutingSystem:
    def __init__(self, graph, heuristics=None):
        self.graph = graph
        self.heuristics = heuristics or {}

    def a_star(self, start, goal):
        if start == goal:
            return [start], 0

        open_set = []
        # Gunakan heuristik 0 jika goal bukan E agar tetap admissible untuk pasangan bebas
        h_start = self.heuristics.get(start, 0) if goal == 'E' else 0
        heapq.heappush(open_set, (h_start, 0, start, [start]))
        g_costs = {start: 0}

        while open_set:
            f, g, current, path = heapq.heappop(open_set)

            if current == goal:
                return path, g

            if current not in self.graph:
                continue

            for neighbor, weight in self.graph[current].items():
                tentative_g = g + weight
                if neighbor not in g_costs or tentative_g < g_costs[neighbor]:
                    g_costs[neighbor] = tentative_g
                    h_neighbor = self.heuristics.get(neighbor, 0) if goal == 'E' else 0
                    f_cost = tentative_g + h_neighbor
                    heapq.heappush(open_set, (f_cost, tentative_g, neighbor, path + [neighbor]))

        return None, float('inf')

    def greedy_tsp_route(self, depot, destinations, distance_matrix):
        unvisited = set(destinations)
        current_location = depot
        route = [depot]
        total_distance = 0
        leg_details = []

        while unvisited:
            next_stop = min(unvisited, key=lambda loc: distance_matrix(current_location, loc))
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
# DATA GRAF PERCOBAAN & PROFIL BAHAN BAKAR
# ---------------------------------------------------------
CITY_GRAPH = {
    'Depot': {'A': 2, 'B': 5},
    'A': {'Depot': 2, 'B': 1, 'C': 4},
    'B': {'Depot': 5, 'A': 1, 'C': 2, 'D': 7},
    'C': {'A': 4, 'B': 2, 'D': 1, 'E': 3},
    'D': {'B': 7, 'C': 1, 'E': 2},
    'E': {'C': 3, 'D': 2}
}

HEURISTICS = {
    'Depot': 6, 'A': 5, 'B': 3, 'C': 2, 'D': 1, 'E': 0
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
    "Motor Kurir (40 unit/L)": 40.0,
    "Mobil Van (12 unit/L)": 12.0,
    "Truk Box Kecil (8 unit/L)": 8.0,
    "Custom": None
}

routing_system = CourierRoutingSystem(CITY_GRAPH, HEURISTICS)

@st.cache_data
def get_shortest_path_and_dist(u, v):
    if u == v:
        return [u], 0
    return routing_system.a_star(u, v)

def get_shortest_dist(u, v):
    _, d = get_shortest_path_and_dist(u, v)
    return d

# ---------------------------------------------------------
# SIDEBAR
# ---------------------------------------------------------
with st.sidebar:
    st.image("https://img.icons8.com/color/96/delivery-scooter.png", width=64)
    st.title("Panel Kontrol")
    st.markdown("Konfigurasi parameter pengiriman kurir.")

    st.markdown("---")
    all_nodes = list(CITY_GRAPH.keys())
    depot_node = st.selectbox("📍 Titik Depot (Awal & Akhir)", all_nodes, index=0)

    available_destinations = [node for node in all_nodes if node != depot_node]
    selected_destinations = st.multiselect(
        "📦 Lokasi Tujuan Pengiriman",
        options=available_destinations,
        default=available_destinations[:3]
    )

    st.markdown("---")
    st.subheader("⛽ Pengaturan Bahan Bakar")
    vehicle_type = st.selectbox("Jenis Kendaraan", list(VEHICLE_PROFILES.keys()), index=0)

    default_efficiency = VEHICLE_PROFILES[vehicle_type]
    if default_efficiency is None:
        fuel_efficiency = st.number_input(
            "Konsumsi BBM (jarak per liter)",
            min_value=0.1,
            value=25.0,
            step=0.5
        )
    else:
        fuel_efficiency = st.number_input(
            "Konsumsi BBM (jarak per liter)",
            min_value=0.1,
            value=default_efficiency,
            step=0.5
        )

    fuel_price = st.number_input(
        "Harga BBM per Liter (Rp)",
        min_value=0,
        value=10000,
        step=500
    )

    st.markdown("---")
    st.info(
        "**Tentang Sistem:**\n"
        "- **Greedy (Nearest Neighbor):** Menentukan urutan kunjungan optimal antar titik.\n"
        "- **Algoritma A\*:** Menghitung jalur fisik terpendek antar dua lokasi.\n"
        "- **Estimasi BBM:** `Jarak / Konsumsi BBM`."
    )

# ---------------------------------------------------------
# MAIN CONTENT UI
# ---------------------------------------------------------
st.title("🚚 Sistem Optimasi Rute Kurir")
st.markdown("Solusi cerdas penjadwalan urutan kiriman dan navigasi jalur terpendek menggunakan kombinasi algoritma **Greedy** dan **A\***.")
st.markdown("---")

if not selected_destinations:
    st.warning("⚠️ Silakan pilih minimal satu lokasi tujuan pengiriman melalui panel samping (sidebar).")
else:
    route, total_dist, legs = routing_system.greedy_tsp_route(
        depot_node, selected_destinations, get_shortest_dist
    )

    total_fuel_liters = total_dist / fuel_efficiency
    total_fuel_cost = total_fuel_liters * fuel_price

    # Baris Metrik Ringkasan (KPI)
    col_m1, col_m2, col_m3, col_m4 = st.columns(4)
    with col_m1:
        st.metric(label="Total Jarak Perjalanan", value=f"{total_dist} Unit")
    with col_m2:
        st.metric(label="Estimasi Bahan Bakar", value=f"{total_fuel_liters:.2f} L")
    with col_m3:
        st.metric(label="Estimasi Biaya BBM", value=f"Rp {total_fuel_cost:,.0f}")
    with col_m4:
        st.metric(label="Jumlah Lokasi Tujuan", value=f"{len(selected_destinations)} Titik")

    st.markdown("---")

    tab1, tab2 = st.tabs(["🗺️ Peta Visualisasi & Urutan Rute", "📋 Detail Tabel & Jalur A*"])

    with tab1:
        col_view1, col_view2 = st.columns([1.2, 1])

        with col_view1:
            st.subheader("Urutan Rute Kunjungan")
            route_display = " ➔ ".join([f"**{node}**" for node in route])
            st.success(route_display)

            st.markdown("#### Ringkasan Jalur & BBM")
            for idx, (src, dst, d) in enumerate(legs, 1):
                leg_fuel = d / fuel_efficiency
                leg_cost = leg_fuel * fuel_price
                st.markdown(
                    f"{idx}. Dari **{src}** ke **{dst}** — Jarak: `{d}` unit | "
                    f"BBM: `{leg_fuel:.2f} L` (Rp {leg_cost:,.0f})"
                )

        with col_view2:
            st.subheader("Peta Jaringan")
            G = nx.Graph()
            for node, neighbors in CITY_GRAPH.items():
                for neighbor, weight in neighbors.items():
                    G.add_edge(node, neighbor, weight=weight)

            fig, ax = plt.subplots(figsize=(6, 4.5))

            nx.draw_networkx_nodes(G, NODE_POSITIONS, node_size=600, node_color='#e2e8f0', ax=ax)
            nx.draw_networkx_labels(G, NODE_POSITIONS, font_size=10, font_weight='bold', font_color='#1e293b', ax=ax)
            nx.draw_networkx_edges(G, NODE_POSITIONS, width=1, alpha=0.3, edge_color='#94a3b8', ax=ax)

            edge_labels = nx.get_edge_attributes(G, 'weight')
            nx.draw_networkx_edge_labels(G, NODE_POSITIONS, edge_labels=edge_labels, font_size=8, ax=ax)

            nx.draw_networkx_nodes(G, NODE_POSITIONS, nodelist=[depot_node], node_color='#ef4444', node_size=700, ax=ax)
            nx.draw_networkx_nodes(G, NODE_POSITIONS, nodelist=selected_destinations, node_color='#f59e0b', node_size=600, ax=ax)

            route_edges = []
            for i in range(len(route) - 1):
                path, _ = get_shortest_path_and_dist(route[i], route[i+1])
                for j in range(len(path) - 1):
                    route_edges.append((path[j], path[j+1]))

            nx.draw_networkx_edges(G, NODE_POSITIONS, edgelist=route_edges, width=3, edge_color='#10b981', ax=ax)

            plt.axis('off')
            plt.tight_layout()
            st.pyplot(fig)
            plt.close(fig)

    with tab2:
        st.subheader("Rincian Segmen, Jalur Fisik (A*), & Bahan Bakar")
        st.markdown("Tabel ini merinci jalur detail, estimasi BBM, dan biaya per segmen perpindahan.")

        table_data = []
        for src, dst, d in legs:
            path, _ = get_shortest_path_and_dist(src, dst)
            path_str = " ➔ ".join(path)
            leg_fuel = d / fuel_efficiency
            leg_cost = leg_fuel * fuel_price
            table_data.append({
                "Titik Asal": src,
                "Titik Tujuan": dst,
                "Jarak Segmen": d,
                "BBM (Liter)": round(leg_fuel, 3),
                "Estimasi Biaya (Rp)": round(leg_cost, 0),
                "Jalur Terpendek (A*)": path_str
            })

        st.dataframe(table_data, use_container_width=True)