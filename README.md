# 9.2" USB Strip Sub-Screen Control Suite (macOS) / 9.2 吋 USB 長條副螢幕控制套件

[English](#english) | [繁體中文](#繁體中文)

---

## English

A complete macOS GUI controller, local system telemetry server, dynamic web clock/monitor, and sleep-sync suite for 9.2-inch USB HID strip displays (`1920x462`, VID/PID `0x5548:0x1011`, `HOTSPOTEKUSB HID DEMO` / `d92` driver).

### Credits & Acknowledgements

- **Core Display Engine & CLI (`sub-screen-player`)**: Adapted from the open-source project **[nomunomu0504/sub-screen-player](https://github.com/nomunomu0504/sub-screen-player)** created by [@nomunomu0504](https://github.com/nomunomu0504). All original copyrights and license terms (see `sub-screen-player/LICENSE`) belong to the original author.
- **Additions & Modifications in This Repository**:
  - macOS driver adaptation and build adjustments for the 9.2-inch `0x5548:0x1011` (`d92`) display
  - Python Tkinter GUI Control Center (`controller/ssp_controller.py`)
  - Lightweight local HTTP system telemetry server (`stats-server/ssp_stats_server.py`) providing real-time CPU, RAM, and network speed APIs
  - Fullscreen dynamic image/GIF/MP4 background clock & telemetry HUD (`web-clock/clock_bg.html`)
  - macOS sleep, display-off, and lock-screen synchronization scripts via `sleepwatcher` (`sleep-sync/`)

### Installation & Usage

1. Install dependencies:

       brew install rust libusb ffmpeg sleepwatcher

2. Build and install `ssp`:

       cd sub-screen-player && cargo install --path .

3. Start the telemetry server and GUI controller:

       python3 stats-server/ssp_stats_server.py &
       python3 controller/ssp_controller.py

---

## 繁體中文

適用於 9.2 吋 USB HID 副螢幕（解析度 `1920x462`，VID/PID `0x5548:0x1011`，晶片 `HOTSPOTEKUSB HID DEMO` / `d92` 驅動）的 macOS 完整控制中心、系統數據服務、動態網頁看板與睡眠同步套件。

### 致謝與版權聲明 (Credits & Acknowledgements)

- **核心驅動與背景服務（`sub-screen-player`）**：改編自 [@nomunomu0504](https://github.com/nomunomu0504) 開發的開源專案 **[nomunomu0504/sub-screen-player](https://github.com/nomunomu0504/sub-screen-player)**。原始程式碼著作權與授權條款（詳見 `sub-screen-player/LICENSE`）均歸原作者所有。
- **本儲存庫新增與修改內容**：
  - 針對 9.2 吋 `0x5548:0x1011` (`d92`) 螢幕在 macOS 環境下的驅動適配與編譯調整
  - Python Tkinter 圖形化控制中心（`controller/ssp_controller.py`）
  - 本機即時系統數據 API 服務（`stats-server/ssp_stats_server.py`，提供即時 CPU、RAM 與網速數據）
  - 滿版動態圖片 / GIF / MP4 背景時鐘與即時監控網頁（`web-clock/clock_bg.html`）
  - 搭配 `sleepwatcher` 的 macOS 睡眠、主螢幕黑屏與鎖定畫面同步腳本（`sleep-sync/`）

### 安裝與啟動

1. 安裝相依套件：

       brew install rust libusb ffmpeg sleepwatcher

2. 編譯並安裝 `ssp` 主程式：

       cd sub-screen-player && cargo install --path .

3. 啟動系統數據服務與控制中心：

       python3 stats-server/ssp_stats_server.py &
       python3 controller/ssp_controller.py
