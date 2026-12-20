
from dataclasses import dataclass


@dataclass
class Item:
    item_id: int
    category: str
    weight_kg: int
    urgency_value: int
    service_time_min: int
    mandatory_partner_id: int
    forbidden_partner_id: int
