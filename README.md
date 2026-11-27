# 9.2 吋 USB 長條副螢幕控制套件 (macOS / Apple Silicon)

適用於 9.2 吋 USB HID 副螢幕（解析度 `1920×462`，VID/PID `0x5548:0x1011`，晶片 `HOTSPOTEKUSB HID DEMO` / `d92` 驅動）的 macOS 完整控制中心與背景服務套件。

## 目錄結構

- `sub-screen-player/`：已加入 `d92` 驅動支援的修改版原始碼
- `controller/ssp_controller.py`：Tkinter 圖形化控制中心
- `stats-server/ssp_stats_server.py`：本機系統監控 HTTP 服務（CPU、RAM 與網速）
- `web-clock/clock_bg.html`：滿版動態背景時鐘與監控看板網頁
- `sleep-sync/`：搭配 `sleepwatcher` 同步 macOS 睡眠與鎖定畫面的腳本
