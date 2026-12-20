from disaster_optimizer.algorithms.dijkstra import Dijkstra
from disaster_optimizer.algorithms.divide_conquer import DivideAndConquer
from disaster_optimizer.models.routing import Node


def create_sample_graph():

    return {
        0: [(1, 10), (2, 4)],
        1: [(0, 10), (2, 3), (3, 5)],
        2: [(0, 4), (1, 3), (3, 8)],
        3: [(1, 5), (2, 8)]
    }


def test_shortest_path():
    graph = create_sample_graph()

    algorithm = Dijkstra(graph)

    result = algorithm.find_shortest_path(0, 3)

    assert result["found"] is True
    assert result["total_cost"] == 12

    # Memastikan rute dimulai dan berakhir pada node yang benar
    assert result["path"][0] == 0
    assert result["path"][-1] == 3

    # Memastikan setiap perpindahan node memiliki koneksi
    for i in range(len(result["path"]) - 1):
        current_node = result["path"][i]
        next_node = result["path"][i + 1]

        neighbors = dict(graph[current_node])

        assert next_node in neighbors

def test_start_equals_destination():

    graph = create_sample_graph()

    algorithm = Dijkstra(graph)

    result = algorithm.find_shortest_path(0, 0)

    assert result["found"] is True

    assert result["total_cost"] == 0

    assert result["path"] == [0]


def test_unreachable_destination():

    graph = {
        0: [(1, 5)],
        1: [(0, 5)],
        2: []
    }

    algorithm = Dijkstra(graph)

    result = algorithm.find_shortest_path(0, 2)

    assert result["found"] is False

def test_divide_and_conquer():
    nodes = [
        Node(0, 1, 0, 0, 0),
        Node(1, 1, 1, 0, 0),
        Node(2, 2, 10, 0, 0),
        Node(3, 2, 11, 0, 0),
    ]

    graph = {
        0: [(1, 2)],
        1: [(0, 2), (2, 3)],
        2: [(1, 3), (3, 4)],
        3: [(2, 4)]
    }

    algorithm = DivideAndConquer(graph, nodes)

    result = algorithm.find_path(0, 3)

    assert result["found"] is True
    assert result["total_cost"] == 9
    assert result["path"] == [0, 1, 2, 3]

def test_divide_and_conquer_never_cheaper_than_dijkstra():
    # Rute D&C harus valid dan tidak pernah lebih murah dari optimum Dijkstra.
    nodes = [
        Node(0, 1, 0, 0, 0),
        Node(1, 1, 1, 0, 0),
        Node(2, 2, 10, 0, 0),
        Node(3, 2, 11, 0, 0),
    ]
    graph = {
        0: [(1, 2), (3, 20)],
        1: [(0, 2), (2, 3)],
        2: [(1, 3), (3, 4)],
        3: [(2, 4), (0, 20)],
    }

    dc_result = DivideAndConquer(graph, nodes).find_path(0, 3)
    dj_result = Dijkstra(graph).find_shortest_path(0, 3)

    assert dc_result["found"] is True
    assert dc_result["total_cost"] >= dj_result["total_cost"]
    assert dc_result["path"][0] == 0 and dc_result["path"][-1] == 3


def test_divide_and_conquer_without_fallback_reports_not_found():
    nodes = [Node(0, 1, 0, 0, 0), Node(1, 1, 5, 0, 0)]
    graph = {0: [], 1: []}

    result = DivideAndConquer(
        graph, nodes, allow_fallback=False
    ).find_path(0, 1)

    assert result["found"] is False
    assert result["fallback_used"] is False