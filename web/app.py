
from flask import Flask, jsonify
import time
import socket

app = Flask(__name__)

SERVER_NAME = socket.gethostname()


# Endpoint 1: Trang web nhe
@app.route("/")
def home():

    return jsonify({
        "server": SERVER_NAME,
        "page": "home",
        "message": "Hello from Web Server"
    })


# Endpoint 2: Xu ly tinh toan nang
@app.route("/heavy")
def heavy():

    start = time.perf_counter()

    total = 0

    for i in range(1000000):
        total += i * i

    processing_time = (
        time.perf_counter() - start
    )

    return jsonify({
        "server": SERVER_NAME,
        "page": "heavy",
        "result": total,
        "processing_time": processing_time
    })


# Endpoint 3: Xu ly cham
@app.route("/slow")
def slow():

    start = time.perf_counter()

    time.sleep(1.5)

    processing_time = (
        time.perf_counter() - start
    )

    return jsonify({
        "server": SERVER_NAME,
        "page": "slow",
        "processing_time": processing_time
    })


if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        threaded=True
    )
