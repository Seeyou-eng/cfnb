"""Uppcoder 入口：提供 ip.txt，并每 30 分钟跑一轮 cfnb 优选。"""
import os
import subprocess
import sys
import threading
import time

from flask import Flask, send_file

BASE = os.path.dirname(os.path.abspath(__file__))
IP_FILE = os.path.join(BASE, "ip.txt")
INTERVAL = int(os.environ.get("CFNB_INTERVAL", "1800"))

app = Flask(__name__)
STATUS = {"runs": 0, "last_run": None, "last_rc": None, "last_log": ""}


def run_once():
    """跑一轮 main.py（顺序执行，跑完再等下一轮）。"""
    try:
        p = subprocess.run(
            [sys.executable, "main.py"],
            cwd=BASE, capture_output=True, text=True, timeout=3600,
        )
        STATUS["runs"] += 1
        STATUS["last_run"] = time.strftime("%Y-%m-%d %H:%M:%S")
        STATUS["last_rc"] = p.returncode
        STATUS["last_log"] = (p.stdout or "")[-1500:] + (p.stderr or "")[-500:]
    except Exception as e:  # noqa: BLE001 - 循环不能因为一次异常就死掉
        STATUS["last_run"] = time.strftime("%Y-%m-%d %H:%M:%S")
        STATUS["last_rc"] = "error"
        STATUS["last_log"] = str(e)


def loop():
    while True:
        run_once()
        time.sleep(INTERVAL)


@app.route("/")
def index():
    n = 0
    if os.path.exists(IP_FILE):
        with open(IP_FILE, encoding="utf-8") as f:
            n = sum(1 for _ in f)
    return (
        f"cfnb 优选服务运行中。已跑 {STATUS['runs']} 轮，"
        f"上次：{STATUS['last_run']}（退出码 {STATUS['last_rc']}），"
        f"当前 ip.txt 共 {n} 行。订阅地址：/ip.txt"
    )


@app.route("/ip.txt")
def ip_txt():
    if os.path.exists(IP_FILE):
        return send_file(IP_FILE, mimetype="text/plain")
    return "ip.txt 尚未生成，首次优选进行中，请稍后再试。", 503


if __name__ == "__main__":
    threading.Thread(target=loop, daemon=True).start()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
