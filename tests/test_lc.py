
from algorithms.least_connections import LeastConnections


def test_lc_normal():

    lc = LeastConnections()

    state = {
        "servers": [
            {"id": 1, "active_conn": 8, "weight": 3, "healthy": True},
            {"id": 2, "active_conn": 3, "weight": 2, "healthy": True},
            {"id": 3, "active_conn": 5, "weight": 1, "healthy": True}
        ]
    }

    assert lc.select_server(state) == 2


def test_lc_failed_server():

    lc = LeastConnections()

    state = {
        "servers": [
            {"id": 1, "active_conn": 8, "weight": 3, "healthy": True},
            {"id": 2, "active_conn": 0, "weight": 2, "healthy": False},
            {"id": 3, "active_conn": 5, "weight": 1, "healthy": True}
        ]
    }

    assert lc.select_server(state) == 3


def test_lc_equal():

    lc = LeastConnections()

    state = {
        "servers": [
            {"id": 1, "active_conn": 3, "weight": 3, "healthy": True},
            {"id": 2, "active_conn": 3, "weight": 2, "healthy": True},
            {"id": 3, "active_conn": 3, "weight": 1, "healthy": True}
        ]
    }

    assert lc.select_server(state) == 1


def test_lc_no_server():

    lc = LeastConnections()

    state = {
        "servers": [
            {"id": 1, "active_conn": 0, "weight": 3, "healthy": False},
            {"id": 2, "active_conn": 0, "weight": 2, "healthy": False},
            {"id": 3, "active_conn": 0, "weight": 1, "healthy": False}
        ]
    }

    assert lc.select_server(state) is None
