
from dataclasses import dataclass


@dataclass
class Node:
    node_id: int
    zone_id: int
    x: float
    y: float
    demand: int


@dataclass
class Edge:
    source: int
    destination: int
    travel_time_min: int
    risk_score: int
    cost: int
