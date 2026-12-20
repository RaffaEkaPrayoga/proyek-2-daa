
class Backtracking:
    def __init__(self, items):
        self.items = items
        self.best_value = 0
        self.best_weight = 0
        self.best_items = []

    def solve(self, capacity):
        if capacity < 0:
            raise ValueError("Kapasitas tidak boleh negatif.")

        self.best_value = 0
        self.best_weight = 0
        self.best_items = []

        def search(index, current_weight, current_value, chosen):
            # Semua barang sudah diperiksa
            if index == len(self.items):
                if current_value > self.best_value:
                    self.best_value = current_value
                    self.best_weight = current_weight
                    self.best_items = chosen.copy()
                return

            item = self.items[index]

            # Cabang 1: ambil barang jika masih muat
            if current_weight + item.weight_kg <= capacity:
                chosen.append(item)

                search(
                    index + 1,
                    current_weight + item.weight_kg,
                    current_value + item.urgency_value,
                    chosen
                )

                chosen.pop()

            # Cabang 2: lewati barang
            search(
                index + 1,
                current_weight,
                current_value,
                chosen
            )

        search(0, 0, 0, [])

        return {
            "selected_items": self.best_items,
            "total_weight": self.best_weight,
            "total_urgency": self.best_value,
            "remaining_capacity": capacity - self.best_weight
        }
