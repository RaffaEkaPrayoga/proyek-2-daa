
class DynamicProgramming:
    def __init__(self, items):
        self.items = items

    def solve(self, capacity):
        if capacity < 0:
            raise ValueError("Kapasitas tidak boleh negatif.")

        # Menyimpan nilai maksimum untuk setiap kapasitas
        dp = [0] * (capacity + 1)

        # Menyimpan pilihan barang untuk rekonstruksi hasil
        selected = [[False] * (capacity + 1)
                    for _ in range(len(self.items))]

        for i, item in enumerate(self.items):
            weight = item.weight_kg
            value = item.urgency_value

            if weight <= 0:
                raise ValueError("Berat barang harus lebih dari 0.")

            # Iterasi mundur agar setiap barang hanya dipakai sekali
            for current_capacity in range(capacity, weight - 1, -1):
                new_value = dp[current_capacity - weight] + value

                if new_value > dp[current_capacity]:
                    dp[current_capacity] = new_value
                    selected[i][current_capacity] = True

        # Rekonstruksi barang yang dipilih
        selected_items = []
        remaining_capacity = capacity

        for i in range(len(self.items) - 1, -1, -1):
            if selected[i][remaining_capacity]:
                item = self.items[i]
                selected_items.append(item)
                remaining_capacity -= item.weight_kg

        selected_items.reverse()

        total_weight = sum(item.weight_kg for item in selected_items)

        return {
            "selected_items": selected_items,
            "total_weight": total_weight,
            "total_urgency": dp[capacity],
            "remaining_capacity": capacity - total_weight
        }
