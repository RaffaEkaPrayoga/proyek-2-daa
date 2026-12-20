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