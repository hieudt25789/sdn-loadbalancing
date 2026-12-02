import pytest

from analyze import jain, metrics, percentile


def make_rows():
    data = [("1", "200", 10), ("2", "200", 20), ("3", "200", 30), ("1", "200", 40),
            ("2", "200", 50), ("3", "200", 60), ("1", "200", 70), ("2", "200", 80),
            ("", "timeout", 5000), ("3", "503", 15)]
    return [{"timestamp": str(1000 + i), "algo": "rr", "scenario": "K1", "run_id": "1",
             "server_id": s, "status": st, "rt_ms": str(rt)}
            for i, (s, st, rt) in enumerate(data)]


def test_percentile():
    assert percentile([10, 20, 30, 40, 50, 60, 70, 80], 95) == pytest.approx(76.5)
    assert percentile([7], 95) == 7


def test_metrics_by_hand():
    m = metrics(make_rows())
    assert m["n_total"] == 10 and m["n_ok"] == 8
    assert m["error_pct"] == pytest.approx(20.0)
    assert m["rt_mean_ms"] == pytest.approx(45.0)
    assert m["rt_p95_ms"] == pytest.approx(76.5)
    assert m["throughput_rps"] == pytest.approx(8 / 9)
    assert m["jain"] == pytest.approx(64 / 66)          # dem (3, 3, 2)


def test_jain_with_weights():
    assert jain([30, 20, 10], (3, 2, 1)) == pytest.approx(1.0)
    assert jain([20, 20, 20], (3, 2, 1)) == pytest.approx(0.823, abs=1e-3)


def test_skip():
    m = metrics(make_rows(), skip=8)
    assert m["n_total"] == 2
