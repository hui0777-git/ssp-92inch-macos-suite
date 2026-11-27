# 9.2 吋 USB 長條副螢幕控制套件 (macOS / Apple Silicon)

適用於 9.2 吋 USB HID 副螢幕（解析度 `1920×462`，VID/PID `0x5548:0x1011`，晶片 `HOTSPOTEKUSB HID DEMO` / `d92` 驅動）的 macOS 完整控制中心與背景服務套件。

## Credits & Acknowledgements（致謝與版權聲明）

- **核心驅動與背景服務（`sub-screen-player`）**：改編自 [@nomunomu0504](https://github.com/nomunomu0504) 開發的開源專案 **[nomunomu0504/sub-screen-player](https://github.com/nomunomu0504/sub-screen-player)**。原始程式碼著作權與授權條款（詳見 `sub-screen-player/LICENSE`）均歸原作者所有。
- **本儲存庫新增與修改內容**：
  - 針對 9.2 吋 `0x5548:0x1011` (`d92`) 螢幕在 macOS 環境下的驅動適配與編譯調整
  - Python Tkinter 圖形化控制中心（`controller/ssp_controller.py`）
  - 本機即時系統數據 API 服務（`stats-server/ssp_stats_server.py`）
  - 滿版動態背景時鐘與即時監控網頁（`web-clock/clock_bg.html`）
  - 搭配 `sleepwatcher` 的 macOS 睡眠與鎖定畫面同步腳本（`sleep-sync/`）

## 安裝與啟動

1. 安裝相依套件：`brew install rust libusb ffmpeg sleepwatcher`
2. 編譯驅動：`cd sub-screen-player && cargo install --path .`
3. 啟動服務與控制中心：`python3 stats-server/ssp_stats_server.py & python3 controller/ssp_controller.py`
