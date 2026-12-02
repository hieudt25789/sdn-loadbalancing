from algorithms.weighted_round_robin import WeightedRoundRobin


def test_weighted_distribution():
    algo = WeightedRoundRobin()

    state = {
        "servers": [
            {"id": 1, "active_conn": 0, "weight": 3, "healthy": True},
            {"id": 2, "active_conn": 0, "weight": 2, "healthy": True},
            {"id": 3, "active_conn": 0, "weight": 1, "healthy": True}
        ]
    }

    counts = {1: 0, 2: 0, 3: 0}

    for _ in range(60):
        server_id = algo.select_server(state)
        counts[server_id] += 1

    assert counts == {1: 30, 2: 20, 3: 10}


def test_ignore_unhealthy_server():
    algo = WeightedRoundRobin()

    state = {
        "servers": [
            {"id": 1, "active_conn": 0, "weight": 3, "healthy": True},
            {"id": 2, "active_conn": 0, "weight": 2, "healthy": False}
        ]
    }

    for _ in range(10):
        assert algo.select_server(state) == 1


def test_no_healthy_server():
    algo = WeightedRoundRobin()

    state = {
        "servers": [
            {"id": 1, "active_conn": 0, "weight": 3, "healthy": False},
            {"id": 2, "active_conn": 0, "weight": 2, "healthy": False}
        ]
    }

    assert algo.select_server(state) is None
