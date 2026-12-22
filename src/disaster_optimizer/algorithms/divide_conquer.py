"""Divide and Conquer MURNI untuk rute termurah (tanpa Dijkstra/heap).

Divide  : simpul diurutkan menurut koordinat x, lalu dibelah dua berulang.
Conquer : biaya termurah diperbaiki di belahan kiri dan kanan secara rekursif.
Combine : jalur yang menyeberang garis belah diperiksa; simpul yang biayanya
          turun dikirim lagi ke belahannya sampai tidak ada perbaikan.
Syarat: cost tidak negatif. Hasilnya optimal.
"""
from collections import deque

from disaster_optimizer.utils.performance import RecursionTracker


class DivideAndConquer:
    def __init__(self, graph, nodes, leaf_size=16):
        if leaf_size < 1:
            raise ValueError("leaf_size minimal 1.")

        x_of = {node.node_id: node.x for node in nodes}
        self.ids = sorted(graph, key=lambda i: (x_of[i], i))
        self.position = {node_id: p for p, node_id in enumerate(self.ids)}
        self.adjacency = [
            [(self.position[v], cost) for v, cost in graph[node_id]]
            for node_id in self.ids
        ]
        self.leaf_size = leaf_size
        self.recursion_tracker = RecursionTracker()
        self.edge_checks = 0

    def find_path(self, start, destination):
        if start not in self.position:
            raise ValueError(f"Node awal {start} tidak ditemukan.")
        if destination not in self.position:
            raise ValueError(f"Node tujuan {destination} tidak ditemukan.")

        self.recursion_tracker.reset()
        self.edge_checks = 0

        n = len(self.ids)
        source = self.position[start]
        self._target = self.position[destination]
        self._distance = [float("inf")] * n
        self._previous = [None] * n
        self._distance[source] = 0

        self._solve(0, n, {source}, 1)

        total = self._distance[self._target]
        if total == float("inf"):
            return {"found": False, "path": [], "total_cost": total}

        path = []
        p = self._target
        while p is not None:
            path.append(self.ids[p])
            p = self._previous[p]
        path.reverse()

        return {"found": True, "path": path, "total_cost": total}

    def _relax(self, u, low, high, improved):
        """Perbaiki tetangga u yang berada di rentang [low, high)."""
        distance = self._distance
        base = distance[u]

        # Pruning: cost tidak negatif, jadi dari u tidak mungkin lebih murah
        if base >= distance[self._target]:
            return

        for v, cost in self.adjacency[u]:
            if low <= v < high:
                self.edge_checks += 1
                if base + cost < distance[v]:
                    distance[v] = base + cost
                    self._previous[v] = u
                    improved.add(v)

    def _solve(self, low, high, seeds, depth):
        """Selesaikan rentang [low, high). Kembalikan simpul yang membaik."""
        self.recursion_tracker.record(depth)
        improved_all = set()

        # BASE CASE: partisi kecil, perbaiki langsung sampai stabil
        if high - low <= self.leaf_size:
            queue = deque(sorted(seeds))
            waiting = set(queue)
            while queue:
                u = queue.popleft()
                waiting.discard(u)
                improved = set()
                self._relax(u, low, high, improved)
                improved_all |= improved
                for v in improved - waiting:
                    queue.append(v)
                    waiting.add(v)
            return improved_all

        # DIVIDE
        middle = (low + high) // 2
        left = {p for p in seeds if p < middle}
        right = seeds - left

        while left or right:
            # CONQUER kiri, lalu COMBINE: kiri -> kanan
            changed = self._solve(low, middle, left, depth + 1) if left else set()
            improved_all |= changed
            crossing = set()
            for u in sorted(changed | left):
                self._relax(u, middle, high, crossing)
            improved_all |= crossing
            right |= crossing

            # CONQUER kanan, lalu COMBINE: kanan -> kiri
            changed = (
                self._solve(middle, high, right, depth + 1) if right else set()
            )
            improved_all |= changed
            crossing = set()
            for u in sorted(changed | right):
                self._relax(u, low, middle, crossing)
            improved_all |= crossing

            left, right = crossing, set()

        return improved_all
