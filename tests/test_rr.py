
from algorithms.round_robin import RoundRobin


def test_rr_normal():

    rr = RoundRobin()

    state = {
        "servers": [
            {"id": 1, "active_conn": 0, "weight": 3, "healthy": True},
            {"id": 2, "active_conn": 0, "weight": 2, "healthy": True},
            {"id": 3, "active_conn": 0, "weight": 1, "healthy": True}
        ]
    }

    result = [
        rr.select_server(state)
        for _ in range(6)
    ]

    assert result == [1, 2, 3, 1, 2, 3]


def test_rr_failed_server():

    rr = RoundRobin()

    state = {
        "servers": [
            {"id": 1, "active_conn": 0, "weight": 3, "healthy": True},
            {"id": 2, "active_conn": 0, "weight": 2, "healthy": False},
            {"id": 3, "active_conn": 0, "weight": 1, "healthy": True}
        ]
    }

    result = [
        rr.select_server(state)
        for _ in range(4)
    ]

    assert result == [1, 3, 1, 3]


def test_rr_no_server():

    rr = RoundRobin()

    state = {
        "servers": [
            {"id": 1, "active_conn": 0, "weight": 3, "healthy": False},
            {"id": 2, "active_conn": 0, "weight": 2, "healthy": False},
            {"id": 3, "active_conn": 0, "weight": 1, "healthy": False}
        ]
    }

    assert rr.select_server(state) is None
