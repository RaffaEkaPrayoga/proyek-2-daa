import numpy as np


class DynamicProgramming:
    """Sesuai soal: tabel (N+1) x (W+1).

    T[i][w] = T[i-1][w]                                    jika berat_i > w
    T[i][w] = max(T[i-1][w], T[i-1][w-berat_i] + nilai_i)  jika berat_i <= w
    T[0][w] = 0
    """

    def __init__(self, items):
        self.items = items

    def solve(self, capacity):
        if capacity < 0:
            raise ValueError("Kapasitas tidak boleh negatif.")
        if any(item.weight_kg <= 0 for item in self.items):
            raise ValueError("Berat barang harus lebih dari 0.")

        n = len(self.items)
        table = np.zeros((n + 1, capacity + 1), dtype=np.int32)

        for i, item in enumerate(self.items, start=1):
            weight = item.weight_kg
            table[i] = table[i - 1]
            if weight <= capacity:
                np.maximum(
                    table[i - 1, weight:],
                    table[i - 1, : capacity + 1 - weight] + item.urgency_value,
                    out=table[i, weight:],
                )

        selected = []
        remaining = capacity
        for i in range(n, 0, -1):
            if table[i, remaining] != table[i - 1, remaining]:
                selected.append(self.items[i - 1])
                remaining -= self.items[i - 1].weight_kg
        selected.reverse()

        return {
            "selected_items": selected,
            "total_weight": capacity - remaining,
            "total_urgency": int(table[n, capacity]),
            "remaining_capacity": remaining,
        }
