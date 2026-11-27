#!/bin/bash
for pid in $(pgrep -f "$HOME/.wakeup"); do
  kill "$pid" 2>/dev/null || true
done

echo "$(date '+%Y-%m-%d %H:%M:%S') [SLEEP] 系統進入睡眠，關閉副螢幕" >> /tmp/ssp_sleep.log
"$HOME/.local/bin/ssp" off 2>/dev/null || true
