
import csv
import os

from algorithms.simulation import (
    simulate,
    SCENARIOS,
    create_algorithm
)


def main():

    os.makedirs("experiments", exist_ok=True)

    filename = "experiments/simulation_summary.csv"

    with open(
        filename,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "scenario",
            "algo",
            "average_rt_ms",
            "p95_ms",
            "throughput_rps",
            "completed_requests",
            "failed_requests",
            "failure_rate_pct",
            "server_1",
            "server_2",
            "server_3"
        ])

        for scenario in SCENARIOS:

            print("\n==========", scenario, "==========")

            for name in ["rr", "wrr", "lc"]:

                algorithm = create_algorithm(name)

                result = simulate(
                    algorithm,
                    scenario=scenario,
                    seed=42
                )

                distribution = result["distribution"]

                writer.writerow([
                    scenario,
                    name,
                    round(result["average_ms"], 3),
                    round(result["p95_ms"], 3),
                    round(result["throughput"], 3),
                    result["completed_requests"],
                    result["failed_requests"],
                    round(result["failure_rate"], 3),
                    distribution[1],
                    distribution[2],
                    distribution[3]
                ])

                print("Algorithm:", name.upper())
                print(
                    "Average RT:",
                    round(result["average_ms"], 3),
                    "ms"
                )
                print(
                    "P95:",
                    round(result["p95_ms"], 3),
                    "ms"
                )
                print(
                    "Throughput:",
                    round(result["throughput"], 3),
                    "requests/s"
                )
                print(
                    "Distribution:",
                    distribution
                )
                print(
                    "Failure rate:",
                    round(result["failure_rate"], 3),
                    "%"
                )

    print("\nExport completed!")
    print("File:", filename)


if __name__ == "__main__":
    main()

