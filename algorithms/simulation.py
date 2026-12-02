
import heapq
import random
import statistics

from algorithms.round_robin import RoundRobin
from algorithms.weighted_round_robin import WeightedRoundRobin
from algorithms.least_connections import LeastConnections


N_REQUESTS = 10000
BASE_SERVICE_TIME = 0.010

# Cau hinh 5 kich ban
SCENARIOS = {
    "K1": {
        "weights": {1: 1, 2: 1, 3: 1},
        "healthy": [1, 2, 3],
        "arrival_interval": 0.005,
        "variable_processing": False,
        "burst": False
    },

    "K2": {
        "weights": {1: 3, 2: 2, 3: 1},
        "healthy": [1, 2, 3],
        "arrival_interval": 0.002,
        "variable_processing": False,
        "burst": False
    },

    "K3": {
        "weights": {1: 1, 2: 1, 3: 1},
        "healthy": [1, 2, 3],
        "arrival_interval": 0.005,
        "variable_processing": True,
        "burst": False
    },

    "K4": {
        "weights": {1: 1, 2: 1, 3: 1},
        "healthy": [1, 2, 3],
        "arrival_interval": 0.005,
        "variable_processing": False,
        "burst": True
    },

    "K5": {
        "weights": {1: 1, 2: 1, 3: 1},
        "healthy": [1, 2],
        "arrival_interval": 0.007,
        "variable_processing": False,
        "burst": False
    }
}


def create_algorithm(name):
    if name == "rr":
        return RoundRobin()

    if name == "wrr":
        return WeightedRoundRobin()

    if name == "lc":
        return LeastConnections()

    raise ValueError("Unknown algorithm: " + name)


def get_arrival_time(index, config):

    if config["burst"]:

        half = N_REQUESTS // 2

        if index < half:
            return index * 0.005

        first_phase_time = half * 0.005

        return (
            first_phase_time
            + (index - half) * 0.0005
        )

    return index * config["arrival_interval"]


def simulate(algorithm, scenario="K1", seed=42):

    config = SCENARIOS[scenario]
    rng = random.Random(seed)

    weights = config["weights"]
    healthy_ids = config["healthy"]

    finish_heap = {
        1: [],
        2: [],
        3: []
    }

    next_available = {
        1: 0.0,
        2: 0.0,
        3: 0.0
    }

    state = {
        "servers": [
            {
                "id": sid,
                "active_conn": 0,
                "weight": weights[sid],
                "healthy": sid in healthy_ids
            }
            for sid in [1, 2, 3]
        ]
    }

    response_times = []
    distribution = {1: 0, 2: 0, 3: 0}

    failed_requests = 0
    completion_times = []

    for i in range(N_REQUESTS):

        arrival = get_arrival_time(i, config)

        # Cap nhat so request con dang xu ly hoac dang cho
        for server in state["servers"]:

            sid = server["id"]

            while (
                finish_heap[sid]
                and finish_heap[sid][0] <= arrival
            ):
                heapq.heappop(finish_heap[sid])

            server["active_conn"] = len(
                finish_heap[sid]
            )

        # Chon server
        server_id = algorithm.select_server(state)

        if server_id is None:
            failed_requests += 1
            continue

        # Thoi gian xu ly request
        if config["variable_processing"]:

            processing = rng.uniform(
                0.005, 0.030
            )

        else:

            processing = rng.uniform(
                0.008, 0.012
            )

        # Thoi gian xu ly phu thuoc nang luc server
        service_time = (
            processing / weights[server_id]
        )

        # Moi server co mot worker xu ly tuan tu
        start = max(
            arrival,
            next_available[server_id]
        )

        finish = start + service_time

        next_available[server_id] = finish

        heapq.heappush(
            finish_heap[server_id],
            finish
        )

        response_time = finish - arrival

        response_times.append(response_time)
        completion_times.append(finish)

        distribution[server_id] += 1

    if response_times:

        response_times.sort()

        average_rt = statistics.mean(response_times)

        p95_index = max(
            0,
            int(0.95 * len(response_times)) - 1
        )

        p95_rt = response_times[p95_index]

        total_time = max(completion_times)

        throughput = (
            len(response_times) / total_time
            if total_time > 0 else 0
        )

    else:

        average_rt = 0
        p95_rt = 0
        throughput = 0

    failure_rate = (
        failed_requests / N_REQUESTS * 100
    )

    return {
        "average_ms": average_rt * 1000,
        "p95_ms": p95_rt * 1000,
        "throughput": throughput,
        "distribution": distribution,
        "failed_requests": failed_requests,
        "failure_rate": failure_rate,
        "completed_requests": len(response_times)
    }

