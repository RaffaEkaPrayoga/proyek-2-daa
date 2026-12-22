import heapq
from collections import defaultdict

from disaster_optimizer.algorithms.dijkstra import Dijkstra
from disaster_optimizer.utils.performance import RecursionTracker


class HybridDivideAndConquer:
    def __init__(
        self, graph, nodes, min_partition_size=2, allow_fallback=True
    ):
        self.graph = graph
        self.nodes = nodes
        self.min_partition_size = min_partition_size
        self.allow_fallback = allow_fallback

        self.node_map = {node.node_id: node for node in nodes}

        self.reverse_graph = defaultdict(list)
        for u, neighbors in graph.items():
            for v, cost in neighbors:
                self.reverse_graph[v].append((u, cost))

        self.recursion_tracker = RecursionTracker()

    def _dijkstra_all(self, node_ids, source, reverse=False):
        adjacency = self.reverse_graph if reverse else self.graph

        distances = {source: 0}
        previous = {source: None}
        queue = [(0, source)]

        while queue:
            current_cost, u = heapq.heappop(queue)

            if current_cost > distances[u]:
                continue

            for v, edge_cost in adjacency.get(u, ()):
                if v not in node_ids:
                    continue

                new_cost = current_cost + edge_cost

                if new_cost < distances.get(v, float("inf")):
                    distances[v] = new_cost
                    previous[v] = u
                    heapq.heappush(queue, (new_cost, v))

        return distances, previous

    @staticmethod
    def _trace(previous, node):
        """Ikuti pointer previous dari node sampai sumber."""
        path = []
        while node is not None:
            path.append(node)
            node = previous[node]
        return path

    def _shortest_path_in_partition(self, node_ids, start, destination):
        distances, previous = self._dijkstra_all(node_ids, start)

        if destination not in distances:
            return None

        path = self._trace(previous, destination)
        path.reverse()

        return {
            "found": True,
            "path": path,
            "total_cost": distances[destination],
        }

    def _solve(self, node_ids, start, destination, depth=1):
        self.recursion_tracker.record(depth)

        if start not in node_ids or destination not in node_ids:
            return None

        if start == destination:
            return {"found": True, "path": [start], "total_cost": 0}

        # Base case: partisi cukup kecil
        if len(node_ids) <= self.min_partition_size:
            return self._shortest_path_in_partition(
                node_ids, start, destination
            )

        # DIVIDE
        sorted_nodes = sorted(
            node_ids, key=lambda node_id: self.node_map[node_id].x
        )
        middle = len(sorted_nodes) // 2

        left_nodes = set(sorted_nodes[:middle])
        right_nodes = set(sorted_nodes[middle:])

        # CONQUER: start dan tujuan di sisi yang sama
        if start in left_nodes and destination in left_nodes:
            return self._solve(left_nodes, start, destination, depth + 1)

        if start in right_nodes and destination in right_nodes:
            return self._solve(right_nodes, start, destination, depth + 1)

        # COMBINE: start dan tujuan di sisi berbeda.
        # Dikerjakan dari sisi mana pun start berada.
        if start in right_nodes:
            return self._combine(
                right_nodes, left_nodes, start, destination
            )

        return self._combine(left_nodes, right_nodes, start, destination)

    def _combine(self, start_side, dest_side, start, destination):
        """Gabungkan jalur di dua sisi lewat edge penyeberang.

        Dijkstra hanya dijalankan 2 kali (dari start dan dari tujuan),
        lalu semua edge penyeberang diperiksa dengan penjumlahan saja.
        """
        dist_start, prev_start = self._dijkstra_all(start_side, start)
        dist_dest, prev_dest = self._dijkstra_all(
            dest_side, destination, reverse=True
        )

        best_cost = float("inf")
        best_edge = None

        for a, cost_a in dist_start.items():
            for b, edge_cost in self.graph.get(a, ()):
                if b not in dist_dest:
                    continue

                total = cost_a + edge_cost + dist_dest[b]

                if total < best_cost:
                    best_cost = total
                    best_edge = (a, b)

        if best_edge is None:
            return None

        a, b = best_edge

        path_start = self._trace(prev_start, a)
        path_start.reverse()
        # prev_dest menunjuk ke arah tujuan, jadi b -> ... -> tujuan
        path_dest = self._trace(prev_dest, b)

        return {
            "found": True,
            "path": path_start + path_dest,
            "total_cost": best_cost,
        }

    def find_path(self, start, destination):
        self.recursion_tracker.reset()

        if start not in self.node_map:
            raise ValueError(f"Node awal {start} tidak ditemukan.")

        if destination not in self.node_map:
            raise ValueError(f"Node tujuan {destination} tidak ditemukan.")

        result = self._solve(set(self.node_map.keys()), start, destination)

        if result is not None:
            result["fallback_used"] = False
            return result

        if not self.allow_fallback:
            return {
                "found": False,
                "path": [],
                "total_cost": float("inf"),
                "fallback_used": False,
            }

        print(
            "\nDivide and Conquer tidak menemukan jalur melalui partisi."
        )
        print("Menggunakan Dijkstra sebagai pencarian cadangan...")

        result = Dijkstra(self.graph).find_shortest_path(start, destination)
        result["fallback_used"] = True

        return result