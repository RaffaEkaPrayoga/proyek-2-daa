import numpy as np


class DynamicProgramming:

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