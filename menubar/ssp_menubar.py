#!/usr/bin/env python3
import json
import os
import re
import subprocess
import urllib.parse
from pathlib import Path
import rumps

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
SCENE_PROFILES_PATH = CONFIG_DIR / "scene_profiles.json"
CLOCK_HTML_PATH = Path.home() / "Pictures/clock_bg.html"
CONTROLLER_SCRIPT = Path.home() / "ssp_controller.py"


def run_ssp(args: list[str]) -> tuple[bool, str]:
    try:
        p = subprocess.run(["ssp"] + args, env=ENV, capture_output=True, text=True, timeout=10)
        return p.returncode == 0, (p.stdout or p.stderr or "").strip()
    except Exception as e:
        return False, str(e)


def remove_toml_sections(text: str, sections: set[str]) -> str:
    lines = text.splitlines()
    out, skip = [], False
    pat = re.compile(r"^\s*\[+([^\]]+)\]+\s*(?:#.*)?$")
    for line in lines:
        m = pat.match(line)
        if m:
            skip = m.group(1).strip() in sections
        if not skip:
            out.append(line)
    return "\n".join(out).strip() + "\n"


def update_brightness_toml(text: str, brightness: int) -> str:
    lines = text.splitlines()
    out, in_disp, has_disp, done = [], False, False, False
    pat = re.compile(r"^\s*\[+([^\]]+)\]+\s*(?:#.*)?$")
    for line in lines:
        m = pat.match(line)
        if m:
            if in_disp and not done:
                out.append(f"brightness = {brightness}")
                done = True
            in_disp = m.group(1).strip() == "display"
            if in_disp:
                has_disp = True
            out.append(line)
            continue
        if in_disp and re.match(r"^\s*#?\s*brightness\s*=", line):
            if not done:
                out.append(f"brightness = {brightness}")
                done = True
            continue
        out.append(line)
    if in_disp and not done:
        out.append(f"brightness = {brightness}")
    res = "\n".join(out)
    if not has_disp:
        res += f"\n\n[display]\nbrightness = {brightness}\n"
    return res


def get_current_web_params() -> dict[str, str]:
    if not CONFIG_PATH.exists():
        return {}
    text = CONFIG_PATH.read_text(encoding="utf-8")
    m = re.search(r'url\s*=\s*"([^"]*clock_bg\.html[^"]*)"', text)
    if not m:
        return {}
    parsed = urllib.parse.urlparse(m.group(1))
    qs = urllib.parse.parse_qs(parsed.query)
    return {k: v[0] for k, v in qs.items() if v}


def apply_web_params(params: dict[str, str], brightness: int | None = None):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if not CONFIG_PATH.exists():
        run_ssp(["config", "init"])
    text = CONFIG_PATH.read_text(encoding="utf-8")
    if brightness is not None:
        text = update_brightness_toml(text, brightness)
        run_ssp(["brightness", str(brightness)])
    cleaned = remove_toml_sections(text, {"startup"})
    full_url = f"file://{CLOCK_HTML_PATH}?{urllib.parse.urlencode(params)}"
    web_toml = f'\n[startup]\nshow = "web"\nurl = "{full_url}"\n'
    CONFIG_PATH.write_text(cleaned + web_toml, encoding="utf-8")
    run_ssp(["config", "reload"])
    run_ssp(["web", full_url])


class SSPMenuBarApp(rumps.App):
    def __init__(self):
        super().__init__("🖥️", quit_button=None)
        self.scene_menu = rumps.MenuItem("🎬 切換場景模式 (Scene)")
        self.mode_std_item = rumps.MenuItem("📊 標準桌面監控模式", callback=lambda _: self.switch_hud_mode("standard"))
        self.mode_ai_item = rumps.MenuItem("🤖 AI 服務監控模式", callback=lambda _: self.switch_hud_mode("ai"))
        self.next_bg_item = rumps.MenuItem("⏭️ 切換下一張背景", callback=self.next_background)

        self.bright_menu = rumps.MenuItem("☀️ 螢幕背光亮度")
        for pct in [100, 80, 60, 40, 20]:
            self.bright_menu.add(rumps.MenuItem(f"{pct}%", callback=lambda _, v=pct: self.set_brightness(v)))

        self.screen_on_item = rumps.MenuItem("💡 開啟副螢幕", callback=lambda _: run_ssp(["on"]))
        self.screen_off_item = rumps.MenuItem("🌙 關閉副螢幕", callback=lambda _: run_ssp(["off"]))
        self.open_gui_item = rumps.MenuItem("⚙️ 開啟完整控制中心...", callback=self.open_controller_gui)
        self.quit_item = rumps.MenuItem("退出選單列圖示", callback=lambda _: rumps.quit_application())

        self.menu = [
            self.scene_menu,
            None,
            self.mode_std_item,
            self.mode_ai_item,
            self.next_bg_item,
            None,
            self.bright_menu,
            self.screen_on_item,
            self.screen_off_item,
            None,
            self.open_gui_item,
            self.quit_item,
        ]
        self.rebuild_scene_submenu()
        self.timer = rumps.Timer(self._periodic_refresh, 10)
        self.timer.start()

    def _periodic_refresh(self, _sender):
        self.rebuild_scene_submenu()

    def rebuild_scene_submenu(self):
        if len(self.scene_menu) > 0:
            self.scene_menu.clear()
        profiles = self._load_scenes()
        if not profiles:
            empty = rumps.MenuItem("(尚未建立場景，請在控制中心新增)")
            empty.set_callback(None)
            self.scene_menu.add(empty)
            return
        for name, cfg in profiles.items():
            self.scene_menu.add(rumps.MenuItem(name, callback=lambda _, n=name, c=cfg: self.apply_scene(n, c)))

    def _load_scenes(self) -> dict[str, dict]:
        if not SCENE_PROFILES_PATH.exists():
            return {}
        try:
            data = json.loads(SCENE_PROFILES_PATH.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def apply_scene(self, name: str, cfg: dict):
        params = get_current_web_params()
        web_p = cfg.get("web_params", {})
        if isinstance(web_p, dict):
            params.update({k: str(v) for k, v in web_p.items()})
        if "bg" not in params:
            params["bg"] = str(Path.home() / "Pictures/bg_test.jpg")
        br = cfg.get("brightness")
        apply_web_params(params, int(br) if br is not None else None)
        rumps.notification("副螢幕場景切換", f"已套用場景：{name}", "")

    def switch_hud_mode(self, mode: str):
        params = get_current_web_params()
        if "bg" not in params:
            params["bg"] = str(Path.home() / "Pictures/bg_test.jpg")
        params["mode"] = mode
        apply_web_params(params)

    def next_background(self, _sender):
        params = get_current_web_params()
        raw_list = params.get("bg_list")
        if not raw_list:
            rumps.notification("提示", "目前未設定多張背景輪播清單", "")
            return
        try:
            items = json.loads(raw_list)
            if isinstance(items, list) and len(items) > 1:
                items = items[1:] + items[:1]
                params["bg_list"] = json.dumps(items, ensure_ascii=False, separators=(",", ":"))
                params["bg"] = items[0]["path"]
                params["posx"] = str(items[0].get("posx", 50))
                params["posy"] = str(items[0].get("posy", 50))
                params["zoom"] = str(items[0].get("zoom", 100))
                apply_web_params(params)
        except Exception:
            pass

    def set_brightness(self, pct: int):
        if CONFIG_PATH.exists():
            text = CONFIG_PATH.read_text(encoding="utf-8")
            CONFIG_PATH.write_text(update_brightness_toml(text, pct), encoding="utf-8")
        run_ssp(["brightness", str(pct)])

    def open_controller_gui(self, _sender):
        subprocess.run(["pkill", "-f", str(CONTROLLER_SCRIPT)], stderr=subprocess.DEVNULL)
        py_bin = "/opt/homebrew/bin/python3.12" if os.path.exists("/opt/homebrew/bin/python3.12") else "python3"
        subprocess.Popen([py_bin, str(CONTROLLER_SCRIPT)], env=ENV, start_new_session=True)


if __name__ == "__main__":
    SSPMenuBarApp().run()
