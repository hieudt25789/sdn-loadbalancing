#!/usr/bin/env python3
"""Tinh chi so tu CSV ket qua.
Dung: python experiments/analyze.py results [--skip 5]
Ghi:  <thu muc>/summary_runs.csv (tung lan chay), <thu muc>/summary.csv (trung binh +- do lech chuan)
"""
import argparse
import csv
import glob
import math
import os
import statistics
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scenarios import WEIGHTS  # noqa: E402

AGG = ["rt_mean_ms", "rt_p95_ms", "throughput_rps", "error_pct", "jain",
       "share_s1", "share_s2", "share_s3"]


def percentile(values, p):
    s = sorted(values)
    if not s:
        return float("nan")
    k = (len(s) - 1) * p / 100
    f = int(k)
    c = min(f + 1, len(s) - 1)
    return s[f] + (s[c] - s[f]) * (k - f)


def jain(counts, weights):
    x = [c / w for c, w in zip(counts, weights)]
    s2 = sum(v * v for v in x)
    return (sum(x) ** 2) / (len(x) * s2) if s2 else 0.0


def metrics(rows, weights=(1, 1, 1), skip=0.0):
    if not rows:
        return None
    t0 = min(float(r["timestamp"]) for r in rows)
    rows = [r for r in rows if float(r["timestamp"]) - t0 >= skip]
    if not rows:
        return None
    ok = [r for r in rows if r["status"] == "200"]
    rts = [float(r["rt_ms"]) for r in ok]
    ts = [float(r["timestamp"]) for r in rows]
    span = max(ts) - min(ts)
    counts = [sum(1 for r in ok if r["server_id"] == str(i + 1)) for i in range(len(weights))]
    total_ok = sum(counts) or 1
    return {
        "n_total": len(rows),
        "n_ok": len(ok),
        "error_pct": 100 * (len(rows) - len(ok)) / len(rows),
        "rt_mean_ms": statistics.mean(rts) if rts else float("nan"),
        "rt_p95_ms": percentile(rts, 95),
        "throughput_rps": len(ok) / span if span > 0 else 0.0,
        "jain": jain(counts, weights),
        "share_s1": 100 * counts[0] / total_ok,
        "share_s2": 100 * counts[1] / total_ok,
        "share_s3": 100 * counts[2] / total_ok,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", nargs="?", default="results")
    ap.add_argument("--skip", type=float, default=0.0, help="bo N giay dau moi lan chay")
    a = ap.parse_args()

    per_run = []
    for path in sorted(glob.glob(os.path.join(a.folder, "K*_run*.csv"))):
        with open(path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        if not rows:
            print("Bo qua file rong:", path)
            continue
        r0 = rows[0]
        m = metrics(rows, WEIGHTS.get(r0["scenario"], (1, 1, 1)), a.skip)
        if m is None:
            continue
        m.update(scenario=r0["scenario"], algo=r0["algo"], run_id=r0["run_id"])
        per_run.append(m)

    if not per_run:
        sys.exit("Khong co file CSV hop le trong " + a.folder)

    fields = ["scenario", "algo", "run_id", "n_total", "n_ok"] + AGG
    with open(os.path.join(a.folder, "summary_runs.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for m in per_run:
            w.writerow({k: (round(v, 3) if isinstance(v, float) else v) for k, v in m.items()})

    groups = defaultdict(list)
    for m in per_run:
        groups[(m["scenario"], m["algo"])].append(m)

    summary = []
    for (sc, algo), ms in sorted(groups.items()):
        row = {"scenario": sc, "algo": algo, "n_runs": len(ms)}
        for k in AGG:
            vals = [m[k] for m in ms if not math.isnan(m[k])]
            row[k + "_mean"] = round(statistics.mean(vals), 3) if vals else float("nan")
            row[k + "_std"] = round(statistics.stdev(vals), 3) if len(vals) > 1 else 0.0
        summary.append(row)

    sfields = ["scenario", "algo", "n_runs"] + [k + s for k in AGG for s in ("_mean", "_std")]
    with open(os.path.join(a.folder, "summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=sfields)
        w.writeheader()
        w.writerows(summary)

    print(f"{'KB':3} {'algo':4} {'lan':>3} {'rt TB(ms)':>10} {'p95(ms)':>9} "
          f"{'req/s':>7} {'loi%':>6} {'jain':>6}")
    for r in summary:
        print(f"{r['scenario']:3} {r['algo']:4} {r['n_runs']:>3} "
              f"{r['rt_mean_ms_mean']:>10.1f} {r['rt_p95_ms_mean']:>9.1f} "
              f"{r['throughput_rps_mean']:>7.1f} {r['error_pct_mean']:>6.2f} {r['jain_mean']:>6.3f}")


if __name__ == "__main__":
    main()
