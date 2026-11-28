#!/usr/bin/env python3
from __future__ import annotations
import json
import os
import re
import shutil
import subprocess
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT = 7921
DEFAULT_LAT = 22.1987
DEFAULT_LON = 113.5439
DEFAULT_CITY = "澳門"

CONFIG_DIR = Path.home() / "Library/Application Support/sub-screen-player"
AI_ENDPOINTS_PATH = CONFIG_DIR / "ai_endpoints.json"

DEFAULT_AI_ENDPOINTS = [
    {"name": "Ollama LLM", "url": "http://127.0.0.1:11434/api/tags"},
    {"name": "Local WebUI / API", "url": "http://127.0.0.1:8080/health"},
    {"name": "Agent Service", "url": "http://127.0.0.1:8000/docs"},
]

CACHE = {
    "cpu_percent": 0.0,
    "cpu_user": 0.0,
    "cpu_sys": 0.0,
    "gpu_percent": 0.0,
    "mem_used_gb": 0.0,
    "mem_total_gb": 16.0,
    "mem_percent": 0.0,
    "load_1m": 0.0,
    "net_down_bps": 0.0,
    "net_up_bps": 0.0,
    "disk_read_mbps": 0.0,
    "disk_write_mbps": 0.0,
    "soc_temp_c": None,
    "soc_power_w": None,
    "cpu_power_w": None,
    "gpu_power_w": None,
    "ane_power_w": None,
    "ai_services": [],
    "weather": {
        "city": DEFAULT_CITY,
        "temp_c": None,
        "apparent_c": None,
        "humidity": None,
        "code": -1,
        "desc": "更新中",
        "icon": "⛅",
    },
}
LOCK = threading.Lock()


def load_ai_endpoints() -> list[dict]:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if not AI_ENDPOINTS_PATH.exists():
        AI_ENDPOINTS_PATH.write_text(json.dumps(DEFAULT_AI_ENDPOINTS, ensure_ascii=False, indent=2), encoding="utf-8")
        return DEFAULT_AI_ENDPOINTS
    try:
        data = json.loads(AI_ENDPOINTS_PATH.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [x for x in data if isinstance(x, dict) and "name" in x and "url" in x]
    except Exception:
        pass
    return DEFAULT_AI_ENDPOINTS


def get_total_mem_bytes() -> int:
    try:
        out = subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True).strip()
        return int(out)
    except Exception:
        return 16 * 1024**3


def get_net_bytes() -> tuple[int, int]:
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
            if re.match(r"^en\d+$", parts[0]) and "<Link#" in line:
                try:
                    total_in += int(parts[ib_idx])
                    total_out += int(parts[ob_idx])
                except ValueError:
                    continue
        return total_in, total_out
    except Exception:
        return 0, 0


def get_disk_rw_bytes() -> tuple[int, int]:
    try:
        out = subprocess.check_output(
            ["ioreg", "-r", "-c", "IOBlockStorageDriver", "-w", "0"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=2,
        )
        reads = sum(int(m) for m in re.findall(r'"Bytes \(Read\)"=(\d+)', out))
        writes = sum(int(m) for m in re.findall(r'"Bytes \(Write\)"=(\d+)', out))
        return reads, writes
    except Exception:
        return 0, 0


def find_macmon() -> str | None:
    for path in ["/opt/homebrew/bin/macmon", "/usr/local/bin/macmon", shutil.which("macmon")]:
        if path and os.path.exists(path):
            return path
    return None


MACMON_BIN = find_macmon()


def get_gpu_percent_ioreg() -> float:
    try:
        out = subprocess.check_output(
            ["ioreg", "-r", "-d", "1", "-w", "0", "-c", "IOAccelerator"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=2,
        )
        m = re.search(r'"Device Utilization %"\s*=\s*(\d+)', out)
        if m:
            return round(min(100.0, float(m.group(1))), 1)
    except Exception:
        pass
    return 0.0


def get_apple_silicon_metrics() -> tuple[float | None, float | None, float, float | None, float | None, float | None]:
    gpu_pct = None
    if MACMON_BIN:
        try:
            out = subprocess.check_output(
                [MACMON_BIN, "pipe", "-s", "1"],
                text=True,
                stderr=subprocess.DEVNULL,
                timeout=4,
            ).strip()
            last_line = out.splitlines()[-1]
            data = json.loads(last_line)
            temp_obj = data.get("temp") or {}
            temp_c = (
                temp_obj.get("cpu_temp_avg")
                or temp_obj.get("gpu_temp_avg")
                or data.get("cpu_temp_avg")
            )
            all_p = data.get("all_power") or data.get("sys_power") or data.get("cpu_power")
            cpu_p = data.get("cpu_power")
            gpu_p = data.get("gpu_power")
            ane_p = data.get("ane_power")

            g_raw = data.get("gpu_usage")
            if isinstance(g_raw, list) and len(g_raw) >= 2:
                val = float(g_raw[1])
                gpu_pct = round(val * 100.0 if val <= 1.0 else val, 1)
            elif isinstance(g_raw, (int, float)):
                val = float(g_raw)
                gpu_pct = round(val * 100.0 if val <= 1.0 else val, 1)

            if gpu_pct is None:
                gpu_pct = get_gpu_percent_ioreg()

            return (
                round(float(temp_c), 1) if temp_c is not None else None,
                round(float(all_p), 1) if all_p is not None else None,
                gpu_pct,
                round(float(cpu_p), 1) if cpu_p is not None else None,
                round(float(gpu_p), 1) if gpu_p is not None else None,
                round(float(ane_p), 1) if ane_p is not None else None,
            )
        except Exception:
            pass

    gpu_pct = get_gpu_percent_ioreg()
    return None, None, gpu_pct, None, None, None


def check_single_endpoint(ep: dict) -> dict:
    name = ep.get("name", "AI Service")
    url = ep.get("url", "")
    t0 = time.monotonic()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "SSP-AI-Monitor/1.0"})
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            ms = int(round((time.monotonic() - t0) * 1000))
            body = resp.read(4096).decode("utf-8", errors="ignore")
            detail = f"{ms}ms"
            if "/api/tags" in url:
                try:
                    j = json.loads(body)
                    models = j.get("models", [])
                    if models:
                        m_name = str(models[0].get("name", "")).split(":")[0]
                        detail = f"{len(models)}模型 · {m_name}"
                    else:
                        detail = f"就緒 · {ms}ms"
                except Exception:
                    pass
            return {"name": name, "online": True, "latency_ms": ms, "detail": detail}
    except Exception:
        return {"name": name, "online": False, "latency_ms": -1, "detail": "離線"}


def ai_health_loop():
    while True:
        endpoints = load_ai_endpoints()
        results = [check_single_endpoint(ep) for ep in endpoints[:6]]
        with LOCK:
            CACHE["ai_services"] = results
        time.sleep(4.0)


WMO_MAP = {
    0: ("晴朗", "☀️"),
    1: ("大致晴朗", "🌤️"),
    2: ("多雲", "⛅"),
    3: ("陰天", "☁️"),
    45: ("有霧", "🌫️"),
    48: ("濃霧", "🌫️"),
    51: ("毛毛雨", "🌦️"),
    53: ("小雨", "🌦️"),
    55: ("綿密小雨", "🌧️"),
    61: ("小雨", "🌧️"),
    63: ("中雨", "🌧️"),
    65: ("大雨", "🌧️"),
    80: ("陣雨", "🌦️"),
    81: ("強陣雨", "🌧️"),
    82: ("暴雨", "⛈️"),
    95: ("雷陣雨", "⛈️"),
    96: ("雷雨", "⛈️"),
    99: ("強雷雨", "⛈️"),
}


def weather_loop():
    url = (
        f"https://api.open-meteo.com/v1/forecast?latitude={DEFAULT_LAT}&longitude={DEFAULT_LON}"
        "&current=temperature_2m,relative_humidity_2m,apparent_temperature,weather_code&timezone=auto"
    )
    while True:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "SSP-Monitor/1.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                cur = data.get("current", {})
                code = int(cur.get("weather_code", -1))
                desc, icon = WMO_MAP.get(code, ("多雲", "⛅"))
                with LOCK:
                    CACHE["weather"] = {
                        "city": DEFAULT_CITY,
                        "temp_c": round(float(cur.get("temperature_2m", 0)), 1),
                        "apparent_c": round(float(cur.get("apparent_temperature", 0)), 1),
                        "humidity": int(cur.get("relative_humidity_2m", 0)),
                        "code": code,
                        "desc": desc,
                        "icon": icon,
                    }
        except Exception:
            pass
        time.sleep(900)


TOTAL_MEM_BYTES = get_total_mem_bytes()
TOTAL_MEM_GB = round(TOTAL_MEM_BYTES / (1024**3), 1)


def sample_metrics():
    prev_in, prev_out = get_net_bytes()
    prev_dr, prev_dw = get_disk_rw_bytes()
    prev_time = time.monotonic()

    while True:
        try:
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
            load_1m = round(os.getloadavg()[0], 2)

            curr_in, curr_out = get_net_bytes()
            curr_dr, curr_dw = get_disk_rw_bytes()
            curr_time = time.monotonic()
            dt = max(0.1, curr_time - prev_time)

            down_bps = max(0.0, (curr_in - prev_in) / dt) if prev_in > 0 else 0.0
            up_bps = max(0.0, (curr_out - prev_out) / dt) if prev_out > 0 else 0.0
            dr_mbps = max(0.0, ((curr_dr - prev_dr) / dt) / (1024 * 1024)) if prev_dr > 0 else 0.0
            dw_mbps = max(0.0, ((curr_dw - prev_dw) / dt) / (1024 * 1024)) if prev_dw > 0 else 0.0

            prev_in, prev_out = curr_in, curr_out
            prev_dr, prev_dw = curr_dr, curr_dw
            prev_time = curr_time

            soc_temp, soc_power, gpu_pct, cpu_p, gpu_p, ane_p = get_apple_silicon_metrics()

            with LOCK:
                CACHE.update(
                    {
                        "cpu_percent": cpu_total,
                        "cpu_user": round(u, 1),
                        "cpu_sys": round(s, 1),
                        "gpu_percent": gpu_pct,
                        "mem_used_gb": used_gb,
                        "mem_total_gb": TOTAL_MEM_GB,
                        "mem_percent": mem_pct,
                        "load_1m": load_1m,
                        "net_down_bps": round(down_bps, 1),
                        "net_up_bps": round(up_bps, 1),
                        "disk_read_mbps": round(dr_mbps, 1),
                        "disk_write_mbps": round(dw_mbps, 1),
                        "soc_temp_c": soc_temp,
                        "soc_power_w": soc_power,
                        "cpu_power_w": cpu_p,
                        "gpu_power_w": gpu_p,
                        "ane_power_w": ane_p,
                    }
                )
        except Exception:
            pass
        time.sleep(1.2)


class StatsHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/stats"):
            with LOCK:
                payload = json.dumps(CACHE, ensure_ascii=False).encode("utf-8")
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
    threading.Thread(target=sample_metrics, daemon=True).start()
    threading.Thread(target=weather_loop, daemon=True).start()
    threading.Thread(target=ai_health_loop, daemon=True).start()
    server = ThreadingHTTPServer(("127.0.0.1", PORT), StatsHandler)
    server.serve_forever()
