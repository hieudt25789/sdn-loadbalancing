#!/usr/bin/env python3
"""Sinh tai mo (open-loop) cho thi nghiem can bang tai.

- Yeu cau den theo qua trinh Poisson, KHONG cho yeu cau truoc xong.
- Moi yeu cau mo 1 ket noi TCP moi (Connection: close) de controller chon server
  theo goi SYN. TUYET DOI khong dung keep-alive.
- Chi dung thu vien chuan; chay duoc tren Windows (thu voi web/server.py) lan trong Mininet.

Vi du:
  python experiments/loadgen.py --scenario K4 --algo rr --run-id 1 \
      --target 10.0.0.100:80 --out results/K4_rr_run1.csv
"""
import argparse
import csv
import http.client
import os
import random
import socket
import statistics
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scenarios import SCENARIOS  # noqa: E402

HEADER = ["timestamp", "algo", "scenario", "run_id", "server_id", "status", "rt_ms"]


def parse_mix(text):
    mix = {}
    for part in text.split(","):
        path, weight = part.rsplit(":", 1)
        mix[path] = float(weight)
    return mix


def parse_spike(text):
    a, b, k = text.split(":")
    return (float(a), float(b), float(k))


def rate_at(t, rate, spike):
    if spike and spike[0] <= t < spike[1]:
        return rate * spike[2]
    return rate


def one_request(host, port, path, timeout):
    sent_at = time.time()
    t0 = time.perf_counter()
    status, server_id = "timeout", ""
    conn = http.client.HTTPConnection(host, port, timeout=timeout)
    try:
        conn.request("GET", path, headers={"Connection": "close"})
        resp = conn.getresponse()
        body = resp.read().decode("utf-8", "replace")
        status = str(resp.status)
        first = body.split("\n", 1)[0].strip()
        if first.startswith("server "):
            server_id = first.split()[1]
    except socket.timeout:
        status = "timeout"
    except (OSError, http.client.HTTPException):
        status = "error"
    finally:
        conn.close()
    rt_ms = (time.perf_counter() - t0) * 1000
    return [f"{sent_at:.3f}", server_id, status, f"{rt_ms:.1f}", path]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", required=True, choices=list(SCENARIOS))
    ap.add_argument("--algo", required=True)
    ap.add_argument("--run-id", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--target", default="10.0.0.100:80")
    ap.add_argument("--rate", type=float, help="ghi de toc do cua kich ban (yeu cau/giay)")
    ap.add_argument("--scale", type=float, default=1.0, help="nhan toc do (de hieu chinh tai)")
    ap.add_argument("--share", type=float, default=1.0,
                    help="phan tai cua tien trinh nay (vi du 0.5 khi chay tren 2 client)")
    ap.add_argument("--duration", type=float)
    ap.add_argument("--mix", help='vi du "/:0.9,/heavy:0.1"')
    ap.add_argument("--spike", help='vi du "20:30:2.5"')
    ap.add_argument("--timeout", type=float, default=5.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--workers", type=int, default=600)
    a = ap.parse_args()

    sc = SCENARIOS[a.scenario]
    rate = (a.rate if a.rate else sc["rate"]) * a.scale * a.share
    duration = a.duration or sc["duration"]
    mix = parse_mix(a.mix) if a.mix else sc["mix"]
    spike = parse_spike(a.spike) if a.spike else sc.get("spike")
    host, port = a.target.rsplit(":", 1)
    port = int(port)
    rng = random.Random(a.seed)
    paths = list(mix)
    probs = [mix[p] for p in paths]

    rows, lags = [], []
    lock = threading.Lock()

    def task(path, planned):
        lag = (time.perf_counter() - planned) * 1000     # tre so voi lich
        r = one_request(host, port, path, a.timeout)
        with lock:
            rows.append(r)
            lags.append(lag)

    t_start = time.perf_counter()
    t = 0.0
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        while True:
            t += rng.expovariate(rate_at(t, rate, spike))
            if t >= duration:
                break
            planned = t_start + t
            wait = planned - time.perf_counter()
            if wait > 0:
                time.sleep(wait)
            pool.submit(task, rng.choices(paths, probs)[0], planned)

    rows.sort(key=lambda r: float(r[0]))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        for ts, sid, status, rt, _path in rows:
            w.writerow([ts, a.algo, a.scenario, a.run_id, sid, status, rt])

    ok = sum(1 for r in rows if r[2] == "200")
    print(f"[loadgen] {a.scenario} {a.algo} run{a.run_id}: gui {len(rows)}, "
          f"thanh cong {ok}, loi {len(rows) - ok}", file=sys.stderr)
    print("[loadgen] loai trang:", dict(Counter(r[4] for r in rows)), file=sys.stderr)
    if lags:
        print(f"[loadgen] tre lich: trung binh {statistics.mean(lags):.1f} ms, "
              f"lon nhat {max(lags):.1f} ms", file=sys.stderr)
        if max(lags) > 100:
            print("[loadgen] CANH BAO: bo sinh tai tre >100 ms, so lieu co the sai lech "
                  "(giam --scale hoac tang --workers)", file=sys.stderr)


if __name__ == "__main__":
    main()
