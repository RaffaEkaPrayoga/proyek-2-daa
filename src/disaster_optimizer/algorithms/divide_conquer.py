from disaster_optimizer.algorithms.dijkstra import Dijkstra
from disaster_optimizer.utils.performance import RecursionTracker


class DivideAndConquer:

    def __init__(self, graph, nodes, min_partition_size=2):
        self.graph = graph
        self.nodes = nodes
        self.min_partition_size = min_partition_size

        self.node_map = {
            node.node_id: node for node in nodes
        }

        # Tracker kedalaman rekursi
        self.recursion_tracker = RecursionTracker()

    def _shortest_path_in_partition(
        self, node_ids, start, destination
    ):
        node_ids = set(node_ids)

        subgraph = {
            node_id: [
                (neighbor, cost)
                for neighbor, cost in self.graph[node_id]
                if neighbor in node_ids
            ]
            for node_id in node_ids
        }

        if start not in subgraph or destination not in subgraph:
            return None

        result = Dijkstra(subgraph).find_shortest_path(
            start, destination
        )

        if not result["found"]:
            return None

        return result

    def _solve(
        self, node_ids, start, destination, depth=1
    ):
        # Catat kedalaman rekursi saat ini
        self.recursion_tracker.record(depth)

        if start not in node_ids or destination not in node_ids:
            return None

        if start == destination:
            return {
                "found": True,
                "path": [start],
                "total_cost": 0
            }

        if len(node_ids) <= self.min_partition_size:
            return self._shortest_path_in_partition(
                node_ids, start, destination
            )

        sorted_nodes = sorted(
            node_ids,
            key=lambda node_id: self.node_map[node_id].x
        )

        middle = len(sorted_nodes) // 2

        left_nodes = set(sorted_nodes[:middle])
        right_nodes = set(sorted_nodes[middle:])

        if start in left_nodes and destination in left_nodes:
            return self._solve(
                left_nodes, start, destination, depth + 1
            )

        if start in right_nodes and destination in right_nodes:
            return self._solve(
                right_nodes, start, destination, depth + 1
            )

        best_result = None

        for left_node in left_nodes:
            for neighbor, edge_cost in self.graph[left_node]:
                if neighbor not in right_nodes:
                    continue

                left_result = self._shortest_path_in_partition(
                    left_nodes, start, left_node
                )

                if left_result is None:
                    continue

                right_result = self._shortest_path_in_partition(
                    right_nodes, neighbor, destination
                )

                if right_result is None:
                    continue

                total_cost = (
                    left_result["total_cost"]
                    + edge_cost
                    + right_result["total_cost"]
                )

                if (
                    best_result is None
                    or total_cost < best_result["total_cost"]
                ):
                    combined_path = (
                        left_result["path"]
                        + right_result["path"]
                    )

                    best_result = {
                        "found": True,
                        "path": combined_path,
                        "total_cost": total_cost
                    }

        return best_result

    def find_path(self, start, destination):

        # Reset sebelum setiap pengujian
        self.recursion_tracker.reset()

        if start not in self.node_map:
            raise ValueError(
                f"Node awal {start} tidak ditemukan."
            )

        if destination not in self.node_map:
            raise ValueError(
                f"Node tujuan {destination} tidak ditemukan."
            )

        result = self._solve(
            set(self.node_map.keys()),
            start,
            destination
        )

        if result is None:

            print(
                "\nDivide and Conquer tidak menemukan jalur "
                "melalui partisi."
            )
            print(
                "Menggunakan Dijkstra sebagai pencarian cadangan..."
            )

            result = Dijkstra(self.graph).find_shortest_path(
                start, destination
            )

            result["fallback_used"] = True

            return result

        result["fallback_used"] = False

        return result