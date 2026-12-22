from collections import deque
from pathlib import Path
import csv

from disaster_optimizer.data.data_loader import DataLoader
from disaster_optimizer.data.graph_builder import GraphBuilder

from disaster_optimizer.algorithms.dijkstra import Dijkstra
from disaster_optimizer.algorithms.divide_conquer import DivideAndConquer
from disaster_optimizer.algorithms.divide_conquer_hybrid import (
    HybridDivideAndConquer,
)
from disaster_optimizer.models.allocation import count_partner_violations
from disaster_optimizer.algorithms.dynamic_programming import (
    DynamicProgramming,
    DynamicProgrammingHemat,
)
from disaster_optimizer.algorithms.backtracking import Backtracking

from disaster_optimizer.utils.performance import PerformanceMonitor


# Batas waktu pencarian Backtracking (detik), sesuai batas komputer kantor
BACKTRACKING_TIME_LIMIT_S = 10

# Batas kelayakan dari soal
OFFICE_TIME_LIMIT_MS = 10_000
FIELD_TIME_LIMIT_MS = 500
FIELD_MEMORY_LIMIT_MB = 64
RECURSION_LIMIT = 1_000

# Jumlah pengulangan pengukuran waktu (median dilaporkan)
TIMING_RUNS = 5

START_NODE = 0

# Ukuran data sesuai soal. Data ekstrem: seluruh graf (5.000 node,
# 50.000 edge) dan seluruh barang (2.000) dengan truk besar.
CONFIGURATIONS = {
    "1": {
        "name": "Kecil",
        "node_count": 50,
        "edge_count": 50,
        "item_count": 15,
        "capacity": 150,
    },
    "2": {
        "name": "Sedang",
        "node_count": 250,
        "edge_count": None,
        "item_count": 100,
        "capacity": 1000,
    },
    "3": {
        "name": "Besar",
        "node_count": 1000,
        "edge_count": None,
        "item_count": 500,
        "capacity": 5000,
    },
    "4": {
        "name": "Ekstrem",
        "node_count": 5000,
        "edge_count": None,
        "item_count": 2000,
        "capacity": 20000,
    },
}

CSV_FIELDS = [
    "size",
    "algorithm",
    "nodes",
    "edges",
    "items",
    "capacity",
    "destination",
    "runs",
    "time_median_ms",
    "time_min_ms",
    "time_max_ms",
    "memory_peak_mb",
    "recursion_depth",
    "objective_value",
    "status",
    "violations",
    "feasible_office",
    "feasible_field",
]


def select_connected_sample(
    all_nodes,
    all_edges,
    node_count,
    edge_count,
    start_node=0
):
    valid_node_ids = {node.node_id for node in all_nodes}

    if start_node not in valid_node_ids:
        raise ValueError(f"Node awal {start_node} tidak ditemukan.")

    # Membuat adjacency list sementara
    adjacency = {
        node_id: [] for node_id in valid_node_ids
    }

    for edge in all_edges:
        if edge.source not in valid_node_ids:
            continue

        if edge.destination not in valid_node_ids:
            continue

        adjacency[edge.source].append(
            (edge.destination, edge)
        )

        # Mengikuti asumsi graph tidak berarah
        adjacency[edge.destination].append(
            (edge.source, edge)
        )

    # BFS untuk mencari node yang saling terhubung
    visited = {start_node}
    queue = deque([start_node])

    # Edge yang membentuk koneksi BFS
    tree_edges = []

    while queue and len(visited) < node_count:

        current = queue.popleft()

        for neighbor, edge in adjacency[current]:

            if neighbor not in visited:

                visited.add(neighbor)
                queue.append(neighbor)

                tree_edges.append(edge)

                if len(visited) >= node_count:
                    break

    # Mengambil objek node berdasarkan ID hasil BFS
    selected_nodes = [
        node for node in all_nodes
        if node.node_id in visited
    ]

    # Mengambil semua edge yang kedua ujungnya
    # berada dalam kumpulan node terpilih
    candidate_edges = [
        edge for edge in all_edges
        if edge.source in visited
        and edge.destination in visited
    ]

    if edge_count is None:
        selected_edges = candidate_edges

    else:
        # Dahulukan edge pohon BFS agar konektivitas terjaga
        selected_edges = list(tree_edges)

        for edge in candidate_edges:

            if edge not in selected_edges:
                selected_edges.append(edge)

            if len(selected_edges) >= edge_count:
                break

    return selected_nodes, selected_edges

def farthest_node(graph, start_node):
    """Node terjauh (jumlah edge terbanyak) dari start_node.

    Dipakai sebagai tujuan tetap agar hasil dapat diulang dan
    dibandingkan antar algoritma maupun antar ukuran data.
    """
    visited = {start_node}
    queue = deque([start_node])
    last = start_node

    while queue:
        current = queue.popleft()
        last = current

        for neighbor, _ in graph[current]:
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)

    return last


def is_feasible(row_ok, time_ms, memory_mb, depth):
    """Kelayakan terhadap batas kantor dan HP lapangan dari soal."""
    if not row_ok or time_ms is None:
        return False, False

    office = time_ms <= OFFICE_TIME_LIMIT_MS

    field = (
        time_ms <= FIELD_TIME_LIMIT_MS
        and memory_mb <= FIELD_MEMORY_LIMIT_MB
        and depth <= RECURSION_LIMIT
    )

    return office, field


def yes_no(value):
    return "Layak" if value else "Tidak layak"


def build_case(config, all_nodes, all_edges, all_items):
    nodes, edges = select_connected_sample(
        all_nodes=all_nodes,
        all_edges=all_edges,
        node_count=config["node_count"],
        edge_count=config["edge_count"],
        start_node=START_NODE
    )

    graph = GraphBuilder(directed=False).build(nodes, edges)
    items = all_items[:config["item_count"]]

    return nodes, edges, graph, items


def run_case(choice, all_nodes, all_edges, all_items, destination=None):
    """Jalankan seluruh algoritma pada satu ukuran data."""
    config = CONFIGURATIONS[choice]

    nodes, edges, graph, items = build_case(
        config, all_nodes, all_edges, all_items
    )

    if destination is None:
        destination = farthest_node(graph, START_NODE)

    if destination not in graph or destination == START_NODE:
        raise ValueError(
            f"Node tujuan {destination} tidak valid untuk sampel ini."
        )

    capacity = config["capacity"]

    print("\n" + "=" * 60)
    print(f"  UKURAN {config['name'].upper()}")
    print("=" * 60)
    print(f"Node / edge  : {len(nodes)} / {len(edges)}")
    print(f"Barang       : {len(items)}")
    print(f"Kapasitas    : {capacity} kg")
    print(f"Node awal    : {START_NODE}")
    print(f"Node tujuan  : {destination}")

    route_args = (START_NODE, destination)

    algorithms = [
        ("route", "Greedy - Dijkstra",
         Dijkstra(graph).find_shortest_path, route_args),
        ("route", "Divide and Conquer (murni)",
         DivideAndConquer(graph, nodes).find_path, route_args),
        ("route", "D&C + Dijkstra (tambahan)",
         HybridDivideAndConquer(
             graph, nodes, allow_fallback=False
         ).find_path, route_args),
        ("items", "Dynamic Programming (tabel 2D)",
         DynamicProgramming(items).solve, (capacity,)),
        ("items", "DP hemat memori (tambahan)",
         DynamicProgrammingHemat(items).solve, (capacity,)),
        ("items", "Backtracking (pruning kapasitas)",
         Backtracking(items, use_bound=False, use_constraints=False,
                      time_limit_s=BACKTRACKING_TIME_LIMIT_S).solve,
         (capacity,)),
        ("items", "Backtracking + aturan partner",
         Backtracking(items, use_bound=False, use_constraints=True,
                      time_limit_s=BACKTRACKING_TIME_LIMIT_S).solve,
         (capacity,)),
        ("items", "Backtracking + bound (tambahan)",
         Backtracking(items, use_bound=True, use_constraints=False,
                      time_limit_s=BACKTRACKING_TIME_LIMIT_S).solve,
         (capacity,)),
        ("items", "Backtracking + bound + aturan (tambahan)",
         Backtracking(items, use_bound=True, use_constraints=True,
                      time_limit_s=BACKTRACKING_TIME_LIMIT_S).solve,
         (capacity,)),
    ]

    rows = []

    for kind, name, function, args in algorithms:

        row = {
            "size": config["name"],
            "algorithm": name,
            "nodes": len(nodes),
            "edges": len(edges),
            "items": len(items),
            "capacity": capacity,
            "destination": destination,
        }

        print(f"\nMenjalankan {name}...")

        try:
            performance = PerformanceMonitor.measure_repeated(
                function, *args, runs=TIMING_RUNS
            )

        except (ValueError, RecursionError) as error:
            print(f"  Tidak dapat diproses: {error}")

            row.update({
                "status": f"Tidak dapat diproses: {error}",
                "feasible_office": yes_no(False),
                "feasible_field": yes_no(False),
            })
            rows.append(row)
            continue

        result = performance["result"]

        if kind == "route":
            ok = result["found"]
            objective = result["total_cost"] if ok else None
            status = "Berhasil" if ok else "Rute tidak ditemukan"
            label = "Total cost"

        else:
            completed = result.get("completed", True)
            ok = completed
            objective = result["total_urgency"]
            status = (
                "Berhasil" if completed
                else "Batas waktu tercapai (solusi sementara)"
            )
            label = "Total urgency"
            row["violations"] = count_partner_violations(
                result["selected_items"]
            )

        office, field = is_feasible(
            ok,
            performance["time_median_ms"],
            performance["memory_peak_mb"],
            performance["recursion_depth"],
        )

        row.update({
            "runs": performance["runs"],
            "time_median_ms": round(performance["time_median_ms"], 4),
            "time_min_ms": round(performance["time_min_ms"], 4),
            "time_max_ms": round(performance["time_max_ms"], 4),
            "memory_peak_mb": round(performance["memory_peak_mb"], 4),
            "recursion_depth": performance["recursion_depth"],
            "objective_value": objective,
            "status": status,
            "feasible_office": yes_no(office),
            "feasible_field": yes_no(field),
        })
        rows.append(row)

        print(f"  {label:<14}: {objective}")
        print(
            f"  Waktu (median) : {performance['time_median_ms']:.4f} ms "
            f"(min {performance['time_min_ms']:.4f}, "
            f"maks {performance['time_max_ms']:.4f}, "
            f"{performance['runs']}x)"
        )
        print(f"  Peak memory    : {performance['memory_peak_mb']:.4f} MB")
        print(f"  Kedalaman rek. : {performance['recursion_depth']}")
        print(f"  Status         : {status}")
        print(
            f"  Kantor: {yes_no(office)} | HP lapangan: {yes_no(field)}"
        )

    return rows


def write_csv(path, rows):
    path.parent.mkdir(exist_ok=True)

    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file, fieldnames=CSV_FIELDS, extrasaction="ignore"
        )
        writer.writeheader()
        writer.writerows(rows)


def run_benchmark():
    project_root = Path(__file__).resolve().parents[2]
    loader = DataLoader(project_root / "data")
    results_directory = project_root / "results"

    print("=" * 60)
    print("          DISASTER LOGISTICS BENCHMARK")
    print("=" * 60)

    print("\nPilih ukuran data:")

    for key, config in CONFIGURATIONS.items():
        edges = (
            f"{config['edge_count']} edge"
            if config["edge_count"] else "semua edge"
        )
        print(
            f"{key}. {config['name']:<8}: {config['node_count']} node "
            f"({edges}), {config['item_count']} barang, "
            f"kapasitas {config['capacity']} kg"
        )

    print("A. Semua ukuran (tujuan otomatis)")

    choice = input("\nPilihan (1/2/3/4/A): ").strip().upper()

    if choice not in CONFIGURATIONS and choice != "A":
        print("Pilihan tidak valid.")
        return

    print("\n[1] Membaca dataset...")

    all_nodes = loader.load_nodes()
    all_edges = loader.load_edges()
    all_items = loader.load_items()

    if choice == "A":
        all_rows = []

        for key in CONFIGURATIONS:
            rows = run_case(key, all_nodes, all_edges, all_items)
            write_csv(results_directory / f"benchmark_{key}.csv", rows)
            all_rows.extend(rows)

        output_file = results_directory / "benchmark_results.csv"
        write_csv(output_file, all_rows)

    else:
        config = CONFIGURATIONS[choice]
        _, _, graph, _ = build_case(
            config, all_nodes, all_edges, all_items
        )

        default_destination = farthest_node(graph, START_NODE)

        print(
            f"\nTujuan otomatis (node terjauh dari {START_NODE}): "
            f"{default_destination}"
        )

        destination = None

        while True:
            text = input(
                "Masukkan node tujuan (Enter = otomatis): "
            ).strip()

            if text == "":
                destination = default_destination
                break

            try:
                destination = int(text)
            except ValueError:
                print("Node tujuan harus berupa angka.")
                continue

            if destination not in graph or destination == START_NODE:
                print(
                    f"Node {destination} tidak tersedia pada sampel "
                    "pengujian atau sama dengan node awal."
                )
                continue

            break

        rows = run_case(
            choice, all_nodes, all_edges, all_items, destination
        )

        output_file = results_directory / f"benchmark_{choice}.csv"
        write_csv(output_file, rows)

    print("\n" + "=" * 60)
    print("BENCHMARK SELESAI")
    print("=" * 60)
    print(f"Hasil disimpan di: {output_file}")
    print(
        "Catatan: kelayakan HP dihitung dari batas soal pada komputer "
        "yang menjalankan benchmark; perangkat sungguhan bisa lebih lambat."
    )


if __name__ == "__main__":
    run_benchmark()