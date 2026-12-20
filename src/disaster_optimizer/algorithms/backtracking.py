from disaster_optimizer.utils.performance import RecursionTracker


class Backtracking:

    def __init__(self, items):
        self.items = items
        self.best_value = 0
        self.best_weight = 0
        self.best_items = []

        # Tracker kedalaman rekursi
        self.recursion_tracker = RecursionTracker()

    def solve(self, capacity):

        if capacity < 0:
            raise ValueError(
                "Kapasitas tidak boleh negatif."
            )

        self.best_value = 0
        self.best_weight = 0
        self.best_items = []

        # Reset sebelum pengujian
        self.recursion_tracker.reset()

        def search(
            index,
            current_weight,
            current_value,
            chosen,
            depth
        ):

            # Catat kedalaman rekursi
            self.recursion_tracker.record(depth)

            if index == len(self.items):
                if current_value > self.best_value:
                    self.best_value = current_value
                    self.best_weight = current_weight
                    self.best_items = chosen.copy()

                return

            item = self.items[index]

            # Cabang 1: ambil barang
            if current_weight + item.weight_kg <= capacity:

                chosen.append(item)

                search(
                    index + 1,
                    current_weight + item.weight_kg,
                    current_value + item.urgency_value,
                    chosen,
                    depth + 1
                )

                chosen.pop()

            # Cabang 2: lewati barang
            search(
                index + 1,
                current_weight,
                current_value,
                chosen,
                depth + 1
            )

        search(0, 0, 0, [], 1)

        return {
            "selected_items": self.best_items,
            "total_weight": self.best_weight,
            "total_urgency": self.best_value,
            "remaining_capacity": (
                capacity - self.best_weight
            )
        }