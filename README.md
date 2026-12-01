# SDN Load Balancing

## 1. Giới thiệu

Dự án nghiên cứu và mô phỏng bài toán cân bằng tải cho cụm Web Server trên mạng Software-Defined Networking (SDN).

Mục tiêu là xây dựng và đánh giá các thuật toán phân phối yêu cầu HTTP đến các máy chủ nhằm cải thiện hiệu năng hệ thống.

## 2. Các thuật toán

- Round Robin (RR)
- Weighted Round Robin (WRR)
- Least Connections (LC)

## 3. Cấu trúc dự án

- `algorithms/`: Mã nguồn các thuật toán và mô phỏng.
- `tests/`: Các chương trình kiểm thử.
- `web/`: Web Server sử dụng Flask.
- `experiments/`: Kết quả mô phỏng và ảnh minh chứng.
- `results/`: Dữ liệu thực nghiệm CSV.

## 4. Cài đặt

```bash
git clone <GITHUB_REPOSITORY_URL>
cd SDN-Load-Balancing

python3 -m venv venv
source venv/bin/activate

pip install flask pytest numpy matplotlib
```

## 5. Chạy kiểm thử

```bash
pytest -v
```

## 6. Chạy Web Server

```bash
python3 web/app.py
```

Truy cập: http://127.0.0.1:5000

## 7. Kết quả

Các kết quả mô phỏng và thực nghiệm được lưu trong:

- `experiments/simulation_summary.csv`
- `results/
