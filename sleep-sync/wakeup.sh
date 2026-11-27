#!/bin/bash
for pid in $(pgrep -f "$HOME/.wakeup"); do
  if [ "$pid" != "$$" ]; then
    kill "$pid" 2>/dev/null || true
  fi
done

# 喚醒瞬間立即先關閉副螢幕，防止 USB 重連時被 ssp 服務自動點亮
"$HOME/.local/bin/ssp" off 2>/dev/null || true
CURRENT_STATE="off"
echo "$(date '+%Y-%m-%d %H:%M:%S') [WAKE_TRIGGER] 系統喚醒，已先關閉副螢幕並監控解鎖狀態" >> /tmp/ssp_sleep.log

# 回傳 0 代表「主顯示器亮起 且 使用者已解鎖進入桌面」；回傳 1 代表「黑屏 或 停留在鎖定畫面」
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

# 每 2 秒同步一次副螢幕狀態（直到下次系統睡眠被 ~/.sleep 終止）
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
