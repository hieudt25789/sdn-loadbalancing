"""Dinh nghia 5 kich ban. Dung chung cho loadgen, analyze, plot va runner."""

MIX_BASE = {"/": 0.9, "/heavy": 0.1}

SCENARIOS = {
    # mode: "homo" (server giong nhau) hoac "hetero" (manh yeu 3:2:1) -> Nguoi 1 dung o topo.py
    # rate: yeu cau/giay (tong). spike = (giay bat dau, giay ket thuc, he so nhan toc do).
    # fail = (server_id, giay tat, giay bat lai) -> runner xu ly, khong phai loadgen.
    "K1": {"mode": "homo",   "rate": 150, "duration": 60, "mix": MIX_BASE},
    "K2": {"mode": "hetero", "rate": 100, "duration": 60, "mix": MIX_BASE},
    "K3": {"mode": "homo",   "rate": 100, "duration": 60,
           "mix": {"/": 0.6, "/heavy": 0.2, "/slow": 0.2}},
    "K4": {"mode": "homo",   "rate": 150, "duration": 60, "mix": MIX_BASE,
           "spike": (20, 30, 2.5)},
    "K5": {"mode": "homo",   "rate": 150, "duration": 60, "mix": MIX_BASE,
           "fail": (3, 20, 40)},
}

# Trong so de tinh do deu tai (Jain). Mac dinh (1, 1, 1).
WEIGHTS = {"K2": (3, 2, 1)}
