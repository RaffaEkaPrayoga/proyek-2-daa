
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


def count_partner_violations(selected_items):
    """Jumlah pelanggaran aturan mandatory/forbidden pada barang terpilih."""
    chosen = {item.item_id for item in selected_items}
    missing = sum(
        1 for i in selected_items
        if i.mandatory_partner_id > 0 and i.mandatory_partner_id not in chosen
    )
    clashes = {
        frozenset((i.item_id, i.forbidden_partner_id))
        for i in selected_items
        if i.forbidden_partner_id > 0 and i.forbidden_partner_id in chosen
    }
    return missing + len(clashes)
