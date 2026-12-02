#!/usr/bin/env bash
set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

MODE="${1:-EQUAL}"
MODE="$(echo "$MODE" | tr '[:lower:]' '[:upper:]')"

case "$MODE" in
    EQUAL|K1|K2) ;;
    *)
        echo "Usage: ./start.sh [EQUAL|K1|K2]"
        exit 1
        ;;
esac

RYU_MANAGER="$HOME/ryu-env/bin/ryu-manager"
CONTROLLER="controller/load_balancer.py"

mkdir -p logs

if [ ! -x "$RYU_MANAGER" ]; then
    echo "ERROR: Không tìm thấy Ryu tại $RYU_MANAGER"
    exit 1
fi

if pgrep -f '[r]yu-manager.*controller/' >/dev/null; then
    echo "ERROR: Đã có Ryu controller đang chạy."
    exit 1
fi

if pgrep -f '[p]ython3 topology/topology.py' >/dev/null; then
    echo "ERROR: Mininet topology đang chạy."
    exit 1
fi

echo "Yêu cầu quyền root để Ryu truy cập Mininet namespace..."
sudo -v

echo "Starting Ryu controller as root..."
sudo -n nohup "$RYU_MANAGER" \
    --ofp-tcp-listen-port 6633 "$CONTROLLER" \
    > logs/controller.log 2>&1 &

sleep 3

CONTROLLER_PID="$(pgrep -f '[r]yu-manager.*controller/load_balancer.py' | head -n 1 || true)"

if [ -z "$CONTROLLER_PID" ]; then
    echo "ERROR: Ryu không khởi động được."
    echo "Kiểm tra logs/controller.log"
    exit 1
fi

echo "$CONTROLLER_PID" > logs/controller.pid
echo "Ryu started. PID=$CONTROLLER_PID"

echo "Starting Mininet with MODE=$MODE..."
echo "Nhấn Ctrl+C tại Mininet CLI để kết thúc topology."

sudo env MODE="$MODE" /usr/bin/python3 topology/topology.py
