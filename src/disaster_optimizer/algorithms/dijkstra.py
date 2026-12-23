import heapq


class Dijkstra:
    def __init__(self, graph):
        self.graph = graph
        self.edge_checks = 0

    def find_shortest_path(self, start: int, destination: int):

        if start not in self.graph:
            raise ValueError(f"Node awal {start} tidak ditemukan.")

        if destination not in self.graph:
            raise ValueError(
                f"Node tujuan {destination} tidak ditemukan."
            )

        distances = {
            node: float("inf")
            for node in self.graph
        }

        previous = {
            node: None
            for node in self.graph
        }

        distances[start] = 0
        self.edge_checks = 0

        priority_queue = [(0, start)]

        while priority_queue:

            current_cost, current_node = heapq.heappop(
                priority_queue
            )

            if current_cost > distances[current_node]:
                continue

            if current_node == destination:
                break

            for neighbor, edge_cost in self.graph[current_node]:

                self.edge_checks += 1
                new_cost = current_cost + edge_cost

                if new_cost < distances[neighbor]:

                    distances[neighbor] = new_cost
                    previous[neighbor] = current_node

                    heapq.heappush(
                        priority_queue,
                        (new_cost, neighbor)
                    )

        if distances[destination] == float("inf"):
            return {
                "found": False,
                "path": [],
                "total_cost": float("inf")
            }

        path = []
        current = destination

        while current is not None:
            path.append(current)
            current = previous[current]

        path.reverse()

        return {
            "found": True,
            "path": path,
            "total_cost": distances[destination]
        }
