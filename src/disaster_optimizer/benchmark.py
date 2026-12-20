from collections import deque
from pathlib import Path
import csv

from disaster_optimizer.data.data_loader import DataLoader
from disaster_optimizer.data.graph_builder import GraphBuilder

from disaster_optimizer.algorithms.dijkstra import Dijkstra
from disaster_optimizer.algorithms.divide_conquer import DivideAndConquer
from disaster_optimizer.algorithms.dynamic_programming import DynamicProgramming
from disaster_optimizer.algorithms.backtracking import Backtracking

from disaster_optimizer.utils.performance import PerformanceMonitor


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

def run_benchmark():
    project_root = Path(__file__).resolve().parents[2]
    data_directory = project_root / "data"

    loader = DataLoader(data_directory)

    print("=" * 60)
    print("          DISASTER LOGISTICS BENCHMARK")
    print("=" * 60)

    # Memilih ukuran pengujian
    print("\nPilih ukuran data:")
    print("1. Kecil  : 50 node, 15 barang, kapasitas 150 kg")
    print("2. Sedang : 250 node, 100 barang, kapasitas 1000 kg")
    print("3. Besar  : 1000 node, 500 barang, kapasitas 5000 kg")

    choice = input("\nPilihan (1/2/3): ").strip()

    configurations = {
        "1": {
            "node_count": 50,
            "edge_count": 50,
            "item_count": 15,
            "capacity": 150
        },
        "2": {
            "node_count": 250,
            "edge_count": None,
            "item_count": 100,
            "capacity": 1000
        },
        "3": {
            "node_count": 1000,
            "edge_count": None,
            "item_count": 500,
            "capacity": 5000
        }
    }

    if choice not in configurations:
        print("Pilihan tidak valid.")
        return

    config = configurations[choice]

    # Membaca dataset
    print("\n[1] Membaca dataset...")

    all_nodes = loader.load_nodes()
    all_edges = loader.load_edges()
    all_items = loader.load_items()

    nodes = all_nodes[:config["node_count"]]
    node_ids = {node.node_id for node in nodes}

    # Mengambil edges yang kedua ujungnya termasuk node terpilih
    nodes, valid_edges = select_connected_sample(
        all_nodes=all_nodes,
        all_edges=all_edges,
        node_count=config["node_count"],
        edge_count=config["edge_count"],
        start_node=0
    )

    items = all_items[:config["item_count"]]

    print(f"Jumlah node  : {len(nodes)}")
    print(f"Jumlah edge  : {len(valid_edges)}")
    print(f"Jumlah barang: {len(items)}")
    print(f"Kapasitas    : {config['capacity']} kg")

    # Membangun graph
    print("\n[2] Membangun graph...")

    graph = GraphBuilder(directed=False).build(
        nodes, valid_edges
    )

    
    start_node = 0

    # Menampilkan daftar node yang tersedia
    available_nodes = sorted(graph.keys())

    print("\nNode yang tersedia dalam dataset:")
    print(f"Jumlah node tersedia: {len(available_nodes)}")
    print(f"ID node terkecil    : {min(available_nodes)}")
    print(f"ID node terbesar    : {max(available_nodes)}")

    print("\nBeberapa ID node yang tersedia:")
    print(available_nodes[:30])

    # Meminta input sampai valid
    while True:

        try:
            destination = int(
                input("\nMasukkan node tujuan: ")
            )

            if destination not in graph:
                print(
                    f"Node {destination} tidak tersedia "
                    "dalam sampel pengujian."
                )
                continue

            if destination == start_node:
                print("Node tujuan tidak boleh sama dengan node awal.")
                continue

            break

        except ValueError:
            print("Node tujuan harus berupa angka.")

    print(f"\nNode awal   : {start_node}")
    print(f"Node tujuan : {destination}")


    results = []

    # Pengujian algoritma rute
    print("\n[3] Pengujian algoritma rute...")

    routing_algorithms = [
        ("Greedy - Dijkstra",
         Dijkstra(graph).find_shortest_path),

        ("Divide and Conquer",
         DivideAndConquer(graph, nodes).find_path)
    ]

    for name, function in routing_algorithms:
        print(f"\nMenjalankan {name}...")

        try:
            performance = PerformanceMonitor.measure(
                function, start_node, destination
            )

            result = performance["result"]
            fallback_used = result.get("fallback_used", False)

            if fallback_used:
                print("Metode          : Dijkstra (fallback)")
            else:
                print(f"Metode          : {name}")

            print(f"Rute ditemukan : {result['found']}")
            print(f"Total cost     : {result['total_cost']}")
            print(f"Waktu          : {performance['execution_time_ms']:.4f} ms")
            print(f"Peak memory    : {performance['memory_peak_mb']:.4f} MB")

            results.append({
                "algorithm": name,
                "execution_time_ms": performance["execution_time_ms"],
                "memory_peak_mb": performance["memory_peak_mb"],
                "recursion_depth": performance["recursion_depth"],
                "objective_value": result["total_cost"],
                "status": (
                    "Berhasil (fallback Dijkstra)" if fallback_used
                    else "Berhasil" if result["found"]
                    else "Tidak ditemukan"
                ),
                "fallback_used": fallback_used
            })

        except Exception as error:
            print(f"Terjadi kesalahan: {error}")

    # Pengujian algoritma pemilihan barang
    print("\n[4] Pengujian algoritma pemilihan barang...")

    allocation_algorithms = [
        ("Dynamic Programming", DynamicProgramming(items).solve)
    ]

    # Untuk sementara, batasi pengujian sampai 20 barang.
    if len(items) <= 20:
        allocation_algorithms.append(
            ("Backtracking", Backtracking(items).solve)
        )
    else:
        print(
            "Backtracking dilewati: jumlah barang lebih dari 20 "
            "untuk menghindari waktu eksekusi yang terlalu lama."
        )

    for name, function in allocation_algorithms:
        print(f"\nMenjalankan {name}...")

        try:
            performance = PerformanceMonitor.measure(
                function, config["capacity"]
            )

            result = performance["result"]

            print(f"Jumlah barang  : {len(result['selected_items'])}")
            print(f"Total berat    : {result['total_weight']} kg")
            print(f"Total urgency  : {result['total_urgency']}")
            print(f"Waktu          : {performance['execution_time_ms']:.4f} ms")
            print(f"Peak memory    : {performance['memory_peak_mb']:.4f} MB")

            results.append({
                "algorithm": name,
                "execution_time_ms": performance["execution_time_ms"],
                "memory_peak_mb": performance["memory_peak_mb"],
                "objective_value": result["total_urgency"],
                "recursion_depth": performance["recursion_depth"],
                "status": "Berhasil",
                "fallback_used": False
            })

        except Exception as error:
            print(f"Terjadi kesalahan: {error}")

    # Menyimpan hasil benchmark
    results_directory = project_root / "results"
    results_directory.mkdir(exist_ok=True)

    output_file = results_directory / f"benchmark_{choice}.csv"

    with open(output_file, "w", newline="", encoding="utf-8") as file:
        fieldnames = [
            "algorithm",
            "execution_time_ms",
            "memory_peak_mb",
            "recursion_depth",
            "objective_value",
            "status",
            "fallback_used"
        ]

        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print("\n" + "=" * 60)
    print("BENCHMARK SELESAI")
    print("=" * 60)
    print(f"Hasil disimpan di: {output_file}")


if __name__ == "__main__":
    run_benchmark()