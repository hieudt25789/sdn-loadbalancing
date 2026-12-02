
from algorithms.round_robin import RoundRobin
from algorithms.weighted_round_robin import WeightedRoundRobin
from algorithms.least_connections import LeastConnections


rr = RoundRobin()
wrr = WeightedRoundRobin()
lc = LeastConnections()


state = {
    "servers": [
        {
            "id": 1,
            "active_conn": 4,
            "weight": 3,
            "healthy": True
        },
        {
            "id": 2,
            "active_conn": 2,
            "weight": 2,
            "healthy": True
        },
        {
            "id": 3,
            "active_conn": 0,
            "weight": 1,
            "healthy": False
        }
    ]
}


print("RR:", rr.select_server(state))
print("WRR:", wrr.select_server(state))
print("LC:", lc.select_server(state))
