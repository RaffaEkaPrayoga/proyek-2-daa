# Sweep ukuran data untuk analisis teoritis vs empiris.
import csv
import time
from pathlib import Path

from disaster_optimizer.algorithms.backtracking import Backtracking
from disaster_optimizer.algorithms.dijkstra import Dijkstra
from disaster_optimizer.algorithms.divide_conquer import DivideAndConquer
from disaster_optimizer.algorithms.dynamic_programming import (
    DynamicProgramming,
)
from disaster_optimizer.benchmark import (
    START_NODE,
    farthest_node,
    select_connected_sample,
)
from disaster_optimizer.data.data_loader import DataLoader
from disaster_optimizer.data.graph_builder import GraphBuilder
from disaster_optimizer.utils.performance import PerformanceMonitor

ROUTING_NODE_COUNTS = [250, 500, 1000, 2000, 3000, 4000, 5000]

DP_ITEM_COUNTS = [100, 250, 500, 1000, 2000]
DP_CAPACITIES = [1000, 5000, 10000, 20000]

BT_ITEM_COUNTS = [8, 10, 12, 14, 16, 18, 20, 22, 24, 25, 26, 27, 28, 29, 30, 31, 32]
BT_TIME_LIMIT_S = 30

# Uji batas memori HP: N = 2000 dengan W di sekitar batas
DP_BOUNDARY = [(2000, 5000), (2000, 5500), (2000, 6000)]

FIELDS = [
    "group", "algorithm", "n_items", "capacity", "nodes", "edges",
    "time_median_ms", "memory_peak_mb", "recursion_depth",
    "nodes_visited", "completed", "found", "objective_value",
]


def sweep_routing(all_nodes, all_edges):
    rows = []

    for count in ROUTING_NODE_COUNTS:
        nodes, edges = select_connected_sample(
            all_nodes, all_edges, count, None, START_NODE
        )
        graph = GraphBuilder(directed=False).build(nodes, edges)
        destination = farthest_node(graph, START_NODE)

        algorithms = [
            ("Dijkstra", Dijkstra(graph).find_shortest_path),
            ("Divide and Conquer", DivideAndConquer(graph, nodes).find_path),
        ]

        for name, function in algorithms:
            perf = PerformanceMonitor.measure_repeated(
                function, START_NODE, destination, runs=7
            )
            result = perf["result"]

            algorithm = function.__self__
            rows.append({
                "nodes_visited": algorithm.edge_checks,
                "group": "routing",
                "algorithm": name,
                "nodes": len(nodes),
                "edges": len(edges),
                "time_median_ms": perf["time_median_ms"],
                "memory_peak_mb": perf["memory_peak_mb"],
                "recursion_depth": perf["recursion_depth"],
                "found": result["found"],
                "objective_value": (
                    result["total_cost"] if result["found"] else ""
                ),
            })
            print(f"  rute {name:<20} V={len(nodes):5d} E={len(edges):6d} "
                  f"{perf['time_median_ms']:9.3f} ms")

    return rows


def sweep_dp(all_items):
    rows = []
    grid = [(n, w) for n in DP_ITEM_COUNTS for w in DP_CAPACITIES]

    for n, capacity in grid + DP_BOUNDARY:
        perf = PerformanceMonitor.measure_repeated(
            DynamicProgramming(all_items[:n]).solve, capacity, runs=5
        )
        rows.append({
            "group": "dp",
            "algorithm": "Dynamic Programming",
            "n_items": n,
            "capacity": capacity,
            "time_median_ms": perf["time_median_ms"],
            "memory_peak_mb": perf["memory_peak_mb"],
            "recursion_depth": perf["recursion_depth"],
            "objective_value": perf["result"]["total_urgency"],
        })
        print(f"  DP n={n} W={capacity} {perf['time_median_ms']:.2f} ms "
              f"{perf['memory_peak_mb']:.2f} MB")

    return rows


def sweep_backtracking(all_items):
    rows = []

    for n in BT_ITEM_COUNTS:
        algorithm = Backtracking(all_items[:n], time_limit_s=BT_TIME_LIMIT_S)

        start = time.perf_counter()
        result = algorithm.solve(10 * n)
        elapsed_ms = (time.perf_counter() - start) * 1000

        rows.append({
            "group": "backtracking",
            "algorithm": "Backtracking",
            "n_items": n,
            "capacity": 10 * n,
            "time_median_ms": elapsed_ms,
            "recursion_depth": algorithm.recursion_tracker.max_depth,
            "nodes_visited": result["nodes_visited"],
            "completed": result["completed"],
            "objective_value": result["total_urgency"],
        })
        print(f"  BT n={n:3d} {elapsed_ms:10.2f} ms "
              f"{result['nodes_visited']:9d} node "
              f"selesai={result['completed']}")

        if not result["completed"]:
            break

    return rows


def run_scaling():
    project_root = Path(__file__).resolve().parents[2]
    loader = DataLoader(project_root / "data")

    all_nodes = loader.load_nodes()
    all_edges = loader.load_edges()
    all_items = loader.load_items()

    rows = []

    print("[1] Rute (Dijkstra vs Divide and Conquer)")
    rows += sweep_routing(all_nodes, all_edges)

    print("[2] Dynamic Programming")
    rows += sweep_dp(all_items)

    print("[3] Backtracking")
    rows += sweep_backtracking(all_items)

    output = project_root / "results" / "scaling_results.csv"
    output.parent.mkdir(exist_ok=True)

    with open(output, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS, restval="")
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nHasil disimpan di: {output}")


if __name__ == "__main__":
    run_scaling()