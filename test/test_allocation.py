from disaster_optimizer.models.allocation import Item
from disaster_optimizer.algorithms.dynamic_programming import DynamicProgramming
from disaster_optimizer.algorithms.backtracking import Backtracking


def create_sample_items():
    return [
        Item(1, "medis", 10, 60, 5, 0, 0),
        Item(2, "pangan", 20, 100, 10, 0, 0),
        Item(3, "shelter", 30, 120, 15, 0, 0),
    ]


def test_dynamic_programming():
    items = create_sample_items()
    algorithm = DynamicProgramming(items)

    result = algorithm.solve(50)

    assert result["total_weight"] == 50
    assert result["total_urgency"] == 220


def test_backtracking():
    items = create_sample_items()
    algorithm = Backtracking(items)

    result = algorithm.solve(50)

    assert result["total_weight"] == 50
    assert result["total_urgency"] == 220


def test_capacity_limit():
    items = create_sample_items()

    dp = DynamicProgramming(items)
    result = dp.solve(15)

    assert result["total_weight"] <= 15
    assert result["total_urgency"] == 60


def test_empty_capacity():
    items = create_sample_items()

    algorithm = Backtracking(items)
    result = algorithm.solve(0)

    assert result["total_weight"] == 0
    assert result["total_urgency"] == 0


def test_dp_matches_backtracking_on_random_items():
    import random

    random.seed(42)

    for _ in range(50):
        items = [
            Item(i, "x", random.randint(1, 15), random.randint(1, 200), 0, 0, 0)
            for i in range(random.randint(1, 10))
        ]
        capacity = random.randint(0, 60)

        dp_result = DynamicProgramming(items).solve(capacity)
        bt_result = Backtracking(items).solve(capacity)

        assert dp_result["total_urgency"] == bt_result["total_urgency"]
        assert dp_result["total_weight"] <= capacity


def test_dp_skips_items_heavier_than_capacity():
    items = create_sample_items()

    result = DynamicProgramming(items).solve(5)

    assert result["selected_items"] == []
    assert result["total_urgency"] == 0


def test_backtracking_bound_reduces_search():
    import random

    random.seed(3)
    items = [
        Item(i + 1, "x", random.randint(1, 20), random.randint(10, 300), 0, 0, 0)
        for i in range(18)
    ]

    with_bound = Backtracking(items, use_bound=True, use_constraints=False)
    without_bound = Backtracking(items, use_bound=False, use_constraints=False)

    a = with_bound.solve(100)
    b = without_bound.solve(100)

    assert a["total_urgency"] == b["total_urgency"]
    assert a["nodes_visited"] < b["nodes_visited"]


def test_backtracking_partner_rules():
    items = [
        Item(1, "x", 10, 100, 0, 2, 0),   # butuh item 2
        Item(2, "x", 10, 10, 0, 0, 0),
        Item(3, "x", 10, 90, 0, 0, 1),    # tidak boleh bersama item 1
    ]

    # Tanpa aturan: ambil item 1 + 3 (190)
    free = Backtracking(items, use_constraints=False).solve(20)
    assert free["total_urgency"] == 190

    # Dengan aturan: item 1 harus bersama 2 (110), dan 3 tidak boleh
    # bersama 1; kapasitas 20 hanya muat 2 barang -> opsi terbaik 110
    ruled = Backtracking(items, use_constraints=True).solve(20)
    assert ruled["total_urgency"] == 110
    assert {i.item_id for i in ruled["selected_items"]} == {1, 2}


def test_backtracking_missing_mandatory_partner_is_never_taken():
    items = [Item(1, "x", 5, 500, 0, 99, 0), Item(2, "x", 5, 10, 0, 0, 0)]

    result = Backtracking(items, use_constraints=True).solve(10)

    assert {i.item_id for i in result["selected_items"]} == {2}


def test_backtracking_time_limit_returns_partial_result():
    import random

    random.seed(5)
    items = [
        Item(i + 1, "x", random.randint(1, 20), random.randint(10, 300), 0, 0, 0)
        for i in range(40)
    ]

    result = Backtracking(
        items, use_bound=False, use_constraints=False, time_limit_s=0.05
    ).solve(200)

    assert result["completed"] is False
    assert result["total_weight"] <= 200


def test_backtracking_rejects_too_many_items():
    import pytest

    items = [Item(i + 1, "x", 1, 1, 0, 0, 0) for i in range(2000)]

    with pytest.raises(ValueError):
        Backtracking(items).solve(10)

def test_dp_2d_matches_compact_dp():
    import random

    from disaster_optimizer.algorithms.dynamic_programming import (
        DynamicProgrammingHemat,
    )

    rng = random.Random(1)
    for _ in range(100):
        items = [
            Item(i, "x", rng.randint(1, 20), rng.randint(1, 99), 0, 0, 0)
            for i in range(rng.randint(0, 12))
        ]
        capacity = rng.randint(0, 80)
        a = DynamicProgramming(items).solve(capacity)
        b = DynamicProgrammingHemat(items).solve(capacity)
        assert a["total_urgency"] == b["total_urgency"]
        assert a["total_weight"] <= capacity
