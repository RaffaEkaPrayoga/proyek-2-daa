import sys
import time

from disaster_optimizer.utils.performance import RecursionTracker


class _TimeLimitReached(Exception):
    pass


class Backtracking:
    #Coba ambil / tidak ambil tiap barang; berhenti jika berat > W.
    # Aturan tambahan: partner wajib (mandatory) ikut diambil, dan partner terlarang (forbidden) tidak boleh diambil bersamaan.
    def __init__(self, items, time_limit_s=None):
        self.items = items
        self.time_limit_s = time_limit_s
        self.nodes_visited = 0
        self.recursion_tracker = RecursionTracker()

    def solve(self, capacity):
        if capacity < 0:
            raise ValueError("Kapasitas tidak boleh negatif.")

        n = len(self.items)

        # Kedalaman rekursi = n + 1; sisakan ruang untuk fungsi pemanggil.
        if n + 50 > sys.getrecursionlimit():
            raise ValueError(
                f"Backtracking rekursif tidak dapat memproses {n} barang: "
                f"kedalaman rekursi (n + 1) melewati batas "
                f"{sys.getrecursionlimit()}."
            )

        if any(item.weight_kg <= 0 for item in self.items):
            raise ValueError("Berat barang harus lebih dari 0.")

        weights = [item.weight_kg for item in self.items]
        values = [item.urgency_value for item in self.items]

        self.nodes_visited = 0
        self.recursion_tracker.reset()

        index_of = {it.item_id: i for i, it in enumerate(self.items)}

        # -1 = tanpa partner wajib; None = partner tidak ada di data
        mandatory = [
            index_of.get(it.mandatory_partner_id)
            if it.mandatory_partner_id > 0 else -1
            for it in self.items
        ]
        # Aturan forbidden berlaku dua arah
        forbidden = [set() for _ in range(n)]
        for i, it in enumerate(self.items):
            j = (
                index_of.get(it.forbidden_partner_id)
                if it.forbidden_partner_id > 0 else None
            )
            if j is not None:
                forbidden[i].add(j)
                forbidden[j].add(i)

        # 0 = belum diputuskan, 1 = diambil, 2 = tidak diambil
        status = [0] * n
        best = {"value": 0, "weight": 0, "chosen": []}

        def try_take(i, weight):
            """Ambil i beserta partner wajibnya; None jika melanggar."""
            taken = []
            pending = [i]

            while pending:
                p = pending.pop()
                if status[p] == 1:
                    continue

                if (
                    status[p] == 2
                    or mandatory[p] is None
                    or weight + weights[p] > capacity
                    or any(status[q] == 1 or q == p for q in forbidden[p])
                ):
                    for t in taken:
                        status[t] = 0
                    return None

                status[p] = 1
                taken.append(p)
                weight += weights[p]
                if mandatory[p] >= 0:
                    pending.append(mandatory[p])

            return taken

        deadline = (
            None if self.time_limit_s is None
            else time.perf_counter() + self.time_limit_s
        )

        def search(i, weight, value, depth):
            self.recursion_tracker.record(depth)
            self.nodes_visited += 1

            if (
                deadline is not None
                and self.nodes_visited & 4095 == 0
                and time.perf_counter() > deadline
            ):
                raise _TimeLimitReached

            # Lewati barang yang sudah terambil sebagai partner
            while i < n and status[i] != 0:
                i += 1

            # Solusi dicatat setelah semua barang diputuskan (pasti sah)
            if i == n:
                if value > best["value"]:
                    best.update(
                        value=value,
                        weight=weight,
                        chosen=[p for p in range(n) if status[p] == 1],
                    )
                return

            # Cabang 1: ambil (dipangkas jika berat > W atau melanggar aturan)
            taken = try_take(i, weight)
            if taken is not None:
                search(
                    i + 1,
                    weight + sum(weights[p] for p in taken),
                    value + sum(values[p] for p in taken),
                    depth + 1,
                )
                for p in taken:
                    status[p] = 0

            # Cabang 2: tidak diambil
            status[i] = 2
            search(i + 1, weight, value, depth + 1)
            status[i] = 0

        completed = True

        try:
            search(0, 0, 0, 1)
        except _TimeLimitReached:
            completed = False

        return {
            "selected_items": [self.items[i] for i in best["chosen"]],
            "total_weight": best["weight"],
            "total_urgency": best["value"],
            "remaining_capacity": capacity - best["weight"],
            "completed": completed,
            "nodes_visited": self.nodes_visited,
        }
