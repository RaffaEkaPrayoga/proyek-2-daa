from pathlib import Path

from disaster_optimizer.data.data_loader import DataLoader
from disaster_optimizer.data.graph_builder import GraphBuilder
from disaster_optimizer.algorithms.dijkstra import Dijkstra
from disaster_optimizer.utils.performance import PerformanceMonitor


def main():

    print("=" * 55)
    print("       DISASTER LOGISTICS OPTIMIZER")
    print("=" * 55)

    project_root = Path(__file__).resolve().parents[2]

    data_directory = project_root / "data"
    print("\n[1] Membaca dataset...")

    loader = DataLoader(data_directory)
    nodes = loader.load_nodes()
    edges = loader.load_edges()

    print(f"Jumlah nodes : {len(nodes)}")
    print(f"Jumlah edges : {len(edges)}")

    print("\n[2] Membangun graph...")

    graph_builder = GraphBuilder(directed=False)

    graph = graph_builder.build(nodes, edges)

    print(f"Jumlah node dalam graph : {len(graph)}")

    # 3. Input tujuan
    print("\n[3] Pengaturan pencarian rute")

    start_node = 0

    try:
        destination = int(
            input("Masukkan node tujuan: ")
        )
    except ValueError:
        print("Input harus berupa angka.")
        return

    # 4. Menjalankan Dijkstra
    print("\n[4] Menjalankan algoritma Dijkstra...")

    algorithm = Dijkstra(graph)

    try:
        performance = PerformanceMonitor.measure(
            algorithm.find_shortest_path,
            start_node,
            destination
        )
    except ValueError as error:
        print(f"Error: {error}")
        return

    result = performance["result"]

    # 5. Menampilkan hasil
    print("\n" + "=" * 55)
    print("                 HASIL PENCARIAN")
    print("=" * 55)

    if result["found"]:

        print(f"Node awal    : {start_node}")
        print(f"Node tujuan  : {destination}")

        print(f"Jumlah node  : {len(result['path'])}")

        print(f"Total cost   : {result['total_cost']}")

        print("\nRute pengiriman:")

        print(" -> ".join(map(str, result["path"])))

    else:

        print("Rute tidak ditemukan.")
        print("Kedua node mungkin tidak terhubung.")

    print("\n" + "=" * 55)
    print("              PERFORMANCE PROFILE")
    print("=" * 55)

    print(
        f"Waktu eksekusi : "
        f"{performance['execution_time_ms']:.4f} ms"
    )

    print(
        f"Memori saat ini: "
        f"{performance['memory_current_mb']:.4f} MB"
    )

    print(
        f"Peak memory    : "
        f"{performance['memory_peak_mb']:.4f} MB"
    )

    print("=" * 55)


if __name__ == "__main__":
    main()
