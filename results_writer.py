
import csv
import os
import time


HEADER = [
    "timestamp",
    "algo",
    "scenario",
    "run_id",
    "server_id",
    "status",
    "rt_ms"
]


def write_result(
    algo,
    scenario,
    run_id,
    server_id,
    status,
    rt_ms,
    timestamp=None
):

    os.makedirs("results", exist_ok=True)

    filename = (
        f"results/{scenario}_{algo}_run{run_id}.csv"
    )

    file_exists = (
        os.path.exists(filename)
        and os.path.getsize(filename) > 0
    )

    if timestamp is None:
        timestamp = time.time()

    with open(
        filename,
        "a",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        if not file_exists:
            writer.writerow(HEADER)

        writer.writerow([
            timestamp,
            algo,
            scenario,
            run_id,
            "" if server_id is None else server_id,
            status,
            rt_ms
        ])
