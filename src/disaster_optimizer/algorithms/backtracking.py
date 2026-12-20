import sys
import time
from bisect import bisect_right

from disaster_optimizer.utils.performance import RecursionTracker


class _TimeLimitReached(Exception):
    pass


class Backtracking:
    def __init__(
        self,
        items,
        use_bound=True,
        use_constraints=True,
        time_limit_s=None,
    ):
        self.items = items
        self.use_bound = use_bound
        self.use_constraints = use_constraints
        self.time_limit_s = time_limit_s

        self.best_value = 0
        self.best_weight = 0
        self.best_items = []
        self.nodes_visited = 0

        self.recursion_tracker = RecursionTracker()

    def _usable_indices(self):
        n = len(self.items)

        if not self.use_constraints:
            return list(range(n))

        index_of = {it.item_id: i for i, it in enumerate(self.items)}
        impossible = set()

        for i, it in enumerate(self.items):
            if it.mandatory_partner_id > 0 and (
                it.mandatory_partner_id not in index_of
            ):
                impossible.add(i)

            if (
                it.forbidden_partner_id > 0
                and it.forbidden_partner_id == it.item_id
            ):
                impossible.add(i)

        # Barang yang mewajibkan partner mustahil ikut mustahil
        changed = True
        while changed:
            changed = False
            for i, it in enumerate(self.items):
                if i in impossible or it.mandatory_partner_id <= 0:
                    continue

                if index_of[it.mandatory_partner_id] in impossible:
                    impossible.add(i)
                    changed = True

        return [i for i in range(n) if i not in impossible]

    def solve(self, capacity):

        if capacity < 0:
            raise ValueError("Kapasitas tidak boleh negatif.")

        n_all = len(self.items)

        # Kedalaman rekursi <= n + 1; sisakan ruang untuk fungsi pemanggil.
        if n_all + 50 > sys.getrecursionlimit():
            raise ValueError(
                f"Backtracking rekursif tidak dapat memproses {n_all} "
                f"barang: kedalaman rekursi (n + 1) melewati batas "
                f"{sys.getrecursionlimit()}."
            )

        for item in self.items:
            if item.weight_kg <= 0:
                raise ValueError("Berat barang harus lebih dari 0.")

        self.best_value = 0
        self.best_weight = 0
        self.best_items = []
        self.nodes_visited = 0
        self.recursion_tracker.reset()

        # Urutkan menurut rasio urgency/berat (terbesar dulu)
        order = sorted(
            self._usable_indices(),
            key=lambda i: -(
                self.items[i].urgency_value / self.items[i].weight_kg
            ),
        )
        n = len(order)
        sorted_items = [self.items[i] for i in order]
        weights = [it.weight_kg for it in sorted_items]
        values = [it.urgency_value for it in sorted_items]

        # Jumlah kumulatif untuk menghitung bound dengan binary search
        prefix_weight = [0] * (n + 1)
        prefix_value = [0] * (n + 1)
        for i in range(n):
            prefix_weight[i + 1] = prefix_weight[i] + weights[i]
            prefix_value[i + 1] = prefix_value[i] + values[i]

        def upper_bound(pos, remaining):
            limit = prefix_weight[pos] + remaining
            k = bisect_right(prefix_weight, limit, pos) - 1
            bound = prefix_value[k] - prefix_value[pos]

            if k < n:
                leftover = limit - prefix_weight[k]
                bound += leftover * values[k] // weights[k]

            return bound

        # Persiapan aturan partner (dalam indeks urutan baru)
        position_of = {it.item_id: p for p, it in enumerate(sorted_items)}
        mandatory = [None] * n
        forbidden = [None] * n
        forbidden_by = [[] for _ in range(n)]

        if self.use_constraints:
            for p, it in enumerate(sorted_items):
                if it.mandatory_partner_id > 0:
                    mandatory[p] = position_of[it.mandatory_partner_id]

                if it.forbidden_partner_id > 0:
                    q = position_of.get(it.forbidden_partner_id)
                    if q is not None:
                        forbidden[p] = q
                        forbidden_by[q].append(p)

        # 0 = belum diputuskan, 1 = diambil, 2 = dilewati
        status = [0] * n

        def can_take(p):
            q = mandatory[p]
            if q is not None and status[q] == 2:
                return False

            q = forbidden[p]
            if q is not None and status[q] == 1:
                return False

            for c in forbidden_by[p]:
                if status[c] == 1:
                    return False

            return True

        def try_take(pos, current_weight):
            taken = []
            total_weight = current_weight
            pending = [pos]

            while pending:
                p = pending.pop()

                if status[p] == 1:
                    continue

                if (
                    status[p] == 2
                    or total_weight + weights[p] > capacity
                    or not can_take(p)
                ):
                    for t in taken:
                        status[t] = 0
                    return None

                status[p] = 1
                taken.append(p)
                total_weight += weights[p]

                q = mandatory[p]
                if q is not None and status[q] == 0:
                    pending.append(q)

            return taken

        deadline = (
            None if self.time_limit_s is None
            else time.perf_counter() + self.time_limit_s
        )

        def search(pos, current_weight, current_value, depth):

            self.recursion_tracker.record(depth)
            self.nodes_visited += 1

            if (
                deadline is not None
                and self.nodes_visited & 4095 == 0
                and time.perf_counter() > deadline
            ):
                raise _TimeLimitReached

            # Lewati barang yang sudah diputuskan (diambil sebagai partner)
            while pos < n and status[pos] != 0:
                pos += 1

            if pos == n:
                if current_value > self.best_value:
                    self.best_value = current_value
                    self.best_weight = current_weight
                    self.best_items = [
                        p for p in range(n) if status[p] == 1
                    ]
                return

            # Pruning bound
            if self.use_bound:
                bound = upper_bound(pos, capacity - current_weight)

                if current_value + bound <= self.best_value:
                    return

            # Cabang 1: ambil barang (beserta partner wajib)
            taken = try_take(pos, current_weight)

            if taken is not None:
                search(
                    pos + 1,
                    current_weight + sum(weights[p] for p in taken),
                    current_value + sum(values[p] for p in taken),
                    depth + 1,
                )

                for p in taken:
                    status[p] = 0

            # Cabang 2: lewati barang
            status[pos] = 2
            search(pos + 1, current_weight, current_value, depth + 1)
            status[pos] = 0

        completed = True

        try:
            search(0, 0, 0, 1)
        except _TimeLimitReached:
            completed = False

        # Kembalikan barang dalam urutan asli dataset
        chosen = sorted(order[p] for p in self.best_items)
        selected_items = [self.items[i] for i in chosen]

        return {
            "selected_items": selected_items,
            "total_weight": self.best_weight,
            "total_urgency": self.best_value,
            "remaining_capacity": capacity - self.best_weight,
            "completed": completed,
            "nodes_visited": self.nodes_visited,
        }