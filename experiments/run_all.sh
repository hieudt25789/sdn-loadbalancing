#!/bin/bash
# Chay toan bo ma tran thi nghiem.
# Bien moi truong (deu tuy chon):
#   SCENARIOS="K1 K2 K3 K4"   ALGOS="rr wrr lc"   RUNS=5   OUT=results
#   PY=python3 (tren Windows Git Bash dat PY=python)
#   RUNNER="lenh chay 1 lan" -> goi: $RUNNER <algo> <scenario> <run_id> <outdir>
#   FORCE=1 -> chay lai ca file da co
cd "$(dirname "$0")/.." || exit 1
PY="${PY:-python3}"
SCENARIOS="${SCENARIOS:-K1 K2 K3 K4}"
ALGOS="${ALGOS:-rr wrr lc}"
RUNS="${RUNS:-5}"
OUT="${OUT:-results}"
RUNNER="${RUNNER:-$PY experiments/fake_runner.py}"

mkdir -p "$OUT/logs"
rm -f "$OUT/failed.txt"
ok=0; fail=0; total=0

# Vong ngoai: kich ban -> lan chay -> giai thuat, de 3 giai thuat xen ke nhau
# trong cung mot "luot", tranh sai lech do may nong/nguoi theo thoi gian.
for sc in $SCENARIOS; do
  for run in $(seq 1 "$RUNS"); do
    for algo in $ALGOS; do
      total=$((total + 1))
      name="${sc}_${algo}_run${run}"
      f="$OUT/${name}.csv"
      if [ -s "$f" ] && [ -z "$FORCE" ]; then
        echo "[bo qua] $name da co"
        ok=$((ok + 1))
        continue
      fi
      echo "[chay] $name"
      if $RUNNER "$algo" "$sc" "$run" "$OUT" > "$OUT/logs/${name}.log" 2>&1 && [ -s "$f" ]; then
        ok=$((ok + 1))
      else
        echo "[LOI] $name (xem $OUT/logs/${name}.log)"
        rm -f "$f"
        echo "$name" >> "$OUT/failed.txt"
        fail=$((fail + 1))
      fi
    done
  done
done

echo "Xong: $ok/$total thanh cong, $fail loi"
[ "$fail" -gt 0 ] && echo "Danh sach loi: $OUT/failed.txt"
exit 0
