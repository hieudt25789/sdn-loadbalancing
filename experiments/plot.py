#!/usr/bin/env python3
"""Ve bieu do tu summary.csv va CSV tho.
Dung: python experiments/plot.py results_fake      (chay analyze.py truoc)
Ket qua: <thu muc>/charts/*.png
"""
import csv
import glob
import os
import statistics
import sys
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scenarios import SCENARIOS  # noqa: E402

ALGOS = ["rr", "wrr", "lc"]
LABEL = {"rr": "Round Robin", "wrr": "Weighted Round Robin", "lc": "Least-Connections"}
CHARTS = [
    ("rt_mean_ms", "Thời gian phản hồi trung bình", "Thời gian phản hồi trung bình (ms)"),
    ("rt_p95_ms", "Thời gian phản hồi p95", "Thời gian phản hồi p95 (ms)"),
    ("throughput_rps", "Thông lượng", "Thông lượng (yêu cầu/giây)"),
    ("error_pct", "Tỷ lệ lỗi", "Tỷ lệ lỗi (%)"),
    ("jain", "Độ đồng đều tải", "Chỉ số Jain (1 = đều hoàn toàn)"),
]


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def bar_chart(summary, metric, title, ylabel, out):
    scenarios = sorted({r["scenario"] for r in summary})
    width = 0.25
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for j, algo in enumerate(ALGOS):
        means, errs = [], []
        for sc in scenarios:
            r = next((x for x in summary if x["scenario"] == sc and x["algo"] == algo), None)
            means.append(float(r[metric + "_mean"]) if r else 0.0)
            errs.append(float(r[metric + "_std"]) if r else 0.0)
        xs = [i + (j - 1) * width for i in range(len(scenarios))]
        ax.bar(xs, means, width, yerr=errs, capsize=3, label=LABEL[algo])
    ax.set_xticks(range(len(scenarios)))
    ax.set_xticklabels(scenarios)
    ax.set_xlabel("Kịch bản")
    ax.set_ylabel(ylabel)
    ax.set_title(title + " (trung bình ± độ lệch chuẩn giữa các lần chạy)")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def timeline(folder, scenario, out):
    data = defaultdict(lambda: defaultdict(list))          # algo -> giay -> [rt]
    for path in glob.glob(os.path.join(folder, f"{scenario}_*_run*.csv")):
        rows = read_csv(path)
        if not rows:
            continue
        t0 = min(float(r["timestamp"]) for r in rows)
        for r in rows:
            if r["status"] == "200":
                data[r["algo"]][int(float(r["timestamp"]) - t0)].append(float(r["rt_ms"]))
    if not data:
        return
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for algo in ALGOS:
        if algo in data:
            secs = sorted(data[algo])
            ax.plot(secs, [statistics.mean(data[algo][s]) for s in secs], label=LABEL[algo])
    sc = SCENARIOS[scenario]
    if "spike" in sc:
        ax.axvspan(sc["spike"][0], sc["spike"][1], color="gray", alpha=0.15,
                   label="Tải tăng đột biến")
    if "fail" in sc:
        ax.axvspan(sc["fail"][1], sc["fail"][2], color="red", alpha=0.10,
                   label=f"Server {sc['fail'][0]} lỗi")
    ax.set_xlabel("Thời gian từ lúc bắt đầu (giây)")
    ax.set_ylabel("Thời gian phản hồi trung bình (ms)")
    ax.set_title(f"Diễn biến thời gian phản hồi theo thời gian, kịch bản {scenario}")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else "results"
    summary_path = os.path.join(folder, "summary.csv")
    if not os.path.exists(summary_path):
        sys.exit("Chua co summary.csv: chay analyze.py truoc")
    summary = read_csv(summary_path)
    out_dir = os.path.join(folder, "charts")
    os.makedirs(out_dir, exist_ok=True)
    for metric, title, ylabel in CHARTS:
        bar_chart(summary, metric, title, ylabel, os.path.join(out_dir, metric + ".png"))
    for sc in ("K4", "K5"):
        timeline(folder, sc, os.path.join(out_dir, f"timeline_{sc}.png"))
    print("Da ve", len(os.listdir(out_dir)), "bieu do trong", out_dir)


if __name__ == "__main__":
    main()
