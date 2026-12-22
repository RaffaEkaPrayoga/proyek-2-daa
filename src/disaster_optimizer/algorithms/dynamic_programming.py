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


class DynamicProgrammingHemat:
    """Versi hemat memori (TAMBAHAN): 1 baris nilai + 1 bit keputusan/sel."""

    def __init__(self, items):
        self.items = items

    def solve(self, capacity):
        if capacity < 0:
            raise ValueError("Kapasitas tidak boleh negatif.")

        # dp[w] = nilai maksimum dengan kapasitas w
        dp = np.zeros(capacity + 1, dtype=np.int64)

        # decisions[i] = bit keputusan barang i untuk semua kapasitas
        decisions = []

        for item in self.items:
            weight = item.weight_kg
            value = item.urgency_value

            if weight <= 0:
                raise ValueError("Berat barang harus lebih dari 0.")

            # Barang lebih berat dari kapasitas: tidak pernah diambil
            if weight > capacity:
                decisions.append(None)
                continue

            # Nilai jika barang diambil, dihitung dari dp SEBELUM diperbarui
            # (menjamin setiap barang hanya dipakai satu kali)
            candidate = dp[: capacity + 1 - weight] + value
            improved = candidate > dp[weight:]

            dp[weight:] = np.where(improved, candidate, dp[weight:])

            row = np.zeros(capacity + 1, dtype=bool)
            row[weight:] = improved
            decisions.append(np.packbits(row))

        # Rekonstruksi barang yang dipilih (dari barang terakhir)
        selected_items = []
        remaining_capacity = capacity

        for i in range(len(self.items) - 1, -1, -1):
            bits = decisions[i]

            if bits is None:
                continue

            taken = (
                bits[remaining_capacity >> 3]
                >> (7 - (remaining_capacity & 7))
            ) & 1

            if taken:
                item = self.items[i]
                selected_items.append(item)
                remaining_capacity -= item.weight_kg

        selected_items.reverse()

        total_weight = sum(item.weight_kg for item in selected_items)

        return {
            "selected_items": selected_items,
            "total_weight": total_weight,
            "total_urgency": int(dp[capacity]),
            "remaining_capacity": capacity - total_weight,
        }