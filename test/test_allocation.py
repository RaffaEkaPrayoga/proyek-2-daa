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


def test_backtracking_time_limit_returns_partial_result():
    items = [Item(i + 1, "x", 1, 1, 0, 0, 0) for i in range(40)]

    result = Backtracking(items, time_limit_s=0.05).solve(40)

    assert result["completed"] is False
    assert result["total_weight"] <= 40


def test_backtracking_rejects_too_many_items():
    import pytest

    items = [Item(i + 1, "x", 1, 1, 0, 0, 0) for i in range(2000)]

    with pytest.raises(ValueError):
        Backtracking(items).solve(10)


def test_backtracking_partner_rules():
    items = [
        Item(1, "x", 10, 100, 0, 2, 0),   # wajib bersama item 2
        Item(2, "x", 10, 10, 0, 0, 0),
        Item(3, "x", 10, 90, 0, 0, 1),    # tidak boleh bersama item 1
    ]

    result = Backtracking(items).solve(20)

    assert result["total_urgency"] == 110
    assert {i.item_id for i in result["selected_items"]} == {1, 2}


def test_backtracking_matches_brute_force_with_partners():
    import random

    rng = random.Random(9)

    for _ in range(300):
        n = rng.randint(1, 9)
        items = [
            Item(i, "x", rng.randint(1, 10), rng.randint(1, 50), 0,
                 rng.choice([0, 0, rng.randint(1, n + 1)]),
                 rng.choice([0, 0, rng.randint(1, n)]))
            for i in range(1, n + 1)
        ]
        capacity = rng.randint(0, 30)
        best = 0

        for mask in range(1 << n):
            chosen = [it for k, it in enumerate(items) if mask >> k & 1]
            ids = {it.item_id for it in chosen}
            if sum(it.weight_kg for it in chosen) > capacity:
                continue
            if any(it.mandatory_partner_id and it.mandatory_partner_id not in ids
                   for it in chosen):
                continue
            if any(it.forbidden_partner_id in ids for it in chosen):
                continue
            best = max(best, sum(it.urgency_value for it in chosen))

        assert Backtracking(items).solve(capacity)["total_urgency"] == best
