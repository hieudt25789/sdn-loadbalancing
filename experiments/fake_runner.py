#!/usr/bin/env python3
"""Runner GIA: tao CSV dung dinh dang de thu cong cu. SO LIEU KHONG CO Y NGHIA.
Dung: fake_runner.py <algo> <scenario> <run_id> <outdir>
FAKE_FAIL="K2_lc_run3" -> lan chay do bi loi co y (de thu run_all.sh).
"""
import csv
import os
import random
import sys
import zlib


def main():
    algo, scenario, run_id, outdir = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    name = f"{scenario}_{algo}_run{run_id}"
    if os.environ.get("FAKE_FAIL") == name:
        print("loi gia lap", file=sys.stderr)
        sys.exit(1)

    rng = random.Random(zlib.crc32(name.encode()))
    base = {"rr": 60.0, "wrr": 55.0, "lc": 50.0}[algo]
    if scenario == "K2" and algo == "rr":
        base *= 1.8
    spike_gain = {"rr": 3.0, "wrr": 2.5, "lc": 1.6}[algo]
    weights = [3, 2, 1] if (scenario == "K2" and algo == "wrr") else [1, 1, 1]

    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, name + ".csv")
    t0 = 1_700_000_000.0
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["timestamp", "algo", "scenario", "run_id", "server_id", "status", "rt_ms"])
        for i in range(600):
            t = i * 0.1
            factor = spike_gain if (scenario == "K4" and 20 <= t < 30) else 1.0
            if rng.random() < 0.02:
                w.writerow([f"{t0 + t:.3f}", algo, scenario, run_id, "", "timeout", "5000.0"])
                continue
            sid = rng.choices([1, 2, 3], weights)[0]
            rt = base * factor * rng.lognormvariate(0, 0.5)
            w.writerow([f"{t0 + t:.3f}", algo, scenario, run_id, sid, "200", f"{rt:.1f}"])
    print("[FAKE] da ghi", path)


if __name__ == "__main__":
    main()
