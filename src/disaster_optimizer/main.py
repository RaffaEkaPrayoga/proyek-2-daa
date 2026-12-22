import sys

from pathlib import Path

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


def print_header(title):
    print("\n" + "=" * 60)
    print(f"{title:^60}")
    print("=" * 60)


def load_dataset():
    project_root = Path(__file__).resolve().parents[2]
    data_directory = project_root / "data"

    print("\nMembaca dataset...")

    loader = DataLoader(data_directory)

    nodes = loader.load_nodes()
    edges = loader.load_edges()
    items = loader.load_items()

    print(f"Jumlah nodes  : {len(nodes)}")
    print(f"Jumlah edges  : {len(edges)}")
    print(f"Jumlah barang : {len(items)}")

    return nodes, edges, items


def show_performance(performance):
    print_header("PERFORMANCE PROFILE")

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

    print(
        f"Kedalaman rekursi: "
        f"{performance['recursion_depth']}"
    )


def optimize_route(nodes, edges):
    print_header("OPTIMASI RUTE PENGIRIMAN")

    print("1. Greedy (Dijkstra)")
    print("2. Divide and Conquer (murni, tanpa Dijkstra)")
    print("3. Divide and Conquer + Dijkstra (pembanding)")
    print("0. Kembali")

    choice = input("\nPilih algoritma: ").strip()

    if choice == "0":
        return

    # Membangun graph
    print("\nMembangun graph...")

    graph_builder = GraphBuilder(directed=False)
    graph = graph_builder.build(nodes, edges)

    start_node = 0

    try:
        destination = int(input("Masukkan node tujuan: "))
    except ValueError:
        print("Input node tujuan harus berupa angka.")
        return

    # Memilih algoritma
    if choice == "1":
        algorithm_name = "Greedy (Dijkstra)"
        algorithm = Dijkstra(graph)
        search_function = algorithm.find_shortest_path

    elif choice == "2":
        algorithm_name = "Divide and Conquer"
        algorithm = DivideAndConquer(graph, nodes)
        search_function = algorithm.find_path

    elif choice == "3":
        algorithm_name = "D&C + Dijkstra"
        algorithm = HybridDivideAndConquer(
            graph, nodes, allow_fallback=False
        )
        search_function = algorithm.find_path

    else:
        print("Pilihan algoritma tidak valid.")
        return

    # Menjalankan algoritma
    print(f"\nMenjalankan {algorithm_name}...")

    try:
        performance = PerformanceMonitor.measure(
            search_function,
            start_node,
            destination
        )

    except ValueError as error:
        print(f"Error: {error}")
        return

    result = performance["result"]

    # Menampilkan hasil
    print_header("HASIL PENCARIAN RUTE")

    print(f"Algoritma   : {algorithm_name}")
    print(f"Node awal   : {start_node}")
    print(f"Node tujuan : {destination}")

    if result["found"]:
        print(f"Jumlah node : {len(result['path'])}")
        print(f"Total cost  : {result['total_cost']}")

        print("\nRute pengiriman:")
        print(" -> ".join(map(str, result["path"])))

    else:
        print("Rute tidak ditemukan.")
        if choice == "3":
            print("Versi hibrida bisa gagal walau rute ada; pakai opsi 2.")
        else:
            print("Kedua node tidak terhubung.")

    show_performance(performance)



def optimize_allocation(items):
    print_header("OPTIMASI PEMILIHAN BARANG BANTUAN")

    print("1. Dynamic Programming")
    print("2. Backtracking")
    print("3. DP hemat memori (untuk HP lapangan)")
    print("0. Kembali")

    choice = input("\nPilih algoritma: ").strip()

    if choice == "0":
        return

    if choice not in ("1", "2", "3"):
        print("Pilihan algoritma tidak valid.")
        return

    try:
        capacity = int(input("\nMasukkan kapasitas kendaraan (kg): "))

        if capacity < 0:
            print("Kapasitas tidak boleh negatif.")
            return

    except ValueError:
        print("Kapasitas harus berupa angka.")
        return

    # Memilih algoritma
    if choice == "1":

        algorithm_name = "Dynamic Programming"
        algorithm = DynamicProgramming(items)
        selected_items = items


    elif choice == "3":
        algorithm_name = "DP hemat memori"
        algorithm = DynamicProgrammingHemat(items)
        selected_items = items

    else:
        algorithm_name = "Backtracking"

        selected_items = items

        # Kedalaman rekursi Backtracking = jumlah barang + 1, sedangkan
        # batas rekursi Python (dan batas tugas) adalah 1.000.
        max_items = sys.getrecursionlimit() - 100

        if len(items) > max_items:
            print("\nPERINGATAN!")
            print(f"Dataset memiliki {len(items)} barang.")
            print(
                "Backtracking rekursif dibatasi sampai "
                f"{max_items} barang (batas rekursi)."
            )

            while True:
                try:
                    item_count = int(
                        input(
                            "Masukkan jumlah barang yang ingin diproses "
                            f"(1-{max_items}): "
                        )
                    )

                    if 1 <= item_count <= max_items:
                        selected_items = items[:item_count]
                        break

                    print(
                        f"Jumlah barang harus antara 1 sampai {max_items}."
                    )

                except ValueError:
                    print("Input harus berupa angka. Coba lagi.")

        use_rules = input(
            "Terapkan aturan partner mandatory/forbidden? (y/n): "
        ).strip().lower() == "y"

        use_bound = input(
            "Pakai pruning bound tambahan? (y/n): "
        ).strip().lower() == "y"

        algorithm = Backtracking(
            selected_items,
            use_bound=use_bound,
            use_constraints=use_rules,
            time_limit_s=10
        )

    # Menjalankan algoritma
    print(f"\nJumlah barang diproses: {len(selected_items)}")
    print(f"Menjalankan {algorithm_name}...")

    try:
        performance = PerformanceMonitor.measure(
            algorithm.solve,
            capacity
        )

    except (ValueError, RecursionError) as error:
        print(f"Terjadi kesalahan: {error}")
        return

    result = performance["result"]

    # Menampilkan hasil
    print_header("HASIL OPTIMASI MUATAN")

    print(f"Algoritma          : {algorithm_name}")
    print(f"Jumlah barang diuji: {len(selected_items)}")
    print(f"Kapasitas kendaraan: {capacity} kg")
    print(f"Jumlah barang dipilih: {len(result['selected_items'])}")
    print(f"Total berat        : {result['total_weight']} kg")
    print(f"Total urgency      : {result['total_urgency']}")
    print(f"Sisa kapasitas     : {result['remaining_capacity']} kg")

    print(
        "Pelanggaran partner: "
        f"{count_partner_violations(result['selected_items'])}"
    )

    print("\nDaftar barang yang dipilih:")

    if result["selected_items"]:

        print("-" * 75)

        for item in result["selected_items"]:
            print(
                f"ID: {item.item_id:<5} "
                f"Kategori: {item.category:<18} "
                f"Berat: {item.weight_kg} kg "
                f"Urgency: {item.urgency_value}"
            )

        print("-" * 75)

    else:
        print("Tidak ada barang yang dipilih.")

    if not result.get("completed", True):
        print(
            "\nBatas waktu 10 detik tercapai: hasil adalah solusi "
            "terbaik sementara, bukan solusi optimal terbukti."
        )

    show_performance(performance)

def main():

    print_header("DISASTER LOGISTICS OPTIMIZER")

    # Membaca dataset
    try:
        nodes, edges, items = load_dataset()

    except Exception as error:
        print(f"\nGagal membaca dataset: {error}")
        return

    # Menu utama
    while True:

        print_header("MENU UTAMA")

        print("1. Optimasi Rute Pengiriman")
        print("2. Optimasi Pemilihan Barang Bantuan")
        print("0. Keluar")

        choice = input("\nPilih menu: ").strip()

        if choice == "1":
            optimize_route(nodes, edges)

        elif choice == "2":
            optimize_allocation(items)

        elif choice == "0":
            print("\nTerima kasih telah menggunakan program.")
            break

        else:
            print("\nPilihan tidak valid. Silakan coba lagi.")


if __name__ == "__main__":
    main()