#!/usr/bin/env python3
from __future__ import annotations
import json
import os
import re
import shutil
import subprocess
import threading
import urllib.parse
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser

EXTRA_PATHS = [
    os.path.expanduser("~/.local/bin"),
    "/opt/homebrew/bin",
    "/opt/homebrew/sbin",
    "/usr/local/bin",
]
ENV = os.environ.copy()
ENV["PATH"] = ":".join(EXTRA_PATHS) + ":" + ENV.get("PATH", "")

CONFIG_DIR = Path.home() / "Library/Application Support/sub-screen-player"
CONFIG_PATH = CONFIG_DIR / "config.toml"
BACKUP_PATH = CONFIG_PATH.with_suffix(".toml.bak")
CUSTOM_PRESETS_PATH = CONFIG_DIR / "custom_presets.json"
SCENE_PROFILES_PATH = CONFIG_DIR / "scene_profiles.json"
AI_ENDPOINTS_PATH = CONFIG_DIR / "ai_endpoints.json"
MENUBAR_PLIST_PATH = Path.home() / "Library/LaunchAgents/com.user.ssp-menubar.plist"

CLOCK_HTML_PATH = Path.home() / "Pictures/clock_bg.html"
MENUBAR_SCRIPT_PATH = Path.home() / "ssp_menubar.py"
CROP_PREVIEW_PNG = Path("/tmp/ssp_crop_preview.png")
SLEEP_SCRIPT = Path.home() / ".sleep"
WAKEUP_SCRIPT = Path.home() / ".wakeup"
SLEEP_LOG = Path("/tmp/ssp_sleep.log")

CLOCK_FONT_OPTIONS = {
    "現代無襯線 (SF Pro)": "sf",
    "圓潤現代 (SF Rounded)": "rounded",
    "科技等寬 (SF Mono)": "mono",
    "經典襯線 (New York / Serif)": "serif",
    "運動緊湊 (DIN Condensed)": "condensed",
    "幾何未來 (Futura)": "futura",
}
CLOCK_FONT_REV = {v: k for k, v in CLOCK_FONT_OPTIONS.items()}

DEFAULT_PEAK_STAGES = [
    {"threshold": 65, "color": "#F59E0B"},
    {"threshold": 85, "color": "#EF4444"},
]

DEFAULT_AI_ENDPOINTS = [
    {"name": "Ollama LLM", "url": "http://127.0.0.1:11434/api/tags"},
    {"name": "Local WebUI / API", "url": "http://127.0.0.1:8080/health"},
    {"name": "Agent Service", "url": "http://127.0.0.1:8000/docs"},
]

DEFAULT_SCENE_PROFILES = {
    "日間高效工作模式 (標準監控)": {
        "brightness": 85,
        "web_params": {
            "mode": "standard",
            "align": "right",
            "font": "sf",
            "clock_color": "#FFFFFF",
            "sec_color": "#38BDF8",
            "accent": "#38BDF8",
            "cpu_color": "#38BDF8",
            "gpu_color": "#E879F9",
            "mem_color": "#34D399",
            "card_bg": "#0A0E16",
            "card_trans": "48",
            "dim": "0.3",
            "temp": "10",
            "tint": "0",
            "sat": "100",
            "con": "102",
        },
    },
    "AI 算力與服務監控模式 (居中雙翼)": {
        "brightness": 85,
        "web_params": {
            "mode": "ai",
            "align": "center",
            "font": "mono",
            "clock_color": "#00F5D4",
            "sec_color": "#E879F9",
            "accent": "#38BDF8",
            "cpu_color": "#38BDF8",
            "gpu_color": "#E879F9",
            "mem_color": "#34D399",
            "card_bg": "#090D16",
            "card_trans": "42",
            "dim": "0.45",
            "temp": "8",
            "tint": "0",
            "sat": "100",
            "con": "104",
        },
    },
    "深夜護眼低藍光模式 (4200K)": {
        "brightness": 35,
        "web_params": {
            "mode": "standard",
            "align": "right",
            "font": "rounded",
            "clock_color": "#FFF6E9",
            "sec_color": "#FFCC80",
            "accent": "#FFB74D",
            "cpu_color": "#FFB74D",
            "gpu_color": "#FF8A65",
            "mem_color": "#A5D6A7",
            "card_bg": "#1A130D",
            "card_trans": "45",
            "dim": "0.55",
            "temp": "36",
            "tint": "3",
            "sat": "92",
            "con": "98",
        },
    },
}

BUILTIN_HUD_PRESETS = {
    "深海極光 (預設冰藍)": {
        "font": "sf",
        "clock_color": "#FFFFFF",
        "sec_color": "#38BDF8",
        "accent": "#38BDF8",
        "cpu_color": "#38BDF8",
        "gpu_color": "#E879F9",
        "mem_color": "#34D399",
        "card_bg": "#0A0E16",
        "card_trans": 54,
        "peak_enabled": True,
        "peaks": [{"threshold": 65, "color": "#F59E0B"}, {"threshold": 85, "color": "#EF4444"}],
    },
    "暖象牙白抗藍光 (護眼暖調)": {
        "font": "rounded",
        "clock_color": "#FFF6E9",
        "sec_color": "#FFCC80",
        "accent": "#FFB74D",
        "cpu_color": "#FFB74D",
        "gpu_color": "#FF8A65",
        "mem_color": "#A5D6A7",
        "card_bg": "#1A130D",
        "card_trans": 48,
        "peak_enabled": True,
        "peaks": [{"threshold": 70, "color": "#FF9800"}, {"threshold": 88, "color": "#FF5252"}],
    },
    "賽博龐克霓虹 (Cyberpunk)": {
        "font": "mono",
        "clock_color": "#00F5D4",
        "sec_color": "#FF2A85",
        "accent": "#00F5D4",
        "cpu_color": "#00F5D4",
        "gpu_color": "#FF2A85",
        "mem_color": "#FEE440",
        "card_bg": "#120624",
        "card_trans": 45,
        "peak_enabled": True,
        "peaks": [{"threshold": 75, "color": "#FF9E00"}, {"threshold": 90, "color": "#FF0055"}],
    },
    "極簡全透明懸浮 (Transparent HUD)": {
        "font": "futura",
        "clock_color": "#FFFFFF",
        "sec_color": "#38BDF8",
        "accent": "#38BDF8",
        "cpu_color": "#38BDF8",
        "gpu_color": "#E879F9",
        "mem_color": "#34D399",
        "card_bg": "#000000",
        "card_trans": 100,
        "peak_enabled": True,
        "peaks": [{"threshold": 65, "color": "#F59E0B"}, {"threshold": 85, "color": "#EF4444"}],
    },
    "森林翡翠金 (Emerald Gold)": {
        "font": "serif",
        "clock_color": "#FEF3C7",
        "sec_color": "#34D399",
        "accent": "#10B981",
        "cpu_color": "#34D399",
        "gpu_color": "#FBBF24",
        "mem_color": "#6EE7B7",
        "card_bg": "#061A14",
        "card_trans": 50,
        "peak_enabled": True,
        "peaks": [{"threshold": 70, "color": "#F59E0B"}, {"threshold": 88, "color": "#EF4444"}],
    },
}

BUILTIN_THEME_PRESETS = {
    "經典純黑 (Classic Black)": {"bg": "#000000", "accent": "#00D4FF"},
    "暖象牙白抗藍光 (Warm Ivory)": {"bg": "#14100C", "accent": "#FFEBD2"},
    "賽博龐克 (Cyberpunk)": {"bg": "#14052B", "accent": "#FF2A85"},
    "深海極光 (Oceanic Blue)": {"bg": "#061826", "accent": "#38BDF8"},
    "駭客矩陣 (Matrix Green)": {"bg": "#03140A", "accent": "#00FF66"},
    "暖陽琥珀 (Warm Amber)": {"bg": "#1C1105", "accent": "#FFB020"},
}

BUILTIN_WB_PRESETS = {
    "標準白平衡 (6500K 預設)": {"temp": 0, "tint": 0, "sat": 100, "con": 100},
    "修正螢幕偏藍 → 暖白 (5500K)": {"temp": 18, "tint": 2, "sat": 102, "con": 102},
    "修正螢幕嚴重偏藍 → 柔和暖調 (4800K)": {"temp": 30, "tint": 4, "sat": 105, "con": 102},
    "修正螢幕偏黃 → 清爽冷白 (7500K)": {"temp": -18, "tint": 0, "sat": 100, "con": 103},
    "修正螢幕偏綠 → 增補洋紅": {"temp": 4, "tint": 18, "sat": 102, "con": 100},
    "深夜護眼低藍光模式 (4200K)": {"temp": 38, "tint": 3, "sat": 92, "con": 98},
}

SLEEP_SCRIPT_CONTENT = """#!/bin/bash
for pid in $(pgrep -f "$HOME/.wakeup"); do
  kill "$pid" 2>/dev/null || true
done

echo "$(date '+%Y-%m-%d %H:%M:%S') [SLEEP] 系統進入睡眠，關閉副螢幕" >> /tmp/ssp_sleep.log
"$HOME/.local/bin/ssp" off 2>/dev/null || true
"""

WAKEUP_SCRIPT_CONTENT = """#!/bin/bash
for pid in $(pgrep -f "$HOME/.wakeup"); do
  if [ "$pid" != "$$" ]; then
    kill "$pid" 2>/dev/null || true
  fi
done

"$HOME/.local/bin/ssp" off 2>/dev/null || true
CURRENT_STATE="off"
echo "$(date '+%Y-%m-%d %H:%M:%S') [WAKE_TRIGGER] 系統喚醒，已先關閉副螢幕並監控解鎖狀態" >> /tmp/ssp_sleep.log

is_desktop_active() {
  /usr/bin/python3 -c '
import ctypes, plistlib, subprocess, sys
cg = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
cg.CGMainDisplayID.restype = ctypes.c_uint32
cg.CGDisplayIsAsleep.argtypes = [ctypes.c_uint32]
cg.CGDisplayIsAsleep.restype = ctypes.c_bool
if cg.CGDisplayIsAsleep(cg.CGMainDisplayID()):
    sys.exit(1)
raw = subprocess.check_output(["ioreg", "-n", "Root", "-d", "1", "-a"])
users = plistlib.loads(raw).get("IOConsoleUsers", [])
if any(u.get("CGSSessionScreenIsLocked", False) for u in users):
    sys.exit(1)
sys.exit(0)
' 2>/dev/null
}

while true; do
  if is_desktop_active; then
    if [ "$CURRENT_STATE" != "on" ]; then
      echo "$(date '+%Y-%m-%d %H:%M:%S') [ON] 偵測到桌面已解鎖且主螢幕亮起，開啟副螢幕" >> /tmp/ssp_sleep.log
      "$HOME/.local/bin/ssp" service start 2>/dev/null || true
      sleep 1
      "$HOME/.local/bin/ssp" on 2>/dev/null || true
      CURRENT_STATE="on"
    fi
  else
    if [ "$CURRENT_STATE" != "off" ]; then
      echo "$(date '+%Y-%m-%d %H:%M:%S') [OFF] 主螢幕已關閉或處於鎖定畫面，關閉副螢幕" >> /tmp/ssp_sleep.log
      "$HOME/.local/bin/ssp" off 2>/dev/null || true
      CURRENT_STATE="off"
    fi
  fi
  sleep 2
done
"""


def ask_custom_name(title: str, prompt: str, parent: tk.Misc | None = None) -> str | None:
    dlg = tk.Toplevel(parent)
    dlg.title(title)
    dlg.resizable(False, False)
    result: list[str | None] = [None]
    wrap = ttk.Frame(dlg, padding=14)
    wrap.pack(fill=tk.BOTH, expand=True)
    ttk.Label(wrap, text=prompt).pack(anchor=tk.W, pady=(0, 8))
    var = tk.StringVar()
    entry = ttk.Entry(wrap, textvariable=var, width=34)
    entry.pack(fill=tk.X, pady=(0, 10))

    def on_ok(_event=None):
        result[0] = var.get()
        dlg.destroy()

    def on_cancel(_event=None):
        dlg.destroy()

    btns = ttk.Frame(wrap)
    btns.pack(fill=tk.X)
    ttk.Button(btns, text="取消", command=on_cancel).pack(side=tk.RIGHT, padx=(6, 0))
    ttk.Button(btns, text="確定儲存", command=on_ok).pack(side=tk.RIGHT)
    dlg.bind("<Return>", on_ok)
    dlg.bind("<Escape>", on_cancel)
    if parent is not None:
        dlg.transient(parent)
    dlg.update_idletasks()
    if parent is not None:
        x = parent.winfo_rootx() + (parent.winfo_width() - dlg.winfo_width()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - dlg.winfo_height()) // 2
        dlg.geometry(f"+{max(0, x)}+{max(0, y)}")
    dlg.grab_set()
    entry.focus_set()
    dlg.wait_window()
    return result[0]


def serialize_peaks(stages: list[dict]) -> str:
    cleaned = []
    for st in stages:
        try:
            th = max(1, min(100, int(st["threshold"])))
            col = str(st["color"]).strip().upper()
            if re.match(r"^#[0-9A-F]{6}$", col):
                cleaned.append((th, col))
        except Exception:
            continue
    cleaned.sort(key=lambda x: x[0])
    return ",".join(f"{th}:{col}" for th, col in cleaned)


def parse_peaks_string(raw: str) -> list[dict]:
    stages = []
    for part in raw.split(","):
        if ":" not in part:
            continue
        th_s, col_s = part.split(":", 1)
        try:
            th = max(1, min(100, int(float(th_s.strip()))))
            col = col_s.strip().upper()
            if re.match(r"^#[0-9A-F]{6}$", col):
                stages.append({"threshold": th, "color": col})
        except ValueError:
            continue
    stages.sort(key=lambda x: x["threshold"])
    return stages


def run_cmd(cmd: list[str], timeout: int = 12) -> tuple[bool, str]:
    try:
        proc = subprocess.run(cmd, env=ENV, capture_output=True, text=True, timeout=timeout)
        output = (proc.stdout or proc.stderr or "").strip()
        return proc.returncode == 0, output
    except FileNotFoundError:
        return False, f"找不到指令：{cmd[0]}"
    except subprocess.TimeoutExpired:
        return False, "指令執行逾時"
    except Exception as e:
        return False, str(e)


def run_ssp_cmd(args: list[str], timeout: int = 10) -> tuple[bool, str]:
    return run_cmd(["ssp"] + args, timeout=timeout)


def remove_toml_sections(text: str, sections_to_remove: set[str]) -> str:
    lines = text.splitlines()
    result = []
    skipping = False
    header_pattern = re.compile(r"^\s*\[+([^\]]+)\]+\s*(?:#.*)?$")
    for line in lines:
        m = header_pattern.match(line)
        if m:
            sec_name = m.group(1).strip()
            if sec_name in sections_to_remove:
                skipping = True
                continue
            else:
                skipping = False
        if not skipping:
            result.append(line)
    return "\n".join(result).strip() + "\n"


def update_display_section(text: str, brightness: int, rotate: int) -> str:
    lines = text.splitlines()
    result = []
    in_display = False
    has_display = False
    b_done = False
    r_done = False
    header_pattern = re.compile(r"^\s*\[+([^\]]+)\]+\s*(?:#.*)?$")

    for line in lines:
        m = header_pattern.match(line)
        if m:
            if in_display:
                if not b_done:
                    result.append(f"brightness = {brightness}")
                    b_done = True
                if not r_done:
                    result.append(f"rotate = {rotate}")
                    r_done = True
            sec_name = m.group(1).strip()
            in_display = sec_name == "display"
            if in_display:
                has_display = True
            result.append(line)
            continue

        if in_display:
            if re.match(r"^\s*#?\s*brightness\s*=", line):
                if not b_done:
                    result.append(f"brightness = {brightness}")
                    b_done = True
                continue
            if re.match(r"^\s*#?\s*rotate\s*=", line):
                if not r_done:
                    result.append(f"rotate = {rotate}")
                    r_done = True
                continue

        result.append(line)

    if in_display:
        if not b_done:
            result.append(f"brightness = {brightness}")
        if not r_done:
            result.append(f"rotate = {rotate}")

    output = "\n".join(result)
    if not has_display:
        output += f"\n\n[display]\nbrightness = {brightness}\nrotate = {rotate}\n"
    return output


class ScrollableTab(ttk.Frame):
    def __init__(self, parent: tk.Misc):
        super().__init__(parent)
        self.canvas = tk.Canvas(self, highlightthickness=0, borderwidth=0)
        self.vbar = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.vbar.set)

        self.vbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.inner = ttk.Frame(self.canvas, padding=(12, 10))
        self.win_id = self.canvas.create_window((0, 0), window=self.inner, anchor=tk.NW)

        self.inner.bind("<Configure>", self._on_inner_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind("<Enter>", self._bind_mousewheel)
        self.canvas.bind("<Leave>", self._unbind_mousewheel)

    def _on_inner_configure(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.canvas.itemconfigure(self.win_id, width=event.width)

    def _on_mousewheel(self, event):
        if self.inner.winfo_reqheight() <= self.canvas.winfo_height():
            return
        delta = -1 if event.delta > 0 else 1
        self.canvas.yview_scroll(delta, "units")

    def _bind_mousewheel(self, _event=None):
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _unbind_mousewheel(self, _event=None):
        self.canvas.unbind_all("<MouseWheel>")


class VisualCropDialog(tk.Toplevel):
    def __init__(self, parent_app: "SSPControllerApp", media_path: str):
        super().__init__(parent_app.root)
        self.app = parent_app
        self.media_path = media_path
        self.title("視覺化背景裁切預覽 (1920×462 比例)")
        self.resizable(False, False)

        self.posx_var = tk.DoubleVar(value=float(self.app.web_posx_var.get()))
        self.posy_var = tk.DoubleVar(value=float(self.app.web_posy_var.get()))
        self.zoom_var = tk.DoubleVar(value=float(self.app.web_zoom_var.get()))

        self.drag_start_x = 0
        self.drag_start_y = 0
        self.drag_orig_px = 50.0
        self.drag_orig_py = 50.0

        if not self._prepare_preview_image():
            messagebox.showerror("錯誤", "無法產生預覽縮圖，請確認檔案格式正確。")
            self.destroy()
            return

        self.photo = tk.PhotoImage(file=str(CROP_PREVIEW_PNG))
        self.img_w = self.photo.width()
        self.img_h = self.photo.height()

        self._build_dialog()
        self._redraw_crop_box()
        self.transient(parent_app.root)
        self.grab_set()

    def _prepare_preview_image(self) -> bool:
        if CROP_PREVIEW_PNG.exists():
            CROP_PREVIEW_PNG.unlink()
        is_video = bool(re.search(r"\.(mp4|mov|mkv|webm|m4v)$", self.media_path, re.I))
        if is_video:
            ok, _ = run_cmd(
                [
                    "ffmpeg",
                    "-y",
                    "-i",
                    self.media_path,
                    "-vframes",
                    "1",
                    "-vf",
                    "scale='min(740,iw)':-1",
                    str(CROP_PREVIEW_PNG),
                ],
                timeout=15,
            )
            return ok and CROP_PREVIEW_PNG.exists()
        ok, _ = run_cmd(
            ["/usr/bin/sips", "-s", "format", "png", "-Z", "740", self.media_path, "--out", str(CROP_PREVIEW_PNG)],
            timeout=10,
        )
        return ok and CROP_PREVIEW_PNG.exists()

    def _build_dialog(self):
        wrap = ttk.Frame(self, padding=12)
        wrap.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            wrap,
            text="提示：直接在圖片上拖曳紅色取景框（1920×462 比例），或調整下方縮放滑桿：",
            font=("Helvetica", 12, "bold"),
        ).pack(anchor=tk.W, pady=(0, 8))

        self.canvas = tk.Canvas(wrap, width=self.img_w, height=self.img_h, highlightthickness=1, highlightbackground="#666666", cursor="fleur")
        self.canvas.pack()
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self.photo)

        self.canvas.bind("<ButtonPress-1>", self._on_mouse_down)
        self.canvas.bind("<B1-Motion>", self._on_mouse_drag)

        ctrl = ttk.Frame(wrap)
        ctrl.pack(fill=tk.X, pady=(10, 6))

        ttk.Label(ctrl, text="縮放倍率：").pack(side=tk.LEFT)
        self.zoom_lbl = ttk.Label(ctrl, text=f"{int(self.zoom_var.get())}%", width=5)
        z_scale = ttk.Scale(
            ctrl,
            from_=100,
            to=250,
            orient=tk.HORIZONTAL,
            variable=self.zoom_var,
            length=200,
            command=self._on_slider_change,
        )
        z_scale.pack(side=tk.LEFT, padx=4)
        self.zoom_lbl.pack(side=tk.LEFT, padx=(0, 15))

        self.coord_lbl = ttk.Label(ctrl, text="X: 50%  Y: 50%")
        self.coord_lbl.pack(side=tk.LEFT)

        btns = ttk.Frame(wrap)
        btns.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(btns, text="重設置中 (50% / 50%)", command=self._reset_center).pack(side=tk.LEFT)
        ttk.Button(btns, text="取消", command=self.destroy).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(btns, text="✅ 確認並套用裁切參數", command=self._confirm_and_apply).pack(side=tk.RIGHT)

    def _calc_box_size(self) -> tuple[float, float]:
        z = max(1.0, self.zoom_var.get() / 100.0)
        s0 = max(1920.0 / self.img_w, 462.0 / self.img_h)
        s = s0 * z
        box_w = min(float(self.img_w), 1920.0 / s)
        box_h = min(float(self.img_h), 462.0 / s)
        return box_w, box_h

    def _redraw_crop_box(self):
        self.canvas.delete("crop_overlay")
        box_w, box_h = self._calc_box_size()
        px = self.posx_var.get() / 100.0
        py = self.posy_var.get() / 100.0

        x0 = (self.img_w - box_w) * px
        y0 = (self.img_h - box_h) * py
        x1 = x0 + box_w
        y1 = y0 + box_h

        stipple = "gray50"
        self.canvas.create_rectangle(0, 0, self.img_w, y0, fill="#000000", stipple=stipple, width=0, tags="crop_overlay")
        self.canvas.create_rectangle(0, y1, self.img_w, self.img_h, fill="#000000", stipple=stipple, width=0, tags="crop_overlay")
        self.canvas.create_rectangle(0, y0, x0, y1, fill="#000000", stipple=stipple, width=0, tags="crop_overlay")
        self.canvas.create_rectangle(x1, y0, self.img_w, y1, fill="#000000", stipple=stipple, width=0, tags="crop_overlay")

        self.canvas.create_rectangle(x0, y0, x1, y1, outline="#FF3B30", width=2, tags="crop_overlay")
        third_x1 = x0 + box_w / 3.0
        third_x2 = x0 + 2.0 * box_w / 3.0
        self.canvas.create_line(third_x1, y0, third_x1, y1, fill="#FF3B30", dash=(4, 4), tags="crop_overlay")
        self.canvas.create_line(third_x2, y0, third_x2, y1, fill="#FF3B30", dash=(4, 4), tags="crop_overlay")

        self.zoom_lbl.config(text=f"{int(self.zoom_var.get())}%")
        self.coord_lbl.config(text=f"X: {int(self.posx_var.get())}%  Y: {int(self.posy_var.get())}%")

    def _on_slider_change(self, _val=None):
        self._redraw_crop_box()

    def _on_mouse_down(self, event):
        self.drag_start_x = event.x
        self.drag_start_y = event.y
        self.drag_orig_px = self.posx_var.get()
        self.drag_orig_py = self.posy_var.get()

    def _on_mouse_drag(self, event):
        box_w, box_h = self._calc_box_size()
        avail_x = self.img_w - box_w
        avail_y = self.img_h - box_h

        if avail_x > 1.0:
            dx = event.x - self.drag_start_x
            new_px = self.drag_orig_px + (dx / avail_x) * 100.0
            self.posx_var.set(min(100.0, max(0.0, new_px)))

        if avail_y > 1.0:
            dy = event.y - self.drag_start_y
            new_py = self.drag_orig_py + (dy / avail_y) * 100.0
            self.posy_var.set(min(100.0, max(0.0, new_py)))

        self._redraw_crop_box()

    def _reset_center(self):
        self.posx_var.set(50.0)
        self.posy_var.set(50.0)
        self.zoom_var.set(100.0)
        self._redraw_crop_box()

    def _confirm_and_apply(self):
        px = int(round(self.posx_var.get()))
        py = int(round(self.posy_var.get()))
        zm = int(round(self.zoom_var.get()))
        self.app.web_posx_var.set(px)
        self.app.web_posy_var.set(py)
        self.app.web_zoom_var.set(zm)
        self.app._update_crop_labels()
        self.app._sync_crop_to_selected_bg_carousel()
        self.destroy()
        self.app.launch_bg_clock_web()


class SSPControllerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("9.2 吋副螢幕控制中心 (sub-screen-player)")
        self.root.geometry("900x650")
        self.root.minsize(820, 550)

        self.playlist: list[dict] = []
        self.bg_carousel: list[dict] = []
        self.peak_stages: list[dict] = [dict(x) for x in DEFAULT_PEAK_STAGES]
        self.custom_hud_presets: dict[str, dict] = {}
        self.custom_theme_presets: dict[str, dict] = {}
        self.custom_wb_presets: dict[str, dict] = {}
        self.scene_profiles: dict[str, dict] = {}
        self.ai_endpoints: list[dict] = []
        self.swatch_widgets: list[tuple[tk.StringVar, tk.Label]] = []
        self.last_theme_preview = "clock"

        self._load_custom_presets()
        self._load_scene_profiles()
        self._load_ai_endpoints()

        self._build_ui()
        self._load_initial_config()
        self._sync_all_swatches()
        self.refresh_status()

    def _load_scene_profiles(self):
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        if not SCENE_PROFILES_PATH.exists():
            self.scene_profiles = dict(DEFAULT_SCENE_PROFILES)
            SCENE_PROFILES_PATH.write_text(json.dumps(self.scene_profiles, ensure_ascii=False, indent=2), encoding="utf-8")
            return
        try:
            data = json.loads(SCENE_PROFILES_PATH.read_text(encoding="utf-8"))
            self.scene_profiles = data if isinstance(data, dict) else dict(DEFAULT_SCENE_PROFILES)
        except Exception:
            self.scene_profiles = dict(DEFAULT_SCENE_PROFILES)

    def _save_scene_profiles_to_disk(self):
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        SCENE_PROFILES_PATH.write_text(json.dumps(self.scene_profiles, ensure_ascii=False, indent=2), encoding="utf-8")

    def _load_ai_endpoints(self):
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        if not AI_ENDPOINTS_PATH.exists():
            self.ai_endpoints = [dict(x) for x in DEFAULT_AI_ENDPOINTS]
            AI_ENDPOINTS_PATH.write_text(json.dumps(self.ai_endpoints, ensure_ascii=False, indent=2), encoding="utf-8")
            return
        try:
            data = json.loads(AI_ENDPOINTS_PATH.read_text(encoding="utf-8"))
            self.ai_endpoints = data if isinstance(data, list) else [dict(x) for x in DEFAULT_AI_ENDPOINTS]
        except Exception:
            self.ai_endpoints = [dict(x) for x in DEFAULT_AI_ENDPOINTS]

    def _save_ai_endpoints_to_disk(self):
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        AI_ENDPOINTS_PATH.write_text(json.dumps(self.ai_endpoints, ensure_ascii=False, indent=2), encoding="utf-8")

    def _load_custom_presets(self):
        if not CUSTOM_PRESETS_PATH.exists():
            return
        try:
            data = json.loads(CUSTOM_PRESETS_PATH.read_text(encoding="utf-8"))
            self.custom_hud_presets = data.get("hud", {})
            self.custom_theme_presets = data.get("theme", {})
            self.custom_wb_presets = data.get("wb", {})
        except Exception:
            self.custom_hud_presets = {}
            self.custom_theme_presets = {}
            self.custom_wb_presets = {}

    def _save_custom_presets_to_disk(self):
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        payload = {
            "hud": self.custom_hud_presets,
            "theme": self.custom_theme_presets,
            "wb": self.custom_wb_presets,
        }
        CUSTOM_PRESETS_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _get_all_hud_presets(self) -> dict[str, dict]:
        merged = dict(BUILTIN_HUD_PRESETS)
        for name, vals in self.custom_hud_presets.items():
            merged[f"[自訂] {name}"] = vals
        return merged

    def _get_all_theme_presets(self) -> dict[str, dict]:
        merged = dict(BUILTIN_THEME_PRESETS)
        for name, vals in self.custom_theme_presets.items():
            merged[f"[自訂] {name}"] = vals
        return merged

    def _get_all_wb_presets(self) -> dict[str, dict]:
        merged = dict(BUILTIN_WB_PRESETS)
        for name, vals in self.custom_wb_presets.items():
            merged[f"[自訂] {name}"] = vals
        return merged

    def _create_color_picker_widget(self, parent: tk.Misc, var: tk.StringVar) -> ttk.Frame:
        box = ttk.Frame(parent)
        swatch = tk.Label(
            box,
            width=3,
            height=1,
            bg=var.get() or "#000000",
            relief=tk.SOLID,
            borderwidth=1,
            cursor="hand2",
        )
        swatch.pack(side=tk.LEFT, padx=(0, 4))
        swatch.bind("<Button-1>", lambda _e: self._pick_color(var))

        entry = ttk.Entry(box, textvariable=var, width=9, font=("Menlo", 11))
        entry.pack(side=tk.LEFT, padx=(0, 4))

        ttk.Button(box, text="選色", width=5, command=lambda: self._pick_color(var)).pack(side=tk.LEFT)

        def update_swatch(*_args):
            val = var.get().strip()
            if re.match(r"^#[0-9a-fA-F]{6}$", val):
                try:
                    swatch.configure(bg=val)
                except Exception:
                    pass

        var.trace_add("write", update_swatch)
        self.swatch_widgets.append((var, swatch))
        return box

    def _sync_all_swatches(self):
        for var, swatch in self.swatch_widgets:
            val = var.get().strip()
            if re.match(r"^#[0-9a-fA-F]{6}$", val):
                try:
                    swatch.configure(bg=val)
                except Exception:
                    pass

    def _build_ui(self):
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        status_frame = ttk.LabelFrame(main_frame, text=" 裝置與背景服務狀態 ", padding=(10, 6))
        status_frame.pack(fill=tk.X, pady=(0, 8))

        self.device_var = tk.StringVar(value="偵測中...")
        self.service_var = tk.StringVar(value="檢查中...")

        info_grid = ttk.Frame(status_frame)
        info_grid.pack(side=tk.LEFT, fill=tk.X, expand=True)

        ttk.Label(info_grid, text="連接螢幕：", font=("Helvetica", 12, "bold")).grid(row=0, column=0, sticky=tk.W)
        ttk.Label(info_grid, textvariable=self.device_var, foreground="#0066CC").grid(row=0, column=1, sticky=tk.W, padx=(4, 16))

        ttk.Label(info_grid, text="SSP 服務：", font=("Helvetica", 12, "bold")).grid(row=1, column=0, sticky=tk.W, pady=(2, 0))
        ttk.Label(info_grid, textvariable=self.service_var, foreground="#2E7D32").grid(row=1, column=1, sticky=tk.W, padx=(4, 16), pady=(2, 0))

        btn_box = ttk.Frame(status_frame)
        btn_box.pack(side=tk.RIGHT)
        ttk.Button(btn_box, text="重新整理", command=self.refresh_status).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_box, text="啟動服務", command=lambda: self._exec_async(["service", "start"], "啟動背景服務")).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_box, text="停止服務", command=lambda: self._exec_async(["service", "stop"], "停止背景服務")).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_box, text="重載設定", command=lambda: self._exec_async(["config", "reload"], "重新載入設定檔")).pack(side=tk.LEFT, padx=2)

        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        tab_scene = ScrollableTab(notebook)
        tab_live = ScrollableTab(notebook)
        tab_bg = ScrollableTab(notebook)
        tab_hud = ScrollableTab(notebook)
        tab_solid = ScrollableTab(notebook)
        tab_rot = ScrollableTab(notebook)
        tab_power = ScrollableTab(notebook)
        tab_color = ScrollableTab(notebook)

        notebook.add(tab_scene, text=" 場景與 AI 監控 ")
        notebook.add(tab_live, text=" 即時控制 ")
        notebook.add(tab_bg, text=" 背景與裁切 ")
        notebook.add(tab_hud, text=" 看板配色與峰值 ")
        notebook.add(tab_solid, text=" 內建純色主題 ")
        notebook.add(tab_rot, text=" 自動輪播 ")
        notebook.add(tab_power, text=" 排程與睡眠 ")
        notebook.add(tab_color, text=" 色溫校準 ")

        self._build_scene_ai_tab(tab_scene.inner)
        self._build_live_tab(tab_live.inner)
        self._build_bg_crop_tab(tab_bg.inner)
        self._build_hud_colors_tab(tab_hud.inner)
        self._build_solid_theme_tab(tab_solid.inner)
        self._build_rotation_tab(tab_rot.inner)
        self._build_power_tab(tab_power.inner)
        self._build_color_tab(tab_color.inner)

        self.log_var = tk.StringVar(value="就緒。")
        ttk.Label(main_frame, textvariable=self.log_var, relief=tk.SUNKEN, anchor=tk.W, padding=(8, 4)).pack(fill=tk.X)

    def _build_scene_ai_tab(self, parent: ttk.Frame):
        # 1. 整機場景模式 (Scene Profile)
        scene_frame = ttk.LabelFrame(parent, text=" 1. 整機場景模式 (Scene Profile — 一鍵同步切換亮度、看板模式、字形、配色、色溫與輪播) ", padding=10)
        scene_frame.pack(fill=tk.X, pady=(0, 10))

        s_top = ttk.Frame(scene_frame)
        s_top.pack(fill=tk.X, pady=(0, 8))

        ttk.Button(s_top, text="🚀 立即套用選取場景", command=self.apply_selected_scene).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(s_top, text="➕ 將目前所有設定存為新場景", command=self.save_current_as_scene).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(s_top, text="🔄 覆蓋更新選取場景", command=self.overwrite_selected_scene).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(s_top, text="🗑️ 刪除場景", command=self.delete_selected_scene).pack(side=tk.RIGHT)

        self.scene_listbox = tk.Listbox(scene_frame, height=4, font=("Menlo", 11), exportselection=False)
        self.scene_listbox.bind("<Double-Button-1>", lambda _e: self.apply_selected_scene())
        self.scene_listbox.pack(fill=tk.X)
        self._refresh_scene_listbox()

        # 2. 看板監控模式與 AI 服務健康端點設定
        ai_frame = ttk.LabelFrame(parent, text=" 2. 看板監控模式與本機 / 區網 AI 服務健康探測 ", padding=10)
        ai_frame.pack(fill=tk.X, pady=(0, 10))

        mode_row = ttk.Frame(ai_frame)
        mode_row.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(mode_row, text="目前看板模式：", font=("Helvetica", 12, "bold")).pack(side=tk.LEFT)
        self.hud_mode_var = tk.StringVar(value="standard")
        ttk.Radiobutton(mode_row, text="📊 標準桌面監控 (溫度 / 整機功耗 / 網速)", variable=self.hud_mode_var, value="standard").pack(side=tk.LEFT, padx=(8, 16))
        ttk.Radiobutton(mode_row, text="🤖 AI 服務監控 (GPU/ANE 瓦數 / SSD 讀寫 / AI 端點燈號)", variable=self.hud_mode_var, value="ai").pack(side=tk.LEFT)
        ttk.Button(mode_row, text="套用模式", command=self.launch_bg_clock_web).pack(side=tk.RIGHT)

        ep_add_row = ttk.Frame(ai_frame)
        ep_add_row.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(ep_add_row, text="服務名稱：").pack(side=tk.LEFT)
        self.ai_ep_name_var = tk.StringVar(value="Mac Studio Ollama")
        ttk.Entry(ep_add_row, textvariable=self.ai_ep_name_var, width=18).pack(side=tk.LEFT, padx=(3, 10))

        ttk.Label(ep_add_row, text="探測 URL：").pack(side=tk.LEFT)
        self.ai_ep_url_var = tk.StringVar(value="http://127.0.0.1:11434/api/tags")
        ttk.Entry(ep_add_row, textvariable=self.ai_ep_url_var).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(3, 8))

        ttk.Button(ep_add_row, text="+ 新增/更新", command=self.add_or_update_ai_endpoint).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(ep_add_row, text="- 刪除", command=self.remove_selected_ai_endpoint).pack(side=tk.LEFT)

        self.ai_ep_listbox = tk.Listbox(ai_frame, height=4, font=("Menlo", 11))
        self.ai_ep_listbox.pack(fill=tk.X)
        self.ai_ep_listbox.bind("<<ListboxSelect>>", self._on_ai_ep_selected)
        self._refresh_ai_ep_listbox()

        # 3. macOS 頂部選單列 (Menu Bar) 快捷圖示控制
        mb_frame = ttk.LabelFrame(parent, text=" 3. macOS 頂部選單列 (Menu Bar) 常駐快捷圖示 ", padding=10)
        mb_frame.pack(fill=tk.X)

        mb_row = ttk.Frame(mb_frame)
        mb_row.pack(fill=tk.X)
        self.menubar_status_var = tk.StringVar(value="檢查中...")
        ttk.Label(mb_row, text="選單列圖示狀態：", font=("Helvetica", 12, "bold")).pack(side=tk.LEFT)
        ttk.Label(mb_row, textvariable=self.menubar_status_var, foreground="#0066CC").pack(side=tk.LEFT, padx=(4, 15))

        ttk.Button(mb_row, text="⏹ 關閉選單列圖示", command=self.stop_menubar_icon).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(mb_row, text="🖥️ 啟動並設為開機常駐選單列", command=self.start_and_enable_menubar).pack(side=tk.RIGHT)

    def _build_live_tab(self, parent: ttk.Frame):
        mode_frame = ttk.LabelFrame(parent, text=" 即時畫面模式與電源切換 ", padding=10)
        mode_frame.pack(fill=tk.X, pady=(0, 10))

        quick_btns = ttk.Frame(mode_frame)
        quick_btns.pack(fill=tk.X, pady=(0, 8))
        ttk.Button(quick_btns, text="🕒 內建時鐘", command=lambda: self._exec_async(["clock"], "切換至內建時鐘")).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(quick_btns, text="📊 系統監控儀表板", command=lambda: self._exec_async(["dashboard"], "切換至儀表板")).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(quick_btns, text="🖼️ 動態背景時鐘網頁", command=self.launch_bg_clock_web).pack(side=tk.LEFT, padx=(0, 14))
        ttk.Button(quick_btns, text="☀️ 開啟螢幕", command=lambda: self._exec_async(["on"], "開啟螢幕背光")).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(quick_btns, text="🌙 關閉螢幕", command=lambda: self._exec_async(["off"], "關閉螢幕背光")).pack(side=tk.LEFT)

        web_row = ttk.Frame(mode_frame)
        web_row.pack(fill=tk.X)
        ttk.Label(web_row, text="網頁 URL：").pack(side=tk.LEFT)
        self.url_var = tk.StringVar(value="https://www.google.com")
        ttk.Entry(web_row, textvariable=self.url_var).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
        ttk.Button(web_row, text="🌐 顯示網頁", command=self.show_web).pack(side=tk.LEFT)

        media_frame = ttk.LabelFrame(parent, text=" 單一圖片 / GIF / MP4 影片即時投放 (1920×462) ", padding=10)
        media_frame.pack(fill=tk.X, pady=(0, 10))

        file_row = ttk.Frame(media_frame)
        file_row.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(file_row, text="檔案路徑：").pack(side=tk.LEFT)
        self.media_path_var = tk.StringVar()
        ttk.Entry(file_row, textvariable=self.media_path_var).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
        ttk.Button(file_row, text="選擇檔案...", command=self.browse_media).pack(side=tk.LEFT)

        opt_row = ttk.Frame(media_frame)
        opt_row.pack(fill=tk.X)
        ttk.Label(opt_row, text="縮放比例：").pack(side=tk.LEFT)
        self.fit_var = tk.StringVar(value="cover")
        ttk.Combobox(opt_row, textvariable=self.fit_var, values=["cover", "contain", "stretch"], width=10, state="readonly").pack(side=tk.LEFT, padx=(4, 15))
        ttk.Label(opt_row, text="(cover = 滿版裁切無黑邊 / contain = 完整顯示)").pack(side=tk.LEFT)
        ttk.Button(opt_row, text="▶ 立即投放到副螢幕", command=self.play_single_media).pack(side=tk.RIGHT)

        disp_frame = ttk.LabelFrame(parent, text=" 螢幕硬體顯示設定 ", padding=10)
        disp_frame.pack(fill=tk.X)

        ttk.Label(disp_frame, text="背光亮度：").pack(side=tk.LEFT)
        self.brightness_var = tk.IntVar(value=80)
        self.brightness_label = ttk.Label(disp_frame, text="80%", width=5)
        ttk.Scale(
            disp_frame,
            from_=0,
            to=100,
            orient=tk.HORIZONTAL,
            variable=self.brightness_var,
            length=180,
            command=lambda v: self.brightness_label.config(text=f"{int(float(v))}%"),
        ).pack(side=tk.LEFT, padx=6)
        self.brightness_label.pack(side=tk.LEFT, padx=(0, 20))

        self.rotate_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(disp_frame, text="畫面翻轉 180° (倒置安裝時勾選)", variable=self.rotate_var).pack(side=tk.LEFT)
        ttk.Button(disp_frame, text="套用硬體設定", command=self.save_display_settings).pack(side=tk.RIGHT)

    def _build_bg_crop_tab(self, parent: ttk.Frame):
        bg_frame = ttk.LabelFrame(parent, text=" 1. 背景媒體與 1920×462 取景裁切 ", padding=10)
        bg_frame.pack(fill=tk.X, pady=(0, 8))

        img_row = ttk.Frame(bg_frame)
        img_row.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(img_row, text="媒體路徑：").pack(side=tk.LEFT)
        self.web_bg_var = tk.StringVar(value=str(Path.home() / "Pictures/bg_test.jpg"))
        ttk.Entry(img_row, textvariable=self.web_bg_var).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
        ttk.Button(img_row, text="選擇檔案...", command=self._browse_web_bg).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(img_row, text="✂️ 視覺化框選裁切", command=self.open_visual_cropper).pack(side=tk.LEFT)

        crop_grid = ttk.Frame(bg_frame)
        crop_grid.pack(fill=tk.X)
        crop_grid.columnconfigure(1, weight=1)
        crop_grid.columnconfigure(4, weight=1)
        crop_grid.columnconfigure(7, weight=1)

        ttk.Label(crop_grid, text="水平位置(X)：").grid(row=0, column=0, sticky=tk.W)
        self.web_posx_var = tk.IntVar(value=50)
        self.web_posx_lbl = ttk.Label(crop_grid, text="50%", width=5)
        ttk.Scale(
            crop_grid,
            from_=0,
            to=100,
            orient=tk.HORIZONTAL,
            variable=self.web_posx_var,
            command=lambda v: self.web_posx_lbl.config(text=f"{int(float(v))}%"),
        ).grid(row=0, column=1, sticky=tk.EW, padx=4)
        self.web_posx_lbl.grid(row=0, column=2, padx=(0, 14))

        ttk.Label(crop_grid, text="垂直裁切(Y)：").grid(row=0, column=3, sticky=tk.W)
        self.web_posy_var = tk.IntVar(value=50)
        self.web_posy_lbl = ttk.Label(crop_grid, text="50%", width=5)
        ttk.Scale(
            crop_grid,
            from_=0,
            to=100,
            orient=tk.HORIZONTAL,
            variable=self.web_posy_var,
            command=lambda v: self.web_posy_lbl.config(text=f"{int(float(v))}%"),
        ).grid(row=0, column=4, sticky=tk.EW, padx=4)
        self.web_posy_lbl.grid(row=0, column=5, padx=(0, 14))

        ttk.Label(crop_grid, text="畫面縮放：").grid(row=0, column=6, sticky=tk.W)
        self.web_zoom_var = tk.IntVar(value=100)
        self.web_zoom_lbl = ttk.Label(crop_grid, text="100%", width=5)
        ttk.Scale(
            crop_grid,
            from_=100,
            to=250,
            orient=tk.HORIZONTAL,
            variable=self.web_zoom_var,
            command=lambda v: self.web_zoom_lbl.config(text=f"{int(float(v))}%"),
        ).grid(row=0, column=7, sticky=tk.EW, padx=4)
        self.web_zoom_lbl.grid(row=0, column=8)

        car_frame = ttk.LabelFrame(parent, text=" 2. 動態背景輪播清單 (清單有 2 張以上時自動平滑淡入淡出輪播) ", padding=10)
        car_frame.pack(fill=tk.X, pady=(0, 8))

        car_top = ttk.Frame(car_frame)
        car_top.pack(fill=tk.X, pady=(0, 6))

        ttk.Button(car_top, text="+ 批次加入多張圖片/影片", command=self.add_files_to_bg_carousel).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(car_top, text="+ 加入上方目前媒體與裁切", command=self.add_current_to_bg_carousel).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(car_top, text="🔄 更新選取項裁切", command=self.update_selected_bg_carousel_crop).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(car_top, text="- 移除", command=self.remove_selected_bg_carousel).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(car_top, text="清空", command=self.clear_bg_carousel).pack(side=tk.LEFT)

        ttk.Label(car_top, text="秒").pack(side=tk.RIGHT)
        self.bg_interval_var = tk.StringVar(value="30")
        ttk.Entry(car_top, textvariable=self.bg_interval_var, width=5, justify=tk.CENTER).pack(side=tk.RIGHT, padx=3)
        ttk.Label(car_top, text="輪播間隔：").pack(side=tk.RIGHT)

        self.bg_carousel_listbox = tk.Listbox(car_frame, height=4, font=("Menlo", 11))
        self.bg_carousel_listbox.pack(fill=tk.X)
        self.bg_carousel_listbox.bind("<<ListboxSelect>>", self._on_bg_carousel_selected)

        layout_frame = ttk.LabelFrame(parent, text=" 3. 卡片透明度、背景暗化與時鐘版面配置 ", padding=10)
        layout_frame.pack(fill=tk.X, pady=(0, 8))
        layout_frame.columnconfigure(1, weight=1)
        layout_frame.columnconfigure(5, weight=1)

        ttk.Label(layout_frame, text="卡片透明度：").grid(row=0, column=0, sticky=tk.W, pady=3)
        self.web_card_trans_var = tk.IntVar(value=54)
        self.web_card_trans_entry_var = tk.StringVar(value="54")
        ttk.Scale(
            layout_frame,
            from_=0,
            to=100,
            orient=tk.HORIZONTAL,
            variable=self.web_card_trans_var,
            command=self._on_trans_slider_changed,
        ).grid(row=0, column=1, sticky=tk.EW, padx=6, pady=3)
        trans_entry = ttk.Entry(layout_frame, textvariable=self.web_card_trans_entry_var, width=5, justify=tk.CENTER)
        trans_entry.grid(row=0, column=2, pady=3)
        trans_entry.bind("<Return>", self._on_trans_entry_commit)
        trans_entry.bind("<FocusOut>", self._on_trans_entry_commit)
        ttk.Label(layout_frame, text="%").grid(row=0, column=3, padx=(2, 20), pady=3)

        ttk.Label(layout_frame, text="背景暗化：").grid(row=0, column=4, sticky=tk.W, pady=3)
        self.web_dim_var = tk.IntVar(value=35)
        self.web_dim_entry_var = tk.StringVar(value="35")
        ttk.Scale(
            layout_frame,
            from_=0,
            to=95,
            orient=tk.HORIZONTAL,
            variable=self.web_dim_var,
            command=self._on_dim_slider_changed,
        ).grid(row=0, column=5, sticky=tk.EW, padx=6, pady=3)
        dim_entry = ttk.Entry(layout_frame, textvariable=self.web_dim_entry_var, width=5, justify=tk.CENTER)
        dim_entry.grid(row=0, column=6, pady=3)
        dim_entry.bind("<Return>", self._on_dim_entry_commit)
        dim_entry.bind("<FocusOut>", self._on_dim_entry_commit)
        ttk.Label(layout_frame, text="%").grid(row=0, column=7, padx=(2, 0), pady=3)

        row_pos = ttk.Frame(layout_frame)
        row_pos.grid(row=1, column=0, columnspan=8, sticky=tk.EW, pady=(6, 0))

        ttk.Label(row_pos, text="時鐘字形：").pack(side=tk.LEFT)
        self.web_font_var = tk.StringVar(value="現代無襯線 (SF Pro)")
        ttk.Combobox(
            row_pos,
            textvariable=self.web_font_var,
            values=list(CLOCK_FONT_OPTIONS.keys()),
            width=24,
            state="readonly",
        ).pack(side=tk.LEFT, padx=(4, 20))

        ttk.Label(row_pos, text="時鐘位置：").pack(side=tk.LEFT)
        self.web_align_var = tk.StringVar(value="right")
        ttk.Combobox(
            row_pos,
            textvariable=self.web_align_var,
            values=["right", "center", "left"],
            width=8,
            state="readonly",
        ).pack(side=tk.LEFT, padx=(4, 8))
        ttk.Label(row_pos, text="(center 自動將監控拆分成時鐘左右兩側)", foreground="#666666").pack(side=tk.LEFT)

        action_bar = ttk.Frame(parent)
        action_bar.pack(fill=tk.X, pady=(4, 0))
        self.web_startup_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(action_bar, text="設為開機預設顯示畫面", variable=self.web_startup_var).pack(side=tk.LEFT)
        ttk.Button(action_bar, text="🖼️ 立即套用動態背景與輪播設定", command=self.launch_bg_clock_web).pack(side=tk.RIGHT)

    def _build_hud_colors_tab(self, parent: ttk.Frame):
        preset_frame = ttk.LabelFrame(parent, text=" 1. 看板多色風格預設管理 ", padding=10)
        preset_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(preset_frame, text="選擇風格預設：").pack(side=tk.LEFT)
        self.hud_preset_var = tk.StringVar(value="深海極光 (預設冰藍)")
        self.hud_preset_cb = ttk.Combobox(
            preset_frame,
            textvariable=self.hud_preset_var,
            values=list(self._get_all_hud_presets().keys()),
            width=32,
            state="readonly",
        )
        self.hud_preset_cb.pack(side=tk.LEFT, padx=6)
        self.hud_preset_cb.bind("<<ComboboxSelected>>", self._on_hud_preset_selected)

        ttk.Button(preset_frame, text="➕ 另存為新風格", command=self.save_custom_hud_preset).pack(side=tk.LEFT, padx=(4, 4))
        ttk.Button(preset_frame, text="🗑️ 刪除自訂", command=self.delete_custom_hud_preset).pack(side=tk.LEFT)

        colors_frame = ttk.LabelFrame(parent, text=" 2. 各區塊獨立顏色設定 (點擊左側色塊或「選色」開啟調色盤) ", padding=10)
        colors_frame.pack(fill=tk.X, pady=(0, 10))
        colors_frame.columnconfigure(1, weight=1)
        colors_frame.columnconfigure(3, weight=1)

        self.web_clock_color_var = tk.StringVar(value="#FFFFFF")
        self.web_sec_color_var = tk.StringVar(value="#38BDF8")
        self.web_accent_var = tk.StringVar(value="#38BDF8")
        self.web_card_bg_var = tk.StringVar(value="#0A0E16")
        self.web_cpu_color_var = tk.StringVar(value="#38BDF8")
        self.web_gpu_color_var = tk.StringVar(value="#E879F9")
        self.web_mem_color_var = tk.StringVar(value="#34D399")

        color_items = [
            ("主時鐘數字色：", self.web_clock_color_var, "CPU 負載條色：", self.web_cpu_color_var),
            ("秒數 / 星期標籤：", self.web_sec_color_var, "GPU 負載條色：", self.web_gpu_color_var),
            ("天氣溫度文字色：", self.web_accent_var, "記憶體 RAM 條色：", self.web_mem_color_var),
            ("毛玻璃卡片底色：", self.web_card_bg_var, None, None),
        ]

        for r_idx, (lbl1, var1, lbl2, var2) in enumerate(color_items):
            ttk.Label(colors_frame, text=lbl1).grid(row=r_idx, column=0, sticky=tk.W, pady=4, padx=(0, 6))
            self._create_color_picker_widget(colors_frame, var1).grid(row=r_idx, column=1, sticky=tk.W, pady=4, padx=(0, 20))
            if lbl2 and var2:
                ttk.Label(colors_frame, text=lbl2).grid(row=r_idx, column=2, sticky=tk.W, pady=4, padx=(0, 6))
                self._create_color_picker_widget(colors_frame, var2).grid(row=r_idx, column=3, sticky=tk.W, pady=4)

        peak_box = ttk.LabelFrame(parent, text=" 3. 峰值變色階段設定 (CPU / GPU / RAM 負載超過閥值時自動變色) ", padding=10)
        peak_box.pack(fill=tk.X, pady=(0, 10))

        peak_top = ttk.Frame(peak_box)
        peak_top.pack(fill=tk.X, pady=(0, 6))

        self.peak_enabled_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(peak_top, text="啟用峰值變色", variable=self.peak_enabled_var).pack(side=tk.LEFT, padx=(0, 14))

        ttk.Label(peak_top, text="閥值(%)：").pack(side=tk.LEFT)
        self.peak_th_entry_var = tk.StringVar(value="75")
        ttk.Entry(peak_top, textvariable=self.peak_th_entry_var, width=5, justify=tk.CENTER).pack(side=tk.LEFT, padx=(3, 10))

        ttk.Label(peak_top, text="變色：").pack(side=tk.LEFT)
        self.peak_col_entry_var = tk.StringVar(value="#F97316")
        self._create_color_picker_widget(peak_top, self.peak_col_entry_var).pack(side=tk.LEFT, padx=(2, 10))

        peak_btns = ttk.Frame(peak_box)
        peak_btns.pack(fill=tk.X, pady=(0, 6))
        ttk.Button(peak_btns, text="➕ 新增 / 更新此階段", command=self.add_or_update_peak_stage).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(peak_btns, text="➖ 刪除選取階段", command=self.remove_selected_peak_stage).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(peak_btns, text="🔄 重設預設階段", command=self.reset_peak_stages).pack(side=tk.RIGHT)

        self.peak_listbox = tk.Listbox(peak_box, height=3, font=("Menlo", 11))
        self.peak_listbox.pack(fill=tk.X)
        self.peak_listbox.bind("<<ListboxSelect>>", self._on_peak_list_selected)
        self._refresh_peak_listbox()

        apply_bar = ttk.Frame(parent)
        apply_bar.pack(fill=tk.X)
        ttk.Button(apply_bar, text="🎨 立即套用配色與峰值設定至動態背景", command=self.launch_bg_clock_web).pack(side=tk.RIGHT)

    def _build_solid_theme_tab(self, parent: ttk.Frame):
        color_frame = ttk.LabelFrame(parent, text=" 內建儀表板與時鐘純色主題 (僅套用於原生 dashboard / clock 模式) ", padding=12)
        color_frame.pack(fill=tk.X)

        target_row = ttk.Frame(color_frame)
        target_row.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(target_row, text="套用對象：", font=("Helvetica", 12, "bold")).pack(side=tk.LEFT)
        self.theme_apply_dash = tk.BooleanVar(value=True)
        self.theme_apply_clock = tk.BooleanVar(value=True)
        ttk.Checkbutton(target_row, text="📊 系統監控儀表板 (Dashboard)", variable=self.theme_apply_dash).pack(side=tk.LEFT, padx=(10, 18))
        ttk.Checkbutton(target_row, text="🕒 內建時鐘 (Clock)", variable=self.theme_apply_clock).pack(side=tk.LEFT)

        preset_row = ttk.Frame(color_frame)
        preset_row.pack(fill=tk.X, pady=(0, 12))
        ttk.Label(preset_row, text="配色預設：").pack(side=tk.LEFT)
        self.preset_var = tk.StringVar(value="經典純黑 (Classic Black)")
        self.theme_preset_cb = ttk.Combobox(
            preset_row,
            textvariable=self.preset_var,
            values=list(self._get_all_theme_presets().keys()),
            width=30,
            state="readonly",
        )
        self.theme_preset_cb.pack(side=tk.LEFT, padx=6)
        self.theme_preset_cb.bind("<<ComboboxSelected>>", self._on_preset_selected)

        ttk.Button(preset_row, text="➕ 另存為新配色", command=self.save_custom_theme_preset).pack(side=tk.LEFT, padx=(4, 4))
        ttk.Button(preset_row, text="🗑️ 刪除自訂", command=self.delete_custom_theme_preset).pack(side=tk.LEFT)

        hex_row = ttk.Frame(color_frame)
        hex_row.pack(fill=tk.X, pady=(0, 14))
        ttk.Label(hex_row, text="背景色碼：").pack(side=tk.LEFT)
        self.bg_color_var = tk.StringVar(value="#000000")
        self._create_color_picker_widget(hex_row, self.bg_color_var).pack(side=tk.LEFT, padx=(4, 24))

        ttk.Label(hex_row, text="強調色碼：").pack(side=tk.LEFT)
        self.accent_color_var = tk.StringVar(value="#00D4FF")
        self._create_color_picker_widget(hex_row, self.accent_color_var).pack(side=tk.LEFT, padx=4)

        color_btn_row = ttk.Frame(color_frame)
        color_btn_row.pack(fill=tk.X)
        ttk.Button(color_btn_row, text="🔄 還原預設配色", command=self.reset_theme_settings).pack(side=tk.LEFT)
        ttk.Button(color_btn_row, text="✅ 套用配色至勾選對象", command=self.apply_checked_color_theme).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(color_btn_row, text="👁️ 切換預覽時鐘/儀表板", command=self.toggle_theme_preview_screen).pack(side=tk.RIGHT)

    def _build_rotation_tab(self, parent: ttk.Frame):
        rot_frame = ttk.LabelFrame(parent, text=" 原生系統自動輪播清單 (開機預設循環播放) ", padding=10)
        rot_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            rot_frame,
            text="提示：建議將圖片與 MP4 影片放在 ~/Pictures 或 ~/Movies，避免放在桌面或下載項目導致背景服務無權讀取。",
            foreground="#555555",
        ).pack(anchor=tk.W, pady=(0, 8))

        list_box_frame = ttk.Frame(rot_frame)
        list_box_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        self.playlist_listbox = tk.Listbox(list_box_frame, height=11, font=("Menlo", 11))
        self.playlist_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(list_box_frame, orient=tk.VERTICAL, command=self.playlist_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.playlist_listbox.config(yscrollcommand=scrollbar.set)

        rot_ctrl = ttk.Frame(rot_frame)
        rot_ctrl.pack(fill=tk.X)

        ttk.Label(rot_ctrl, text="停留秒數：").pack(side=tk.LEFT)
        self.sec_var = tk.StringVar(value="20")
        ttk.Entry(rot_ctrl, textvariable=self.sec_var, width=5).pack(side=tk.LEFT, padx=(2, 10))

        ttk.Button(rot_ctrl, text="+ 加入圖片/影片", command=self.add_media_to_playlist).pack(side=tk.LEFT, padx=3)
        ttk.Button(rot_ctrl, text="+ 加入儀表板", command=self.add_dashboard_to_playlist).pack(side=tk.LEFT, padx=3)
        ttk.Button(rot_ctrl, text="- 移除選取", command=self.remove_selected_playlist).pack(side=tk.LEFT, padx=3)
        ttk.Button(rot_ctrl, text="💾 儲存並啟動輪播", command=self.save_and_apply_rotation).pack(side=tk.RIGHT)

    def _build_power_tab(self, parent: ttk.Frame):
        sched_frame = ttk.LabelFrame(parent, text=" 每日定時自動開關排程 (config.toml [[schedule]]) ", padding=10)
        sched_frame.pack(fill=tk.X, pady=(0, 12))

        self.sched_enabled_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            sched_frame,
            text="啟用每日自動開關屏排程",
            variable=self.sched_enabled_var,
        ).grid(row=0, column=0, columnspan=4, sticky=tk.W, pady=(0, 8))

        ttk.Label(sched_frame, text="自動關屏時間 (HH:MM)：").grid(row=1, column=0, sticky=tk.W, pady=4)
        self.off_time_var = tk.StringVar(value="00:30")
        ttk.Entry(sched_frame, textvariable=self.off_time_var, width=8).grid(row=1, column=1, sticky=tk.W, padx=(4, 24), pady=4)

        ttk.Label(sched_frame, text="自動開屏時間 (HH:MM)：").grid(row=1, column=2, sticky=tk.W, pady=4)
        self.on_time_var = tk.StringVar(value="08:30")
        ttk.Entry(sched_frame, textvariable=self.on_time_var, width=8).grid(row=1, column=3, sticky=tk.W, padx=4, pady=4)

        ttk.Label(sched_frame, text="開屏顯示模式：").grid(row=2, column=0, sticky=tk.W, pady=4)
        self.on_mode_var = tk.StringVar(value="dashboard")
        ttk.Combobox(
            sched_frame,
            textvariable=self.on_mode_var,
            values=["dashboard", "clock", "web", "rotation", "on"],
            width=12,
            state="readonly",
        ).grid(row=2, column=1, sticky=tk.W, padx=(4, 24), pady=4)

        ttk.Label(sched_frame, text="開屏背光亮度 (%)：").grid(row=2, column=2, sticky=tk.W, pady=4)
        self.sched_brightness_var = tk.StringVar(value="80")
        ttk.Entry(sched_frame, textvariable=self.sched_brightness_var, width=8).grid(row=2, column=3, sticky=tk.W, padx=4, pady=4)

        sched_btns = ttk.Frame(sched_frame)
        sched_btns.grid(row=3, column=0, columnspan=4, sticky=tk.EW, pady=(10, 0))
        ttk.Button(sched_btns, text="💾 儲存並套用排程", command=self.save_schedule_settings).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(sched_btns, text="⏸ 暫停排程", command=lambda: self._exec_async(["schedule", "pause"], "暫停排程")).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(sched_btns, text="▶ 恢復排程", command=lambda: self._exec_async(["schedule", "resume"], "恢復排程")).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(sched_btns, text="📋 查看排程狀態", command=self.show_schedule_status).pack(side=tk.RIGHT)

        sleep_frame = ttk.LabelFrame(parent, text=" Mac 睡眠與鎖定畫面同步 (sleepwatcher) ", padding=10)
        sleep_frame.pack(fill=tk.X)

        status_row = ttk.Frame(sleep_frame)
        status_row.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(status_row, text="睡眠監聽服務狀態：", font=("Helvetica", 12, "bold")).pack(side=tk.LEFT)
        self.sleepwatcher_var = tk.StringVar(value="檢查中...")
        ttk.Label(status_row, textvariable=self.sleepwatcher_var, foreground="#0066CC").pack(side=tk.LEFT, padx=6)

        ttk.Label(
            sleep_frame,
            text="功能說明：Mac 進入睡眠、主螢幕黑屏或停留在鎖定畫面時自動關閉副螢幕背光（過濾半夜鍵鼠誤喚醒）；\n直到你輸入密碼或 Touch ID 解鎖進入桌面時，副螢幕才會自動亮起。",
            foreground="#444444",
        ).pack(anchor=tk.W, pady=(0, 10))

        sleep_btns = ttk.Frame(sleep_frame)
        sleep_btns.pack(fill=tk.X)
        ttk.Button(sleep_btns, text="✅ 啟用並更新睡眠同步", command=self.enable_sleep_sync).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(sleep_btns, text="⏹ 停用睡眠同步", command=self.disable_sleep_sync).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(sleep_btns, text="📄 查看睡眠日誌", command=self.view_sleep_log).pack(side=tk.RIGHT)

    def _build_color_tab(self, parent: ttk.Frame):
        wb_frame = ttk.LabelFrame(parent, text=" 1. 螢幕白平衡與色溫即時校準 (支援新增自訂命名色溫預設) ", padding=10)
        wb_frame.pack(fill=tk.X, pady=(0, 10))

        preset_row = ttk.Frame(wb_frame)
        preset_row.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(preset_row, text="校準預設：", font=("Helvetica", 12, "bold")).pack(side=tk.LEFT)
        self.wb_preset_var = tk.StringVar(value="標準白平衡 (6500K 預設)")
        self.wb_preset_cb = ttk.Combobox(
            preset_row,
            textvariable=self.wb_preset_var,
            values=list(self._get_all_wb_presets().keys()),
            width=33,
            state="readonly",
        )
        self.wb_preset_cb.pack(side=tk.LEFT, padx=6)
        self.wb_preset_cb.bind("<<ComboboxSelected>>", self._on_wb_preset_selected)

        ttk.Button(preset_row, text="➕ 另存為新色溫", command=self.save_custom_wb_preset).pack(side=tk.LEFT, padx=(4, 4))
        ttk.Button(preset_row, text="🗑️ 刪除自訂", command=self.delete_custom_wb_preset).pack(side=tk.LEFT)

        row1 = ttk.Frame(wb_frame)
        row1.pack(fill=tk.X, pady=4)
        ttk.Label(row1, text="色溫冷暖 (冷藍 ← 0 → 暖黃)：", width=26).pack(side=tk.LEFT)
        self.wb_temp_var = tk.IntVar(value=0)
        self.wb_temp_lbl = ttk.Label(row1, text="0", width=5)
        ttk.Scale(
            row1,
            from_=-50,
            to=50,
            orient=tk.HORIZONTAL,
            variable=self.wb_temp_var,
            length=280,
            command=lambda v: self.wb_temp_lbl.config(text=f"{int(float(v)):+d}" if int(float(v)) != 0 else "0"),
        ).pack(side=tk.LEFT, padx=6)
        self.wb_temp_lbl.pack(side=tk.LEFT)

        row2 = ttk.Frame(wb_frame)
        row2.pack(fill=tk.X, pady=4)
        ttk.Label(row2, text="色調偏移 (補綠 ← 0 → 補洋紅)：", width=26).pack(side=tk.LEFT)
        self.wb_tint_var = tk.IntVar(value=0)
        self.wb_tint_lbl = ttk.Label(row2, text="0", width=5)
        ttk.Scale(
            row2,
            from_=-50,
            to=50,
            orient=tk.HORIZONTAL,
            variable=self.wb_tint_var,
            length=280,
            command=lambda v: self.wb_tint_lbl.config(text=f"{int(float(v)):+d}" if int(float(v)) != 0 else "0"),
        ).pack(side=tk.LEFT, padx=6)
        self.wb_tint_lbl.pack(side=tk.LEFT)

        row3 = ttk.Frame(wb_frame)
        row3.pack(fill=tk.X, pady=4)
        ttk.Label(row3, text="背景飽和度 (%)：", width=15).pack(side=tk.LEFT)
        self.wb_sat_var = tk.IntVar(value=100)
        self.wb_sat_lbl = ttk.Label(row3, text="100%", width=5)
        ttk.Scale(
            row3,
            from_=50,
            to=150,
            orient=tk.HORIZONTAL,
            variable=self.wb_sat_var,
            length=140,
            command=lambda v: self.wb_sat_lbl.config(text=f"{int(float(v))}%"),
        ).pack(side=tk.LEFT, padx=4)
        self.wb_sat_lbl.pack(side=tk.LEFT, padx=(0, 15))

        ttk.Label(row3, text="背景對比度 (%)：", width=15).pack(side=tk.LEFT)
        self.wb_con_var = tk.IntVar(value=100)
        self.wb_con_lbl = ttk.Label(row3, text="100%", width=5)
        ttk.Scale(
            row3,
            from_=70,
            to=135,
            orient=tk.HORIZONTAL,
            variable=self.wb_con_var,
            length=140,
            command=lambda v: self.wb_con_lbl.config(text=f"{int(float(v))}%"),
        ).pack(side=tk.LEFT, padx=4)
        self.wb_con_lbl.pack(side=tk.LEFT)

        wb_btns = ttk.Frame(wb_frame)
        wb_btns.pack(fill=tk.X, pady=(10, 0))
        ttk.Button(wb_btns, text="🔄 歸零重設 (標準 6500K)", command=self.reset_wb_calibration).pack(side=tk.LEFT)
        ttk.Button(wb_btns, text="🎨 立即套用至動態背景網頁", command=self.launch_bg_clock_web).pack(side=tk.RIGHT)

        bake_frame = ttk.LabelFrame(parent, text=" 2. 離線圖片 / MP4 色彩校準輸出 (供「即時控制」與「自動輪播」使用) ", padding=10)
        bake_frame.pack(fill=tk.X)

        ttk.Label(
            bake_frame,
            text="說明：若你使用原生圖片/影片播放模式（非動態網頁），可透過上方色溫與飽和度參數將圖片或 MP4 轉存為校色版檔案並直接投放。",
            foreground="#444444",
        ).pack(anchor=tk.W, pady=(0, 8))

        bake_row = ttk.Frame(bake_frame)
        bake_row.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(bake_row, text="原始媒體路徑：").pack(side=tk.LEFT)
        self.bake_src_var = tk.StringVar()
        ttk.Entry(bake_row, textvariable=self.bake_src_var).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
        ttk.Button(bake_row, text="選擇圖片/影片...", command=self._browse_bake_src).pack(side=tk.LEFT)

        bake_btns = ttk.Frame(bake_frame)
        bake_btns.pack(fill=tk.X)
        ttk.Button(bake_btns, text="🎞️ 輸出校色檔案至 ~/Pictures 並立即投放", command=self.bake_and_play_calibrated_media).pack(side=tk.RIGHT)

    # 場景模式 (Scene Profile) 方法
    def _refresh_scene_listbox(self):
        self.scene_listbox.delete(0, tk.END)
        for name, cfg in self.scene_profiles.items():
            br = cfg.get("brightness", 80)
            wp = cfg.get("web_params", {})
            m_label = "AI監控" if wp.get("mode") == "ai" else "標準監控"
            al = wp.get("align", "right")
            tp = wp.get("temp", "0")
            self.scene_listbox.insert(
                tk.END,
                f"🎬 {name}  |  亮度:{br}%  模式:{m_label}  位置:{al}  色溫:{tp}",
            )

    def _collect_current_scene_dict(self) -> dict:
        q_dict = self._build_current_web_query_dict()
        return {
            "brightness": int(self.brightness_var.get()),
            "web_params": q_dict,
        }

    def save_current_as_scene(self):
        name = ask_custom_name("儲存為整機場景模式", "請為目前整套設定命名（包含亮度、看板模式、配色、色溫與背景）：", parent=self.root)
        if not name or not name.strip():
            return
        clean_name = name.strip()
        if clean_name in self.scene_profiles:
            if not messagebox.askyesno("名稱重複", f"場景「{clean_name}」已存在，是否覆蓋？"):
                return
        self.scene_profiles[clean_name] = self._collect_current_scene_dict()
        self._save_scene_profiles_to_disk()
        self._refresh_scene_listbox()
        self.set_log(f"成功：已儲存場景「{clean_name}」（選單列圖示亦可直接一鍵切換）")

    def overwrite_selected_scene(self):
        sel = self.scene_listbox.curselection()
        if not sel:
            messagebox.showinfo("提示", "請先在列表中點選要覆蓋更新的場景名稱。")
            return
        name = list(self.scene_profiles.keys())[sel[0]]
        self.scene_profiles[name] = self._collect_current_scene_dict()
        self._save_scene_profiles_to_disk()
        self._refresh_scene_listbox()
        self.scene_listbox.selection_set(sel[0])
        self.set_log(f"成功：已將目前所有參數更新至場景「{name}」")

    def delete_selected_scene(self):
        sel = self.scene_listbox.curselection()
        if not sel:
            messagebox.showinfo("提示", "請先在列表中點選要刪除的場景。")
            return
        name = list(self.scene_profiles.keys())[sel[0]]
        if messagebox.askyesno("確認刪除", f"確定要刪除場景「{name}」嗎？"):
            del self.scene_profiles[name]
            self._save_scene_profiles_to_disk()
            self._refresh_scene_listbox()
            self.set_log(f"已刪除場景「{name}」")

    def apply_selected_scene(self):
        sel = self.scene_listbox.curselection()
        if not sel:
            messagebox.showinfo("提示", "請先在列表中點選要套用的場景。")
            return
        if not CLOCK_HTML_PATH.exists():
            messagebox.showwarning("找不到網頁", f"請先建立網頁檔案：{CLOCK_HTML_PATH}")
            return

        name = list(self.scene_profiles.keys())[sel[0]]
        cfg = self.scene_profiles[name]

        br = max(0, min(100, int(cfg.get("brightness", 80))))
        self.brightness_var.set(br)
        self.brightness_label.config(text=f"{br}%")

        wp = cfg.get("web_params", {})
        if isinstance(wp, dict):
            self._apply_query_dict_to_vars(wp)

        rotate = 180 if self.rotate_var.get() else 0
        q_dict = self._build_current_web_query_dict()
        full_url = f"file://{CLOCK_HTML_PATH}?{urllib.parse.urlencode(q_dict)}"
        save_startup = self.web_startup_var.get()

        self.set_log(f"執行中：正在切換至場景「{name}」...")

        def worker():
            try:
                self._ensure_config_exists()
                text = CONFIG_PATH.read_text(encoding="utf-8")
                updated = update_display_section(text, br, rotate)
                if save_startup:
                    cleaned = remove_toml_sections(updated, {"startup"})
                    updated = cleaned + "\n[startup]\nshow = \"web\"\nurl = \"" + full_url + "\"\n"
                CONFIG_PATH.write_text(updated, encoding="utf-8")

                run_ssp_cmd(["brightness", str(br)])
                run_ssp_cmd(["config", "reload"])
                ok, out = run_ssp_cmd(["web", full_url], timeout=15)
                if ok:
                    self.set_log(f"成功：已切換至場景「{name}」（亮度 {br}%）")
                else:
                    self.set_log(f"失敗：切換場景錯誤 -> {out}")
            except Exception as e:
                self.set_log(f"失敗：{e}")
            self.root.after(500, self.refresh_status)

        threading.Thread(target=worker, daemon=True).start()


    # AI 服務健康端點管理
    def _refresh_ai_ep_listbox(self):
        self.ai_ep_listbox.delete(0, tk.END)
        for idx, ep in enumerate(self.ai_endpoints, start=1):
            self.ai_ep_listbox.insert(tk.END, f"{idx}. [{ep['name']}]  {ep['url']}")

    def _on_ai_ep_selected(self, _event=None):
        sel = self.ai_ep_listbox.curselection()
        if not sel:
            return
        ep = self.ai_endpoints[sel[0]]
        self.ai_ep_name_var.set(ep["name"])
        self.ai_ep_url_var.set(ep["url"])

    def add_or_update_ai_endpoint(self):
        name = self.ai_ep_name_var.get().strip()
        url = self.ai_ep_url_var.get().strip()
        if not name or not url.startswith(("http://", "https://")):
            messagebox.showwarning("格式錯誤", "請輸入服務名稱以及以 http:// 或 https:// 開頭的探測網址。")
            return
        updated = False
        for ep in self.ai_endpoints:
            if ep["name"] == name:
                ep["url"] = url
                updated = True
                break
        if not updated:
            self.ai_endpoints.append({"name": name, "url": url})
        self._save_ai_endpoints_to_disk()
        self._refresh_ai_ep_listbox()
        self.set_log(f"{'已更新' if updated else '已新增'} AI 探測端點：{name}")

    def remove_selected_ai_endpoint(self):
        sel = self.ai_ep_listbox.curselection()
        if not sel:
            return
        for idx in reversed(sel):
            del self.ai_endpoints[idx]
        self._save_ai_endpoints_to_disk()
        self._refresh_ai_ep_listbox()

    # 頂部選單列常駐控制
    def start_and_enable_menubar(self):
        if not MENUBAR_SCRIPT_PATH.exists():
            messagebox.showerror("錯誤", f"找不到選單列腳本：{MENUBAR_SCRIPT_PATH}")
            return
        py_bin = "/opt/homebrew/bin/python3.12" if os.path.exists("/opt/homebrew/bin/python3.12") else "/usr/bin/python3"
        plist_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>com.user.ssp-menubar</string>
  <key>ProgramArguments</key>
  <array>
    <string>{py_bin}</string>
    <string>{MENUBAR_SCRIPT_PATH}</string>
  </array>
  <key>RunAtLoad</key>
  <true/>
  <key>KeepAlive</key>
  <true/>
  <key>StandardOutPath</key>
  <string>/tmp/ssp_menubar.log</string>
  <key>StandardErrorPath</key>
  <string>/tmp/ssp_menubar.log</string>
</dict>
</plist>
"""
        MENUBAR_PLIST_PATH.parent.mkdir(parents=True, exist_ok=True)
        MENUBAR_PLIST_PATH.write_text(plist_xml, encoding="utf-8")
        run_cmd(["launchctl", "unload", str(MENUBAR_PLIST_PATH)])
        run_cmd(["pkill", "-f", str(MENUBAR_SCRIPT_PATH)])
        ok, out = run_cmd(["launchctl", "load", str(MENUBAR_PLIST_PATH)])
        if ok:
            self.set_log("成功：已啟動頂部選單列圖示 (🖥️) 並設為開機自動常駐")
        else:
            self.set_log(f"失敗：{out}")
        self.root.after(600, self.refresh_status)

    def stop_menubar_icon(self):
        if MENUBAR_PLIST_PATH.exists():
            run_cmd(["launchctl", "unload", str(MENUBAR_PLIST_PATH)])
        run_cmd(["pkill", "-f", str(MENUBAR_SCRIPT_PATH)])
        self.set_log("已停止頂部選單列圖示")
        self.root.after(500, self.refresh_status)

    # 動態背景輪播清單操作方法
    def _refresh_bg_carousel_ui(self):
        self.bg_carousel_listbox.delete(0, tk.END)
        for idx, item in enumerate(self.bg_carousel, start=1):
            fname = os.path.basename(item["path"])
            self.bg_carousel_listbox.insert(
                tk.END,
                f"{idx}. {fname}   [X:{item['posx']}%  Y:{item['posy']}%  縮放:{item['zoom']}%]",
            )

    def add_files_to_bg_carousel(self):
        paths = filedialog.askopenfilenames(
            title="選擇要加入動態背景輪播的多張圖片、GIF 或 MP4",
            filetypes=[
                ("媒體檔案", "*.png *.jpg *.jpeg *.webp *.gif *.mp4 *.mov *.mkv"),
                ("所有檔案", "*.*"),
            ],
        )
        if not paths:
            return
        for p in paths:
            self.bg_carousel.append({"path": p, "posx": 50, "posy": 50, "zoom": 100})
        self._refresh_bg_carousel_ui()
        self.set_log(f"已加入 {len(paths)} 個項目至動態背景輪播清單（共 {len(self.bg_carousel)} 項）")

    def add_current_to_bg_carousel(self):
        path = self.web_bg_var.get().strip()
        if not path or not os.path.exists(path):
            messagebox.showwarning("提示", "請先在上方選擇有效的背景圖片或 MP4 檔案。")
            return
        self.bg_carousel.append({
            "path": path,
            "posx": int(self.web_posx_var.get()),
            "posy": int(self.web_posy_var.get()),
            "zoom": int(self.web_zoom_var.get()),
        })
        self._refresh_bg_carousel_ui()
        self.bg_carousel_listbox.selection_clear(0, tk.END)
        self.bg_carousel_listbox.selection_set(tk.END)
        self.set_log(f"已將 {os.path.basename(path)} 與目前裁切座標加入輪播清單")

    def _on_bg_carousel_selected(self, _event=None):
        sel = self.bg_carousel_listbox.curselection()
        if not sel:
            return
        item = self.bg_carousel[sel[0]]
        self.web_bg_var.set(item["path"])
        self.web_posx_var.set(item["posx"])
        self.web_posy_var.set(item["posy"])
        self.web_zoom_var.set(item["zoom"])
        self._update_crop_labels()

    def _sync_crop_to_selected_bg_carousel(self):
        sel = self.bg_carousel_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        self.bg_carousel[idx]["path"] = self.web_bg_var.get().strip()
        self.bg_carousel[idx]["posx"] = int(self.web_posx_var.get())
        self.bg_carousel[idx]["posy"] = int(self.web_posy_var.get())
        self.bg_carousel[idx]["zoom"] = int(self.web_zoom_var.get())
        self._refresh_bg_carousel_ui()
        self.bg_carousel_listbox.selection_set(idx)

    def update_selected_bg_carousel_crop(self):
        sel = self.bg_carousel_listbox.curselection()
        if not sel:
            messagebox.showinfo("提示", "請先在輪播清單中點選要更新的項目。")
            return
        self._sync_crop_to_selected_bg_carousel()
        self.set_log("已將目前裁切座標更新至選取的輪播項目")

    def remove_selected_bg_carousel(self):
        sel = self.bg_carousel_listbox.curselection()
        if not sel:
            return
        for idx in reversed(sel):
            del self.bg_carousel[idx]
        self._refresh_bg_carousel_ui()

    def clear_bg_carousel(self):
        self.bg_carousel.clear()
        self._refresh_bg_carousel_ui()
        self.set_log("已清空動態背景輪播清單（將改用上方單一媒體顯示）")

    def _on_trans_slider_changed(self, val):
        iv = int(round(float(val)))
        self.web_card_trans_entry_var.set(str(iv))

    def _on_trans_entry_commit(self, _event=None):
        try:
            iv = int(float(self.web_card_trans_entry_var.get().strip()))
        except ValueError:
            iv = int(self.web_card_trans_var.get())
        iv = max(0, min(100, iv))
        self.web_card_trans_var.set(iv)
        self.web_card_trans_entry_var.set(str(iv))

    def _on_dim_slider_changed(self, val):
        iv = int(round(float(val)))
        self.web_dim_entry_var.set(str(iv))

    def _on_dim_entry_commit(self, _event=None):
        try:
            iv = int(float(self.web_dim_entry_var.get().strip()))
        except ValueError:
            iv = int(self.web_dim_var.get())
        iv = max(0, min(95, iv))
        self.web_dim_var.set(iv)
        self.web_dim_entry_var.set(str(iv))

    def _refresh_peak_listbox(self):
        self.peak_stages.sort(key=lambda x: x["threshold"])
        self.peak_listbox.delete(0, tk.END)
        for idx, st in enumerate(self.peak_stages, start=1):
            self.peak_listbox.insert(tk.END, f"階段 {idx}：負載 >= {st['threshold']:>3d}%  →  變色為 {st['color']}")

    def _on_peak_list_selected(self, _event=None):
        sel = self.peak_listbox.curselection()
        if not sel:
            return
        st = self.peak_stages[sel[0]]
        self.peak_th_entry_var.set(str(st["threshold"]))
        self.peak_col_entry_var.set(st["color"])

    def add_or_update_peak_stage(self):
        try:
            th = int(float(self.peak_th_entry_var.get().strip()))
        except ValueError:
            messagebox.showwarning("格式錯誤", "閥值必須為 1 到 100 之間的整數。")
            return
        if th < 1 or th > 100:
            messagebox.showwarning("數值範圍錯誤", "閥值必須介於 1% 到 100% 之間。")
            return

        col = self.peak_col_entry_var.get().strip().upper()
        if not re.match(r"^#[0-9A-F]{6}$", col):
            messagebox.showwarning("格式錯誤", "變色碼格式必須為 #RRGGBB（例如 #F97316）。")
            return

        replaced = False
        for st in self.peak_stages:
            if st["threshold"] == th:
                st["color"] = col
                replaced = True
                break
        if not replaced:
            self.peak_stages.append({"threshold": th, "color": col})

        self._refresh_peak_listbox()
        self.set_log(f"{'已更新' if replaced else '已新增'}峰值變色階段：>= {th}% → {col}")

    def remove_selected_peak_stage(self):
        sel = self.peak_listbox.curselection()
        if not sel:
            messagebox.showinfo("提示", "請先在列表中點選要刪除的峰值階段。")
            return
        for idx in reversed(sel):
            del self.peak_stages[idx]
        self._refresh_peak_listbox()

    def reset_peak_stages(self):
        self.peak_stages = [dict(x) for x in DEFAULT_PEAK_STAGES]
        self._refresh_peak_listbox()

    def _on_hud_preset_selected(self, _event=None):
        p = self._get_all_hud_presets().get(self.hud_preset_var.get())
        if not p:
            return
        font_code = p.get("font", "sf")
        if font_code in CLOCK_FONT_REV:
            self.web_font_var.set(CLOCK_FONT_REV[font_code])
        self.web_clock_color_var.set(p.get("clock_color", "#FFFFFF"))
        self.web_sec_color_var.set(p.get("sec_color", "#38BDF8"))
        self.web_accent_var.set(p.get("accent", "#38BDF8"))
        self.web_cpu_color_var.set(p.get("cpu_color", p.get("accent", "#38BDF8")))
        self.web_gpu_color_var.set(p.get("gpu_color", "#E879F9"))
        self.web_mem_color_var.set(p.get("mem_color", "#34D399"))
        self.web_card_bg_var.set(p.get("card_bg", "#0A0E16"))
        trans = int(p.get("card_trans", 54))
        self.web_card_trans_var.set(trans)
        self.web_card_trans_entry_var.set(str(trans))
        if "peak_enabled" in p:
            self.peak_enabled_var.set(bool(p["peak_enabled"]))
        if "peaks" in p and isinstance(p["peaks"], list):
            self.peak_stages = [dict(x) for x in p["peaks"]]
            self._refresh_peak_listbox()

    def save_custom_hud_preset(self):
        colors = [
            self.web_clock_color_var.get().strip().upper(),
            self.web_sec_color_var.get().strip().upper(),
            self.web_accent_var.get().strip().upper(),
            self.web_cpu_color_var.get().strip().upper(),
            self.web_gpu_color_var.get().strip().upper(),
            self.web_mem_color_var.get().strip().upper(),
            self.web_card_bg_var.get().strip().upper(),
        ]
        if any(not re.match(r"^#[0-9A-F]{6}$", c) for c in colors):
            messagebox.showwarning("格式錯誤", "儲存前請確認所有色碼欄位均為合法的 #RRGGBB 格式。")
            return

        self._on_trans_entry_commit()
        name = ask_custom_name("另存為新看板風格", "請為這組字形、透明度、三條配色與峰值設定命名：", parent=self.root)
        if not name or not name.strip():
            return
        clean_name = name.strip()
        if clean_name in self.custom_hud_presets:
            if not messagebox.askyesno("名稱重複", f"自訂風格「{clean_name}」已存在，是否覆蓋？"):
                return

        self.custom_hud_presets[clean_name] = {
            "font": CLOCK_FONT_OPTIONS.get(self.web_font_var.get(), "sf"),
            "clock_color": colors[0],
            "sec_color": colors[1],
            "accent": colors[2],
            "cpu_color": colors[3],
            "gpu_color": colors[4],
            "mem_color": colors[5],
            "card_bg": colors[6],
            "card_trans": int(self.web_card_trans_var.get()),
            "peak_enabled": bool(self.peak_enabled_var.get()),
            "peaks": [dict(x) for x in self.peak_stages],
        }
        self._save_custom_presets_to_disk()

        all_keys = list(self._get_all_hud_presets().keys())
        self.hud_preset_cb["values"] = all_keys
        self.hud_preset_var.set(f"[自訂] {clean_name}")
        self.set_log(f"成功：已新增自訂看板風格「{clean_name}」")

    def delete_custom_hud_preset(self):
        sel = self.hud_preset_var.get()
        if not sel.startswith("[自訂] "):
            messagebox.showinfo("提示", "內建預設無法刪除，請先選擇一個帶有 [自訂] 標記的項目。")
            return
        clean_name = sel[len("[自訂] "):]
        if clean_name in self.custom_hud_presets:
            del self.custom_hud_presets[clean_name]
            self._save_custom_presets_to_disk()
            all_keys = list(self._get_all_hud_presets().keys())
            self.hud_preset_cb["values"] = all_keys
            self.hud_preset_var.set(all_keys[0])
            self._on_hud_preset_selected()
            self.set_log(f"已刪除自訂看板風格「{clean_name}」")

    def save_custom_theme_preset(self):
        bg_val = self.bg_color_var.get().strip().upper()
        accent_val = self.accent_color_var.get().strip().upper()
        if not re.match(r"^#[0-9A-F]{6}$", bg_val) or not re.match(r"^#[0-9A-F]{6}$", accent_val):
            messagebox.showwarning("格式錯誤", "儲存前請確認背景色碼與強調色碼均為合法的 #RRGGBB 格式。")
            return

        name = ask_custom_name("另存為新配色預設", "請為這組新配色命名（將新增至下拉選單，不會覆蓋內建預設）：", parent=self.root)
        if not name or not name.strip():
            return
        clean_name = name.strip()
        if clean_name in self.custom_theme_presets:
            if not messagebox.askyesno("名稱重複", f"自訂配色「{clean_name}」已存在，是否覆蓋？"):
                return

        self.custom_theme_presets[clean_name] = {"bg": bg_val, "accent": accent_val}
        self._save_custom_presets_to_disk()

        all_keys = list(self._get_all_theme_presets().keys())
        self.theme_preset_cb["values"] = all_keys
        self.preset_var.set(f"[自訂] {clean_name}")
        self.set_log(f"成功：已新增自訂配色「{clean_name}」({bg_val} / {accent_val})")

    def delete_custom_theme_preset(self):
        sel = self.preset_var.get()
        if not sel.startswith("[自訂] "):
            messagebox.showinfo("提示", "內建預設無法刪除，請先選擇一個帶有 [自訂] 標記的項目。")
            return
        clean_name = sel[len("[自訂] "):]
        if clean_name in self.custom_theme_presets:
            del self.custom_theme_presets[clean_name]
            self._save_custom_presets_to_disk()
            all_keys = list(self._get_all_theme_presets().keys())
            self.theme_preset_cb["values"] = all_keys
            self.preset_var.set(all_keys[0])
            self._on_preset_selected()
            self.set_log(f"已刪除自訂配色「{clean_name}」")

    def save_custom_wb_preset(self):
        name = ask_custom_name("另存為新色溫預設", "請為這組新色溫命名（將新增至下拉選單，不會覆蓋內建預設）：", parent=self.root)
        if not name or not name.strip():
            return
        clean_name = name.strip()
        if clean_name in self.custom_wb_presets:
            if not messagebox.askyesno("名稱重複", f"自訂色溫「{clean_name}」已存在，是否覆蓋？"):
                return

        self.custom_wb_presets[clean_name] = {
            "temp": int(self.wb_temp_var.get()),
            "tint": int(self.wb_tint_var.get()),
            "sat": int(self.wb_sat_var.get()),
            "con": int(self.wb_con_var.get()),
        }
        self._save_custom_presets_to_disk()

        all_keys = list(self._get_all_wb_presets().keys())
        self.wb_preset_cb["values"] = all_keys
        self.wb_preset_var.set(f"[自訂] {clean_name}")
        self.set_log(f"成功：已新增自訂色溫預設「{clean_name}」")

    def delete_custom_wb_preset(self):
        sel = self.wb_preset_var.get()
        if not sel.startswith("[自訂] "):
            messagebox.showinfo("提示", "內建預設無法刪除，請先選擇一個帶有 [自訂] 標記的項目。")
            return
        clean_name = sel[len("[自訂] "):]
        if clean_name in self.custom_wb_presets:
            del self.custom_wb_presets[clean_name]
            self._save_custom_presets_to_disk()
            all_keys = list(self._get_all_wb_presets().keys())
            self.wb_preset_cb["values"] = all_keys
            self.wb_preset_var.set(all_keys[0])
            self._on_wb_preset_selected()
            self.set_log(f"已刪除自訂色溫預設「{clean_name}」")

    def _on_wb_preset_selected(self, _event=None):
        p = self._get_all_wb_presets().get(self.wb_preset_var.get())
        if p:
            self.wb_temp_var.set(p["temp"])
            self.wb_tint_var.set(p["tint"])
            self.wb_sat_var.set(p["sat"])
            self.wb_con_var.set(p["con"])
            self._update_wb_labels()

    def _update_wb_labels(self):
        t = int(self.wb_temp_var.get())
        g = int(self.wb_tint_var.get())
        self.wb_temp_lbl.config(text=f"{t:+d}" if t != 0 else "0")
        self.wb_tint_lbl.config(text=f"{g:+d}" if g != 0 else "0")
        self.wb_sat_lbl.config(text=f"{int(self.wb_sat_var.get())}%")
        self.wb_con_lbl.config(text=f"{int(self.wb_con_var.get())}%")

    def reset_wb_calibration(self):
        self.wb_preset_var.set("標準白平衡 (6500K 預設)")
        self.wb_temp_var.set(0)
        self.wb_tint_var.set(0)
        self.wb_sat_var.set(100)
        self.wb_con_var.set(100)
        self._update_wb_labels()
        self.launch_bg_clock_web()

    def _browse_bake_src(self):
        path = filedialog.askopenfilename(
            title="選擇要進行色溫校準的圖片或 MP4 影片",
            filetypes=[
                ("媒體檔案", "*.png *.jpg *.jpeg *.webp *.mp4 *.mov *.mkv"),
                ("所有檔案", "*.*"),
            ],
        )
        if path:
            self.bake_src_var.set(path)

    def bake_and_play_calibrated_media(self):
        src = self.bake_src_var.get().strip()
        if not src or not os.path.exists(src):
            messagebox.showwarning("提示", "請先選擇有效的原始圖片或影片檔案。")
            return

        t_val = int(self.wb_temp_var.get()) / 100.0
        g_val = int(self.wb_tint_var.get()) / 100.0
        sat_val = round(int(self.wb_sat_var.get()) / 100.0, 2)
        con_val = round(int(self.wb_con_var.get()) / 100.0, 2)

        rs = round(max(-0.5, min(0.5, t_val * 0.45 - g_val * 0.2)), 3)
        gs = round(max(-0.5, min(0.5, -g_val * 0.45)), 3)
        bs = round(max(-0.5, min(0.5, -t_val * 0.55 - g_val * 0.2)), 3)

        out_dir = Path.home() / "Pictures/calibrated"
        out_dir.mkdir(parents=True, exist_ok=True)
        src_path = Path(src)
        out_path = out_dir / f"{src_path.stem}_calibrated{src_path.suffix}"

        vf = f"colorbalance=rs={rs}:gs={gs}:bs={bs}:rm={rs}:gm={gs}:bm={bs},eq=saturation={sat_val}:contrast={con_val}"
        self.set_log(f"執行中：正在透過 ffmpeg 輸出校色檔案 {out_path.name}...")

        def worker():
            cmd = ["ffmpeg", "-y", "-i", str(src_path), "-vf", vf]
            if src_path.suffix.lower() in {".mp4", ".mov", ".mkv"}:
                cmd += ["-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-an"]
            cmd.append(str(out_path))

            ok, out = run_cmd(cmd, timeout=60)
            if ok and out_path.exists():
                self.root.after(0, lambda: self.media_path_var.set(str(out_path)))
                ok_show, out_show = run_ssp_cmd(["show", str(out_path), "--fit", self.fit_var.get()])
                if not ok_show and "unexpected argument" in out_show:
                    ok_show, out_show = run_ssp_cmd(["show", str(out_path)])
                if ok_show:
                    self.set_log(f"成功：已輸出校色檔並投放 ({out_path.name})")
                else:
                    self.set_log(f"已輸出至 {out_path}，但投放失敗：{out_show}")
            else:
                self.set_log(f"失敗：ffmpeg 校色處理錯誤 -> {out}")
            self.root.after(500, self.refresh_status)

        threading.Thread(target=worker, daemon=True).start()

    def _update_crop_labels(self):
        self.web_posx_lbl.config(text=f"{int(self.web_posx_var.get())}%")
        self.web_posy_lbl.config(text=f"{int(self.web_posy_var.get())}%")
        self.web_zoom_lbl.config(text=f"{int(self.web_zoom_var.get())}%")

    def open_visual_cropper(self):
        bg_path = self.web_bg_var.get().strip()
        if not bg_path or not os.path.exists(bg_path):
            messagebox.showwarning("提示", "請先選擇有效的圖片或 MP4 影片檔案。")
            return
        VisualCropDialog(self, bg_path)

    def _on_preset_selected(self, _event=None):
        preset = self._get_all_theme_presets().get(self.preset_var.get())
        if preset:
            self.bg_color_var.set(preset["bg"])
            self.accent_color_var.set(preset["accent"])

    def _pick_color(self, target_var: tk.StringVar):
        initial = target_var.get().strip() or "#000000"
        if not re.match(r"^#[0-9a-fA-F]{6}$", initial):
            initial = "#000000"
        chosen = colorchooser.askcolor(color=initial, title="選擇顏色")
        if chosen and chosen[1]:
            target_var.set(chosen[1].upper())

    def _browse_web_bg(self):
        path = filedialog.askopenfilename(
            title="選擇滿版背景圖片、GIF 或 MP4",
            filetypes=[
                ("媒體檔案", "*.png *.jpg *.jpeg *.webp *.gif *.mp4 *.mov *.mkv"),
                ("所有檔案", "*.*"),
            ],
        )
        if path:
            self.web_bg_var.set(path)
            self.web_posx_var.set(50)
            self.web_posy_var.set(50)
            self.web_zoom_var.set(100)
            self._update_crop_labels()

    def _build_current_web_query_dict(self) -> dict[str, str]:
        valid_carousel = [item for item in self.bg_carousel if os.path.exists(item["path"])]
        bg_path = self.web_bg_var.get().strip()
        if valid_carousel:
            primary_bg = valid_carousel[0]["path"]
            posx_val = int(valid_carousel[0]["posx"])
            posy_val = int(valid_carousel[0]["posy"])
            zoom_val = int(valid_carousel[0]["zoom"])
        else:
            primary_bg = bg_path if (bg_path and os.path.exists(bg_path)) else str(Path.home() / "Pictures/bg_test.jpg")
            posx_val = int(self.web_posx_var.get())
            posy_val = int(self.web_posy_var.get())
            zoom_val = int(self.web_zoom_var.get())

        self._on_dim_entry_commit()
        self._on_trans_entry_commit()

        try:
            interval_val = max(3, int(self.bg_interval_var.get().strip()))
        except ValueError:
            interval_val = 30
        self.bg_interval_var.set(str(interval_val))

        dim_pct = int(self.web_dim_var.get())
        dim_val = round(dim_pct / 100.0, 2)
        card_trans_val = int(self.web_card_trans_var.get())
        align_val = self.web_align_var.get()
        font_code = CLOCK_FONT_OPTIONS.get(self.web_font_var.get(), "sf")
        clock_c = self.web_clock_color_var.get().strip() or "#FFFFFF"
        sec_c = self.web_sec_color_var.get().strip() or "#38BDF8"
        accent_val = self.web_accent_var.get().strip() or "#38BDF8"
        cpu_c = self.web_cpu_color_var.get().strip() or "#38BDF8"
        gpu_c = self.web_gpu_color_var.get().strip() or "#E879F9"
        mem_c = self.web_mem_color_var.get().strip() or "#34D399"
        card_bg = self.web_card_bg_var.get().strip() or "#0A0E16"
        peaks_str = serialize_peaks(self.peak_stages) if self.peak_enabled_var.get() else ""

        q_dict = {
            "mode": self.hud_mode_var.get(),
            "bg": primary_bg,
            "dim": str(dim_val),
            "card_trans": str(card_trans_val),
            "align": align_val,
            "font": font_code,
            "clock_color": clock_c,
            "sec_color": sec_c,
            "accent": accent_val,
            "cpu_color": cpu_c,
            "gpu_color": gpu_c,
            "mem_color": mem_c,
            "card_bg": card_bg,
            "peaks": peaks_str,
            "posx": str(posx_val),
            "posy": str(posy_val),
            "zoom": str(zoom_val),
            "temp": str(int(self.wb_temp_var.get())),
            "tint": str(int(self.wb_tint_var.get())),
            "sat": str(int(self.wb_sat_var.get())),
            "con": str(int(self.wb_con_var.get())),
            "interval": str(interval_val),
        }
        if valid_carousel:
            q_dict["bg_list"] = json.dumps(valid_carousel, ensure_ascii=False, separators=(",", ":"))
        return q_dict

    def _apply_query_dict_to_vars(self, qs: dict):
        def get_one(k: str) -> str | None:
            val = qs.get(k)
            if isinstance(val, list):
                return val[0] if val else None
            return str(val) if val is not None else None

        m_val = get_one("mode")
        if m_val in {"standard", "ai"}:
            self.hud_mode_var.set(m_val)
        bg_v = get_one("bg")
        if bg_v:
            self.web_bg_var.set(bg_v)
        iv_v = get_one("interval")
        if iv_v:
            self.bg_interval_var.set(str(int(float(iv_v))))
        bgl_v = get_one("bg_list")
        if not bgl_v:
            self.bg_carousel.clear()
            self._refresh_bg_carousel_ui()
        if bgl_v:
            try:
                loaded_list = json.loads(bgl_v)
                if isinstance(loaded_list, list):
                    self.bg_carousel = [
                        {
                            "path": str(x["path"]),
                            "posx": int(x.get("posx", 50)),
                            "posy": int(x.get("posy", 50)),
                            "zoom": int(x.get("zoom", 100)),
                        }
                        for x in loaded_list
                        if isinstance(x, dict) and "path" in x
                    ]
                    self._refresh_bg_carousel_ui()
            except Exception:
                pass
        dim_v = get_one("dim")
        if dim_v is not None:
            dp = int(round(float(dim_v) * 100))
            self.web_dim_var.set(dp)
            self.web_dim_entry_var.set(str(dp))
        ct_v = get_one("card_trans")
        if ct_v is not None:
            ct = int(float(ct_v))
            self.web_card_trans_var.set(ct)
            self.web_card_trans_entry_var.set(str(ct))
        al_v = get_one("align")
        if al_v:
            self.web_align_var.set(al_v)
        fn_v = get_one("font")
        if fn_v and fn_v in CLOCK_FONT_REV:
            self.web_font_var.set(CLOCK_FONT_REV[fn_v])
        for key, var in [
            ("clock_color", self.web_clock_color_var),
            ("sec_color", self.web_sec_color_var),
            ("accent", self.web_accent_var),
            ("cpu_color", self.web_cpu_color_var),
            ("gpu_color", self.web_gpu_color_var),
            ("mem_color", self.web_mem_color_var),
            ("card_bg", self.web_card_bg_var),
        ]:
            cv = get_one(key)
            if cv:
                var.set(cv.upper())
        pk_v = get_one("peaks")
        if pk_v is not None:
            if pk_v.strip():
                self.peak_enabled_var.set(True)
                self.peak_stages = parse_peaks_string(pk_v)
            else:
                self.peak_enabled_var.set(False)
            self._refresh_peak_listbox()
        for key, var in [
            ("posx", self.web_posx_var),
            ("posy", self.web_posy_var),
            ("zoom", self.web_zoom_var),
            ("temp", self.wb_temp_var),
            ("tint", self.wb_tint_var),
            ("sat", self.wb_sat_var),
            ("con", self.wb_con_var),
        ]:
            nv = get_one(key)
            if nv is not None:
                var.set(int(float(nv)))
        self._update_crop_labels()
        self._update_wb_labels()

    def launch_bg_clock_web(self):
        if not CLOCK_HTML_PATH.exists():
            messagebox.showwarning("找不到網頁", f"請先建立網頁檔案：{CLOCK_HTML_PATH}")
            return

        valid_carousel = [item for item in self.bg_carousel if os.path.exists(item["path"])]
        bg_path = self.web_bg_var.get().strip()
        if not valid_carousel and (not bg_path or not os.path.exists(bg_path)):
            messagebox.showwarning("提示", "請先選擇有效的背景圖片、GIF 或 MP4 檔案，或加入輪播清單。")
            return

        q_dict = self._build_current_web_query_dict()
        query = urllib.parse.urlencode(q_dict)
        full_url = f"file://{CLOCK_HTML_PATH}?{query}"

        self.set_log("執行中：啟動動態背景看板網頁...")

        def worker():
            try:
                if self.web_startup_var.get():
                    self._ensure_config_exists()
                    text = CONFIG_PATH.read_text(encoding="utf-8")
                    cleaned = remove_toml_sections(text, {"startup"})
                    web_toml = (
                        "\n[startup]\n"
                        'show = "web"\n'
                        f'url = "{full_url}"\n'
                    )
                    CONFIG_PATH.write_text(cleaned + web_toml, encoding="utf-8")
                    run_ssp_cmd(["config", "reload"])

                ok, out = run_ssp_cmd(["web", full_url], timeout=15)
                if ok:
                    m_txt = "AI 服務監控" if q_dict["mode"] == "ai" else "標準監控"
                    self.set_log(f"成功：已套用動態背景 ({m_txt} · 位置:{q_dict['align']} · 透明度:{q_dict['card_trans']}%)")
                else:
                    self.set_log(f"失敗：{out}")
            except Exception as e:
                self.set_log(f"失敗：{e}")
            self.root.after(500, self.refresh_status)

        threading.Thread(target=worker, daemon=True).start()

    def apply_checked_color_theme(self):
        dash_checked = self.theme_apply_dash.get()
        clock_checked = self.theme_apply_clock.get()
        if not dash_checked and not clock_checked:
            messagebox.showwarning("提示", "請至少勾選一個套用對象（儀表板或時鐘）。")
            return

        if dash_checked and not clock_checked:
            preview_mode = "dashboard"
        elif clock_checked and not dash_checked:
            preview_mode = "clock"
        else:
            preview_mode = "dashboard"

        self.save_color_theme(preview_mode)

    def toggle_theme_preview_screen(self):
        dash_checked = self.theme_apply_dash.get()
        clock_checked = self.theme_apply_clock.get()
        if dash_checked and clock_checked:
            next_mode = "clock" if self.last_theme_preview == "dashboard" else "dashboard"
        elif dash_checked:
            next_mode = "dashboard"
        elif clock_checked:
            next_mode = "clock"
        else:
            messagebox.showwarning("提示", "請至少勾選一個套用對象（儀表板或時鐘）。")
            return
        self.last_theme_preview = next_mode
        self._exec_async([next_mode], f"切換預覽至 {next_mode}")

    def save_color_theme(self, preview_mode: str):
        dash_checked = self.theme_apply_dash.get()
        clock_checked = self.theme_apply_clock.get()
        if not dash_checked and not clock_checked:
            messagebox.showwarning("提示", "請至少勾選一個套用對象（儀表板或時鐘）。")
            return

        bg_val = self.bg_color_var.get().strip().upper()
        accent_val = self.accent_color_var.get().strip().upper()
        if not re.match(r"^#[0-9A-F]{6}$", bg_val):
            messagebox.showwarning("格式錯誤", "背景色碼格式必須為 #RRGGBB（例如 #000000）。")
            return
        if accent_val and not re.match(r"^#[0-9A-F]{6}$", accent_val):
            messagebox.showwarning("格式錯誤", "強調色碼格式必須為 #RRGGBB（例如 #00D4FF）。")
            return

        self._ensure_config_exists()
        self.set_log("執行中：套用純色主題設定...")

        def worker():
            try:
                text = CONFIG_PATH.read_text(encoding="utf-8")
                targets = set()
                if dash_checked:
                    targets.add("dashboard")
                if clock_checked:
                    targets.add("clock")

                cleaned = remove_toml_sections(text, targets)
                new_sections = ""
                if dash_checked:
                    new_sections += f'\n[dashboard]\nbackground = "{bg_val}"\n'
                    if accent_val:
                        new_sections += f'accent = "{accent_val}"\n'
                if clock_checked:
                    new_sections += f'\n[clock]\nbackground = "{bg_val}"\n'
                    if accent_val:
                        new_sections += f'color = "{accent_val}"\n'

                CONFIG_PATH.write_text(cleaned + new_sections, encoding="utf-8")
                ok, out = run_ssp_cmd(["config", "reload"])

                if not ok and "unknown field" in out:
                    fallback = cleaned
                    for sec in targets:
                        fallback += f'\n[{sec}]\nbackground = "{bg_val}"\n'
                    CONFIG_PATH.write_text(fallback, encoding="utf-8")
                    ok, out = run_ssp_cmd(["config", "reload"])

                if ok:
                    self.last_theme_preview = preview_mode
                    run_ssp_cmd([preview_mode])
                    applied_names = " + ".join(sorted(targets))
                    self.set_log(f"成功：已寫入 [{applied_names}] 配色並切換顯示 {preview_mode}")
                else:
                    self.set_log(f"失敗：{out}")
            except Exception as e:
                self.set_log(f"失敗：{e}")
            self.root.after(500, self.refresh_status)

        threading.Thread(target=worker, daemon=True).start()

    def reset_theme_settings(self):
        self._ensure_config_exists()
        try:
            text = CONFIG_PATH.read_text(encoding="utf-8")
            cleaned = remove_toml_sections(text, {"dashboard", "clock"})
            CONFIG_PATH.write_text(cleaned, encoding="utf-8")
            self.preset_var.set("經典純黑 (Classic Black)")
            self.bg_color_var.set("#000000")
            self.accent_color_var.set("#00D4FF")
            self._exec_async(["config", "reload"], "還原儀表板與時鐘預設外觀")
        except Exception as e:
            messagebox.showerror("錯誤", f"還原失敗：{e}")

    def set_log(self, msg: str):
        self.root.after(0, lambda: self.log_var.set(msg))

    def _exec_async(self, args: list[str], desc: str):
        self.set_log(f"執行中：{desc}...")

        def worker():
            ok, out = run_ssp_cmd(args)
            if ok:
                self.set_log(f"成功：{desc}" + (f" ({out})" if out else ""))
            else:
                self.set_log(f"失敗：{desc} -> {out}")
            self.root.after(500, self.refresh_status)

        threading.Thread(target=worker, daemon=True).start()

    def refresh_status(self):
        def worker():
            ok_dev, out_dev = run_ssp_cmd(["devices"])
            dev_text = out_dev.splitlines()[0] if (ok_dev and out_dev) else "未偵測到螢幕"

            ok_srv, out_srv = run_ssp_cmd(["status"])
            srv_text = "運行中 (Running)" if ok_srv else f"未運行 ({out_srv or 'Stopped'})"

            ok_brew, out_brew = run_cmd(["brew", "services", "list"])
            sw_text = "未安裝"
            if ok_brew:
                for line in out_brew.splitlines():
                    if line.startswith("sleepwatcher"):
                        parts = line.split()
                        state = parts[1] if len(parts) > 1 else "unknown"
                        sw_text = "已啟用 (started)" if state == "started" else f"已停用 ({state})"
                        break

            ok_mb, _ = run_cmd(["pgrep", "-f", str(MENUBAR_SCRIPT_PATH)])
            mb_text = "運行中 (頂部選單列常駐 🖥️)" if ok_mb else "未啟動"

            self.root.after(0, lambda: self.device_var.set(dev_text))
            self.root.after(0, lambda: self.service_var.set(srv_text))
            self.root.after(0, lambda: self.sleepwatcher_var.set(sw_text))
            self.root.after(0, lambda: self.menubar_status_var.set(mb_text))

        threading.Thread(target=worker, daemon=True).start()

    def show_web(self):
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning("提示", "請輸入有效的網址")
            return
        self._exec_async(["web", url], f"顯示網頁 {url}")

    def browse_media(self):
        path = filedialog.askopenfilename(
            title="選擇圖片、GIF 或 MP4 影片",
            filetypes=[
                ("媒體檔案", "*.png *.jpg *.jpeg *.webp *.gif *.mp4 *.mov *.mkv"),
                ("所有檔案", "*.*"),
            ],
        )
        if path:
            self.media_path_var.set(path)

    def play_single_media(self):
        path = self.media_path_var.get().strip()
        if not path or not os.path.exists(path):
            messagebox.showwarning("提示", "請先選擇有效的圖片或影片檔案")
            return
        fit = self.fit_var.get()
        self.set_log(f"執行中：投放媒體 {os.path.basename(path)}...")

        def worker():
            ok, out = run_ssp_cmd(["show", path, "--fit", fit])
            if not ok and "unexpected argument" in out:
                ok, out = run_ssp_cmd(["show", path])
            if ok:
                self.set_log(f"成功：已投放 {os.path.basename(path)}")
            else:
                self.set_log(f"失敗：{out}")
            self.root.after(500, self.refresh_status)

        threading.Thread(target=worker, daemon=True).start()

    def _update_playlist_ui(self):
        self.playlist_listbox.delete(0, tk.END)
        for idx, item in enumerate(self.playlist, start=1):
            if item["show"] == "dashboard":
                self.playlist_listbox.insert(tk.END, f"{idx}. [儀表板] 系統監控 ({item['seconds']} 秒)")
            else:
                fname = os.path.basename(item["image"])
                self.playlist_listbox.insert(tk.END, f"{idx}. [媒體] {fname} | 縮放:{item['fit']} ({item['seconds']} 秒)")

    def _get_valid_seconds(self) -> int:
        try:
            val = int(self.sec_var.get().strip())
            return max(1, val)
        except ValueError:
            return 20

    def add_media_to_playlist(self):
        paths = filedialog.askopenfilenames(
            title="選擇要加入輪播的圖片、GIF 或 MP4（可多選）",
            filetypes=[
                ("媒體檔案", "*.png *.jpg *.jpeg *.webp *.gif *.mp4 *.mov *.mkv"),
                ("所有檔案", "*.*"),
            ],
        )
        if not paths:
            return
        sec = self._get_valid_seconds()
        fit = self.fit_var.get()
        for p in paths:
            self.playlist.append({"show": "image", "image": p, "fit": fit, "seconds": sec})
        self._update_playlist_ui()

    def add_dashboard_to_playlist(self):
        sec = self._get_valid_seconds()
        self.playlist.append({"show": "dashboard", "seconds": sec})
        self._update_playlist_ui()

    def remove_selected_playlist(self):
        sel = self.playlist_listbox.curselection()
        if not sel:
            return
        for idx in reversed(sel):
            del self.playlist[idx]
        self._update_playlist_ui()

    def _ensure_config_exists(self):
        if not CONFIG_PATH.exists():
            run_ssp_cmd(["config", "init"])
        if CONFIG_PATH.exists() and not BACKUP_PATH.exists():
            shutil.copy2(CONFIG_PATH, BACKUP_PATH)

    def _load_initial_config(self):
        if not CONFIG_PATH.exists():
            return
        try:
            text = CONFIG_PATH.read_text(encoding="utf-8")
            b_match = re.search(r"^\s*brightness\s*=\s*(\d+)", text, re.M)
            if b_match:
                val = int(b_match.group(1))
                self.brightness_var.set(val)
                self.brightness_label.config(text=f"{val}%")
            r_match = re.search(r"^\s*rotate\s*=\s*(\d+)", text, re.M)
            if r_match:
                self.rotate_var.set(int(r_match.group(1)) == 180)

            has_dash = bool(re.search(r"^\s*\[dashboard\]", text, re.M))
            has_clock = bool(re.search(r"^\s*\[clock\]", text, re.M))
            if has_dash or has_clock:
                self.theme_apply_dash.set(has_dash)
                self.theme_apply_clock.set(has_clock)

            theme_m = re.search(r"^\s*\[(dashboard|clock)\](.*?)(?=\n\[|\Z)", text, re.S | re.M)
            if theme_m:
                blk = theme_m.group(2)
                bg_m = re.search(r'^\s*background\s*=\s*"(#[0-9a-fA-F]{6})"', blk, re.M)
                acc_m = re.search(r'^\s*(?:accent|color)\s*=\s*"(#[0-9a-fA-F]{6})"', blk, re.M)
                if bg_m:
                    self.bg_color_var.set(bg_m.group(1).upper())
                if acc_m:
                    self.accent_color_var.set(acc_m.group(1).upper())
                for k, v in self._get_all_theme_presets().items():
                    if v["bg"].upper() == self.bg_color_var.get() and v["accent"].upper() == self.accent_color_var.get():
                        self.preset_var.set(k)
                        break

            web_m = re.search(r'url\s*=\s*"([^"]*clock_bg\.html[^"]*)"', text)
            if web_m:
                parsed = urllib.parse.urlparse(web_m.group(1))
                qs = urllib.parse.parse_qs(parsed.query)
                self._apply_query_dict_to_vars(qs)

                for k, v in self._get_all_wb_presets().items():
                    if (
                        v["temp"] == self.wb_temp_var.get()
                        and v["tint"] == self.wb_tint_var.get()
                        and v["sat"] == self.wb_sat_var.get()
                        and v["con"] == self.wb_con_var.get()
                    ):
                        self.wb_preset_var.set(k)
                        break

            sched_blocks = re.findall(r"\[\[schedule\]\](.*?)(?=\n\[|\Z)", text, re.S)
            if sched_blocks:
                self.sched_enabled_var.set(True)
                for blk in sched_blocks:
                    at_m = re.search(r'at\s*=\s*"(\d{2}:\d{2})"', blk)
                    if not at_m:
                        continue
                    t_val = at_m.group(1)
                    if re.search(r'power\s*=\s*"off"', blk):
                        self.off_time_var.set(t_val)
                    else:
                        self.on_time_var.set(t_val)
                        show_m = re.search(r'show\s*=\s*"([^"]+)"', blk)
                        if show_m:
                            self.on_mode_var.set(show_m.group(1))
                        sb_m = re.search(r"brightness\s*=\s*(\d+)", blk)
                        if sb_m:
                            self.sched_brightness_var.set(sb_m.group(1))
            else:
                self.sched_enabled_var.set(False)
        except Exception:
            pass

    def save_and_apply_rotation(self):
        if not self.playlist:
            messagebox.showwarning("提示", "輪播清單目前是空的，請先加入圖片、影片或儀表板。")
            return

        self._ensure_config_exists()
        try:
            text = CONFIG_PATH.read_text(encoding="utf-8")
            cleaned = remove_toml_sections(text, {"startup", "rotation"})

            rot_entries = []
            for item in self.playlist:
                if item["show"] == "dashboard":
                    rot_entries.append(f'  {{ show = "dashboard", seconds = {item["seconds"]} }},')
                else:
                    esc_path = item["image"].replace("\\", "\\\\").replace('"', '\\"')
                    rot_entries.append(
                        f'  {{ show = "image", image = "{esc_path}", fit = "{item["fit"]}", seconds = {item["seconds"]} }},'
                    )

            new_blocks = (
                "\n[startup]\n"
                'show = "rotation"\n\n'
                "[rotation]\n"
                "every = 20\n"
                "show = [\n"
                + "\n".join(rot_entries)
                + "\n]\n"
            )
            CONFIG_PATH.write_text(cleaned + new_blocks, encoding="utf-8")
            self._exec_async(["config", "reload"], "寫入輪播清單並套用")
        except Exception as e:
            messagebox.showerror("錯誤", f"寫入設定檔失敗：{e}")

    def save_display_settings(self):
        self._ensure_config_exists()
        brightness = int(self.brightness_var.get())
        rotate = 180 if self.rotate_var.get() else 0
        try:
            text = CONFIG_PATH.read_text(encoding="utf-8")
            updated = update_display_section(text, brightness, rotate)
            CONFIG_PATH.write_text(updated, encoding="utf-8")
            run_ssp_cmd(["brightness", str(brightness)])
            self._exec_async(["config", "reload"], f"更新亮度 {brightness}% / 旋轉 {rotate}°")
        except Exception as e:
            messagebox.showerror("錯誤", f"更新顯示設定失敗：{e}")

    def save_schedule_settings(self):
        self._ensure_config_exists()
        try:
            text = CONFIG_PATH.read_text(encoding="utf-8")
            cleaned = remove_toml_sections(text, {"schedule"})

            if not self.sched_enabled_var.get():
                CONFIG_PATH.write_text(cleaned, encoding="utf-8")
                self._exec_async(["config", "reload"], "已停用並移除定時排程")
                return

            off_t = self.off_time_var.get().strip()
            on_t = self.on_time_var.get().strip()
            if not re.match(r"^\d{2}:\d{2}$", off_t) or not re.match(r"^\d{2}:\d{2}$", on_t):
                messagebox.showwarning("格式錯誤", "時間格式必須為 24 小時制 HH:MM（例如 00:30 或 08:30）")
                return

            try:
                sb = max(0, min(100, int(self.sched_brightness_var.get().strip())))
            except ValueError:
                sb = 80

            on_mode = self.on_mode_var.get()
            on_action = 'power = "on"' if on_mode == "on" else f'show = "{on_mode}"'

            sched_toml = (
                "\n[[schedule]]\n"
                f'at = "{off_t}"\n'
                'power = "off"\n\n'
                "[[schedule]]\n"
                f'at = "{on_t}"\n'
                f"{on_action}\n"
                f"brightness = {sb}\n"
            )
            CONFIG_PATH.write_text(cleaned + sched_toml, encoding="utf-8")
            self._exec_async(["config", "reload"], f"套用排程（{off_t} 關屏 / {on_t} 開屏）")
        except Exception as e:
            messagebox.showerror("錯誤", f"寫入排程失敗：{e}")

    def show_schedule_status(self):
        ok, out = run_ssp_cmd(["schedule"])
        messagebox.showinfo("目前排程狀態", out if out else "尚未設定任何排程。")

    def enable_sleep_sync(self):
        self.set_log("執行中：寫入睡眠同步腳本並啟動 sleepwatcher...")

        def worker():
            try:
                SLEEP_SCRIPT.write_text(SLEEP_SCRIPT_CONTENT, encoding="utf-8")
                WAKEUP_SCRIPT.write_text(WAKEUP_SCRIPT_CONTENT, encoding="utf-8")
                os.chmod(SLEEP_SCRIPT, 0o755)
                os.chmod(WAKEUP_SCRIPT, 0o755)

                if CONFIG_PATH.exists():
                    text = CONFIG_PATH.read_text(encoding="utf-8")
                    if re.search(r'^on_exit\s*=\s*"leave"', text, re.M):
                        text = re.sub(r'^on_exit\s*=\s*"leave"', 'on_exit = "sleep"', text, flags=re.M)
                        CONFIG_PATH.write_text(text, encoding="utf-8")
                        run_ssp_cmd(["config", "reload"])

                ok, out = run_cmd(["brew", "services", "restart", "sleepwatcher"])
                if ok:
                    self.set_log("成功：已啟用 Mac 睡眠與鎖定畫面同步")
                else:
                    self.set_log(f"失敗：無法啟動 sleepwatcher -> {out}")
            except Exception as e:
                self.set_log(f"失敗：{e}")
            self.root.after(500, self.refresh_status)

        threading.Thread(target=worker, daemon=True).start()

    def disable_sleep_sync(self):
        self.set_log("執行中：停止 sleepwatcher 服務...")

        def worker():
            ok, out = run_cmd(["brew", "services", "stop", "sleepwatcher"])
            if ok:
                self.set_log("成功：已停用睡眠同步服務")
            else:
                self.set_log(f"失敗：{out}")
            self.root.after(500, self.refresh_status)

        threading.Thread(target=worker, daemon=True).start()

    def view_sleep_log(self):
        if not SLEEP_LOG.exists():
            messagebox.showinfo("睡眠日誌", "目前尚無睡眠觸發紀錄（/tmp/ssp_sleep.log 不存在）。")
            return
        try:
            lines = SLEEP_LOG.read_text(encoding="utf-8").splitlines()
            tail_text = "\n".join(lines[-20:]) if lines else "日誌為空。"
            messagebox.showinfo("睡眠同步日誌 (最近 20 筆)", tail_text)
        except Exception as e:
            messagebox.showerror("錯誤", f"讀取日誌失敗：{e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = SSPControllerApp(root)
    root.mainloop()
