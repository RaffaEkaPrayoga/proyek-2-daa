
from collections import defaultdict

from disaster_optimizer.models.routing import Node, Edge


class GraphBuilder:
    def __init__(self, directed: bool = False):
        self.directed = directed

    def build(self, nodes: list[Node], edges: list[Edge]):
        graph = defaultdict(list)

        valid_nodes = {node.node_id for node in nodes}

        for node in nodes:
            graph[node.node_id] = []

        for edge in edges:

            if edge.source not in valid_nodes:
                continue

            if edge.destination not in valid_nodes:
                continue

            if edge.cost < 0:
                raise ValueError("Cost tidak boleh negatif.")

            graph[edge.source].append(
                (edge.destination, edge.cost)
            )

            if not self.directed:
                graph[edge.destination].append(
                    (edge.source, edge.cost)
                )

        return dict(graph)
