from results_writer import write_result

write_result(
    algo="lc",
    scenario="K3",
    run_id=2,
    server_id=2,
    status=200,
    rt_ms=143.7
)

write_result(
    algo="lc",
    scenario="K3",
    run_id=2,
    server_id=1,
    status=200,
    rt_ms=125.4
)

print("CSV test completed")
