#!/usr/bin/env python3
import json
import os
import re
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 7921
CACHE = {
    "cpu_percent": 0.0,
    "cpu_user": 0.0,
    "cpu_sys": 0.0,
    "mem_used_gb": 0.0,
    "mem_total_gb": 16.0,
    "mem_percent": 0.0,
    "load_1m": 0.0,
    "net_down_bps": 0.0,
    "net_up_bps": 0.0,
}
LOCK = threading.Lock()


def get_total_mem_bytes() -> int:
    try:
        out = subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True).strip()
        return int(out)
    except Exception:
        return 16 * 1024**3


def get_net_bytes() -> tuple[int, int]:
    """讀取所有實體網卡 (en0, en1...) 累計收發位元組數"""
    try:
        out = subprocess.check_output(["netstat", "-ib"], text=True, timeout=3)
        lines = out.splitlines()
        if not lines:
            return 0, 0

        headers = lines[0].split()
        ib_idx = headers.index("Ibytes")
        ob_idx = headers.index("Obytes")

        total_in = 0
        total_out = 0
        for line in lines[1:]:
            parts = line.split()
            if len(parts) <= max(ib_idx, ob_idx):
                continue
            iface = parts[0]
            # 僅統計實體乙太網路/Wi-Fi 介面且為 <Link#> 層級，避免重複計算 IPv4/IPv6
            if re.match(r"^en\d+$", iface) and "<Link#" in line:
                try:
                    total_in += int(parts[ib_idx])
                    total_out += int(parts[ob_idx])
                except ValueError:
                    continue
        return total_in, total_out
    except Exception:
        return 0, 0


TOTAL_MEM_BYTES = get_total_mem_bytes()
TOTAL_MEM_GB = round(TOTAL_MEM_BYTES / (1024**3), 1)


def sample_metrics():
    prev_in, prev_out = get_net_bytes()
    prev_time = time.monotonic()

    while True:
        try:
            # 1. 即時 CPU 佔用
            top_out = subprocess.check_output(
                ["top", "-l", "2", "-n", "0", "-s", "0"],
                text=True,
                stderr=subprocess.DEVNULL,
                timeout=5,
            )
            cpu_matches = re.findall(
                r"CPU usage:\s*([\d.]+)%\s*user,\s*([\d.]+)%\s*sys,\s*([\d.]+)%\s*idle",
                top_out,
            )
            if cpu_matches:
                u, s, _ = map(float, cpu_matches[-1])
                cpu_total = round(min(100.0, u + s), 1)
            else:
                u, s, cpu_total = 0.0, 0.0, 0.0

            # 2. 實體記憶體使用量
            vm_out = subprocess.check_output(["vm_stat"], text=True, timeout=3)
            ps_match = re.search(r"page size of (\d+) bytes", vm_out)
            page_size = int(ps_match.group(1)) if ps_match else 16384

            pages = {}
            for key in ["Pages active", "Pages wired down", "Pages occupied by compressor"]:
                m = re.search(rf"{key}:\s+(\d+)\.", vm_out)
                pages[key] = int(m.group(1)) if m else 0

            used_bytes = sum(pages.values()) * page_size
            used_gb = round(used_bytes / (1024**3), 1)
            mem_pct = round(min(100.0, (used_bytes / TOTAL_MEM_BYTES) * 100.0), 1)

            # 3. 系統 1 分鐘平均負載
            load_1m = round(os.getloadavg()[0], 2)

            # 4. 即時網路上下行速度 (Bytes/sec)
            curr_in, curr_out = get_net_bytes()
            curr_time = time.monotonic()
            dt = max(0.1, curr_time - prev_time)

            down_bps = max(0.0, (curr_in - prev_in) / dt) if prev_in > 0 else 0.0
            up_bps = max(0.0, (curr_out - prev_out) / dt) if prev_out > 0 else 0.0
            prev_in, prev_out, prev_time = curr_in, curr_out, curr_time

            with LOCK:
                CACHE.update(
                    {
                        "cpu_percent": cpu_total,
                        "cpu_user": round(u, 1),
                        "cpu_sys": round(s, 1),
                        "mem_used_gb": used_gb,
                        "mem_total_gb": TOTAL_MEM_GB,
                        "mem_percent": mem_pct,
                        "load_1m": load_1m,
                        "net_down_bps": round(down_bps, 1),
                        "net_up_bps": round(up_bps, 1),
                    }
                )
        except Exception:
            pass
        time.sleep(1.2)


class StatsHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/stats"):
            with LOCK:
                payload = json.dumps(CACHE).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(payload)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    t = threading.Thread(target=sample_metrics, daemon=True)
    t.start()
    server = ThreadingHTTPServer(("127.0.0.1", PORT), StatsHandler)
    server.serve_forever()
