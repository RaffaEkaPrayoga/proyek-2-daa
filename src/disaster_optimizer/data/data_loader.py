
from pathlib import Path
import pandas as pd

from disaster_optimizer.models.routing import Node, Edge
from disaster_optimizer.models.allocation import Item


class DataLoader:
    def __init__(self, data_directory: str = "data"):
        self.data_directory = Path(data_directory)

    def load_nodes(self):
        path = self.data_directory / "disaster_routing_nodes_L5_5000.csv"

        df = pd.read_csv(path)

        nodes = [
            Node(
                node_id=int(row.node_id),
                zone_id=int(row.zone_id),
                x=float(row.x),
                y=float(row.y),
                demand=int(row.demand)
            )
            for row in df.itertuples(index=False)
        ]

        return nodes

    def load_edges(self):
        path = self.data_directory / "disaster_routing_edges_L5_50000.csv"

        df = pd.read_csv(path)

        edges = [
            Edge(
                source=int(row.u),
                destination=int(row.v),
                travel_time_min=int(row.travel_time_min),
                risk_score=int(row.risk_score),
                cost=int(row.cost)
            )
            for row in df.itertuples(index=False)
        ]

        return edges

    def load_items(self):
        path = self.data_directory / "disaster_allocation_items_S5_2000.csv"

        df = pd.read_csv(path)

        items = [
            Item(
                item_id=int(row.item_id),
                category=str(row.category),
                weight_kg=int(row.weight_kg),
                urgency_value=int(row.urgency_value),
                service_time_min=int(row.service_time_min),
                mandatory_partner_id=int(row.mandatory_partner_id),
                forbidden_partner_id=int(row.forbidden_partner_id)
            )
            for row in df.itertuples(index=False)
        ]

        return items
