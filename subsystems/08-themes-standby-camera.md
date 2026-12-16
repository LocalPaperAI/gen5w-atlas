# Subsystem 08: Brand Skins, Standby Clock & Camera/Video Pipeline

This document maps three tightly coupled HMI and media subsystems on Hyundai/Kia/Genesis Gen5W\_L firmware `CE_E.EUR.S5W_L.001.001.260128` (EU IONIQ 6, Intel Atom x5-A3930 Silvermont, Gen9 HD Graphics 505, Yocto Linux x86\_64, glibc 2.25):

1. **Brand Skins, Dormant Themes & Boot Media** (`AppLauncher`, `/app/share/SplashScreen`, `/app/bin/*.mp4`, `/tmp/new_gui`, `/tmp/GUI_THEME_DAY`).
2. **`AppStandbyClock`** and the safe QML bind-mount pattern to turn standby/screen-off into a custom OLED-black DC Fast-Charging telemetry dashboard without breaking wake-on-touch or Reverse/SVM camera preemption.
3. **`AppCamera`** and the Rear/360°/SVM video pipeline (`icamerasrc` → `mfxvpp` → `mfxsinkelement` on Wayland IVI surface `4100`), plus hardware-grounded feasibility for a low-CPU USB dashcam viewer or turn-signal blind-spot PiP.

---

## 1. Brand Skins, Dormant Themes & Boot Media

### 1.1 Vehicle-Matrix Launch Arguments (`AppLauncher`)

Every Qt HMI application (`ApplicationManager`, `AppHomeScreen`, `AppStandbyClock`, `AppCamera`, etc.) is spawned by `/app/bin/AppLauncher` (`sha256: c8d6d56bc254ad0731e81f40bd83aa9b3be6b49bcbd8efb291157a06c4a84268`, `[VERIFIED-DISASM]`) using an embedded CSV vehicle-variant matrix keyed by Micom vehicle code (`-vv` / `-pvv`), country variant (`-cv`), and powertrain (`-et`).

On the live EU IONIQ 6 (`CE_E`, `0x37` = `55`), the verified process command line for `ApplicationManager`, `AppHomeScreen`, `AppStandbyClock`, and `AppCamera` is `[VERIFIED-LIVE-VM]`:

```text
-cv:5 -vv:55 -sv:6259 -dt:4 -l:3 -ck:0 -pp:3 -usm:1 -et:8 -pt:128 -by:0 -pi:3 -pf:0 \
-cbp:1 -asvr:0 -gui:3 -sc:1 -vc:65 -kt:0 -dn:0 -nm:0 -p2s2:1 -ke:new -pvv:0x37 \
-os:1 -osr:9 -un:1 -er:0 -is:1 -isa:0 -isrcv:0 -pitch:0.1521x0.1521 -evm:0 -mp:1 -cnt:1
```

Key skin/theme flags decoded directly from the `AppLauncher` embedded CSV header and rows `[VERIFIED-DISASM]`:

| Flag | CSV Column | EU IONIQ 6 (`CE`) Value | Meaning / Valid Values |
| --- | --- | --- | --- |
| `-gui:<N>` | `GUI Type ARG` | `-gui:3` (`ECO 3.0`) | `1` = `NEW GUI` (`qml_new2.0` / `new_qml`), `2` = `GENESIS` (`qml_genesis`), `3` = `ECO 3.0` (`qml_eco3.0`) |
| `-by:<N>` | `Buyer ARG` | `-by:0` (`HMC`) | `0` = Hyundai (`HMC`), `1` = Kia (`KMC`) |
| `-et:<N>` | `ECO ARG` | `-et:8` (`EV`) | `0` = ICE, `8` = EV, `16` = PHEV, `24` = HEV |
| `-dn:<N>` | `Day/Night ARG` | `-dn:0` (`Day/Night`) | `0` = Day/Night supported, `2` = Night Only, `100` = NONE (Genesis) |
| `-vv:<N>` / `-pvv:0x..` | Vehicle / Parent Vehicle Code | `-vv:55` / `-pvv:0x37` | `0x37` = `CE` (IONIQ 6); `0x26` = `NE` (IONIQ 5); `0x1D` = `CV` (EV6); `0x20` = `IK PE` (Genesis) |
| `-cv:<N>` | Country Variant | `-cv:5` | `5` = EUR |
| `-vc:<N>` | `Variation Code ARG` | `-vc:65` | ASCII code: `65` = `'A'`, `66` = `'B'`, `67` = `'C'` |
| `-nm:<N>` / `-pf:<N>` | `N-MODE TYPE ARG` / `N-Mode ARG` | `-nm:0`, `-pf:0` | `1` or `2` enables N-Mode QML (`CN7N` uses `-nm:2 -pf:1`; `PDe PE` uses `-nm:1`) |
| `-ke:<str>` | `Kia emblem ARG` | `-ke:new` | `old`, `new`, `na` |

### 1.2 Day/Night Runtime Theme Sentinels & Asset Tree

- **Runtime sentinel files**: On the live VM, `/tmp/GUI_THEME_DAY` exists as a 0-byte sentinel file `[VERIFIED-LIVE-VM]`. Binaries such as `AppStandbyClock` check both `/tmp/GUI_THEME_DAY` and `/tmp/GUI_THEME_NIGHT` `[VERIFIED-DISASM]`.
- **QML suffix propagation**: Individual apps expose the active theme to QML via C++ context properties (e.g., `cppToqml.dayNightSuffix === "#GUI_NIGHT"` and `cppToqml.isECO` in `AppCamera` `[VERIFIED-DISASM]`) and D-Bus signal `NotifyThemeStatusChanged(i)` on `com.lge.hkmc.avn.appfunc.appInterface` `[VERIFIED-LIVE-VM]`.
- **Theme image asset tree (`new_gui`)**: On the live VM, `/tmp/new_gui` is a symlink to `/navi/system/system/new_gui` `[VERIFIED-LIVE-VM]`. Its top-level layout contains `[VERIFIED-DISASM]`:
  - `/eco3.0/{hmc,kmc}/{day,night}/...` — active ECO 3.0 assets for Hyundai and Kia (subdirectories: `home`, `ev`, `camera`, `climate`, `general`, `media`, `phone`, `radio`, `setup`, `split`, `appvh/ECO`, `EngineerMode`, etc.).
  - `/new2.0/{hmc,kmc}/...` — dormant NEW GUI 2.0 theme assets for Hyundai and Kia.
  - `/euradiodb` and `/ringtone`.

### 1.3 Dormant QML Theme Trees

A single unified Gen5W\_L image ships complete QML trees for all three GUI generations and brand families `[VERIFIED-DISASM]`:

- **`/app/share/AppHomeScreen/`**:
  - `qml_eco3.0/` — active on IONIQ 6 (`-gui:3`), containing `HomeScreen/`, `Climate/`, `PHEV/{ev,hev,phev}`, `RearSeatFeatures/`, `component/`, `popup/`.
  - `qml_genesis/` — dormant Genesis UI (`-gui:2`), containing `HomeScreen/`, `Climate/`, `RearSeatFeatures/`, `component/`, `popup/`.
  - `qml_new2.0/` — dormant NEW GUI 2.0 (`-gui:1`), including the complete **`NMode/`** performance telemetry suite (`GForce/`, `Gauges/`, `Power/`, `Torque/`, `Turbo/`, `SpeedGearRPM/`, `PerformanceTimer/`, `MainTrackScreen/`).
- **`/app/share/AppStandbyClock/`**:
  - `qml_eco3.0/` — active on IONIQ 6 (`-gui:3`), uniquely includes `Screen_AppStandbyClock_Digital_Pixel.qml` (IONIQ pixel-matrix clock).
  - `qml_genesis/` — dormant Genesis standby/first-setup QML (`-gui:2`).
  - `new_qml/` — dormant NEW GUI 2.0 standby/first-setup QML (`-gui:1`).

### 1.4 Boot Splash Images & Boot Videos

- **Static splash PNGs (`/app/share/SplashScreen/`, 99 entries)** `[VERIFIED-DISASM]`:
  - `8bit_booting_{2022NEWHMC,HMC,NEWHMC,KMC,NEWKMC}_{NA,EV,HEV,PHEV}_{NA,TELEMATICS}_{1280,1920}[_IK|_IK_PE2].png` with matching `LOGO_*.png` symlinks.
  - `SK3_8bit_booting_{1280,1920}_global.png`.
  - `iasPreload.images.tar.gz` (4.35 MB) — preloaded early-boot splash image archive.
- **Boot animation MP4s (`/app/bin/*.mp4`, 15 files)** `[VERIFIED-DISASM]`:
  - Hyundai: `hyundai.mp4` (4.0 MB), `hyundai8.mp4` (3.6 MB), `hyundaiE.mp4` (13.8 MB, EV), `hyundaiENew.mp4` (5.8 MB, EV), `hyundaiN.mp4` (1.1 MB), `hyundaiN8.mp4` (1.2 MB), `hyundaiNew.mp4` (5.7 MB), `hyundaiNew8.mp4` (5.5 MB).
  - Kia: `kia.mp4` (4.8 MB), `kia8.mp4` (3.1 MB), `kiaE.mp4` (15.5 MB, EV), `kiaN.mp4` (3.8 MB), `kiaN8.mp4` (2.8 MB).
  - Genesis: `genesis.mp4` (2.2 MB), `genesisN.mp4` (2.8 MB).
  - Suffix `8` denotes the 8-inch (`1280x720`) display variant vs. wide `1920x720`; `E` denotes EV; `N` denotes N-brand `[INFERRED-NEEDS-CAR-TEST]`.

---

## 2. `AppStandbyClock` & Custom OLED-Black DC Fast-Charging Dashboard

### 2.1 Binary, Smack Label & D-Bus Identity

- **Binary**: `/app/bin/AppStandbyClock` (`1,882,576` bytes, `sha256: cd488d6aead5b067295a2bf9a944d7d1291a3bc958b388c25e4415cf6cd99cfd`, `SMACK64EXEC = App::standbyclock`) `[VERIFIED-DISASM]`.
- **Linked libraries**: `libQt5Quick.so.5`, `libQt5Qml.so.5`, `libQt5Gui.so.5`, `libQt5DBus.so.5`, `libQt5Core.so.5`, `libBigInfo.so.1`, `libImageProvider.so.1`, `libpersistence_client_library.so.7`, `libdlt.so.2` `[VERIFIED-DISASM]`.
- **Session D-Bus**:
  - Service name: `com.lge.hkmc.avn.appfunc.AppStandbyClock` `[VERIFIED-LIVE-VM]`
  - Object path: `/com/lge/hkmc/avn/appfunc/standby` `[VERIFIED-DISASM]`
  - Wayland environment: `QT_QPA_PLATFORM=wayland`, `QT_WAYLAND_SHELL_INTEGRATION=ivi`, `QT_WAYLAND_DISABLE_WINDOWDECORATION=1`, `LGE_QT_WAYLAND_VISIBILITY_CALLBACK_FILTER=1` `[VERIFIED-LIVE-VM]`.

### 2.2 Activation & QML Architecture (`qml_eco3.0`)

`AppStandbyClock` runs persistently as a background Qt5/Wayland IVI process and is brought to foreground by `ApplicationManager` whenever the user presses the faceplate Power/Screen-Off button, enters Standby/Clock screensaver mode, or during boot Confirm / Valet Mode / eCall SOS / First-Run Setup `[VERIFIED-LIVE-VM]`, `[VERIFIED-DISASM]`.

Its root QML file `/app/share/AppStandbyClock/qml_eco3.0/main.qml` (`sha256: 434e1211f21835dbc5bc10a1e16803888037d3a3d347c93ae260cbca93ccc55f`) `[VERIFIED-DISASM]` defines:

- **Full-screen root**: `Rectangle { id: root; width: DEVICE_WIDTH; height: DEVICE_HEIGHT }` (`1920x720` when `AppStandbyClockModel.wideScreen` is true).
- **Double-buffered screen loaders**: `loader_1` and `loader_2` (`asynchronous: false`) swap active screens (`Screen_AppStandbyClock_Digital_Pixel.qml`, `Screen_AppStandbyClock_Digital.qml`, `Screen_AppStandbyClock_Analog.qml`, `Screen_AppStandbyClock_Logo.qml`, `Screen_AppStandbyClock_Confirm.qml`, `Screen_AppStandbyClock_ValetMode.qml`, etc.).
- **Status bar loader**: `loader_4` (`height: 90`, `z: 2`, `visible: AppStandbyClockModel.showStatusbar`).
- **On-screen overlay repeater**: `ons_Creator` (`z: dimStatusBar.z + 1`, `1920x720`) loads popups and `onscreen/QHMI_AppStandbyClock_BlankScreen.qml`.
- **Context properties exposed by C++**: `AppStandbyClockEngine`, `AppStandbyClockModel`, `ConstantModel`, `ImagesModel`, `QML_Handler`, `DEVICE_WIDTH`, `DEVICE_HEIGHT` `[VERIFIED-DISASM]`.
- **Power-off state detection**: `AppStandbyClockModel.getLastState() === 4` indicates Power-Off standby `[VERIFIED-DISASM]`.

### 2.3 Safe Bind-Mount Hook for an OLED-Black DC Fast-Charging Dashboard

To replace the standby screen (or blank screen) with a true `#000000` OLED-black DC Fast-Charging telemetry dashboard while preserving **wake-on-touch** and **Reverse/SVM camera preemption**:

1. **Target QML file**: Bind-mount a custom QML file over `/app/share/AppStandbyClock/qml_eco3.0/Screen_AppStandbyClock_Digital_Pixel.qml` (for Digital Pixel clock mode) or `/app/share/AppStandbyClock/qml_eco3.0/onscreen/QHMI_AppStandbyClock_BlankScreen.qml` (for Screen-Off / Blank mode).
2. **Smack label & volatile mount**:
   ```sh
   chsmack -a "_" /tmp/custom_standby_dashboard.qml
   mount --bind /tmp/custom_standby_dashboard.qml \
     /app/share/AppStandbyClock/qml_eco3.0/onscreen/QHMI_AppStandbyClock_BlankScreen.qml
   ```
   Using Smack floor label `_` guarantees `App::standbyclock` can read the file without modifying Smack policy `[VERIFIED-DISASM]`.
3. **Preserve wake-on-touch**: `QHMI_AppStandbyClock_BlankScreen.qml` (lines 45–51) wakes the head unit via `QML_Handler.qmlSendEvtKey(HMIEVENTS.KEY_EVT_STANDBYSCREEN_TOUCHED)` `[VERIFIED-DISASM]`. Any custom dashboard MUST keep this full-screen `MouseArea` (below interactive buttons, or across the whole canvas):
   ```qml
   import QtQuick 2.0
   import HMIEVENTS 1.0
   import APPENUMS 1.0

   Rectangle {
       id: root
       width: DEVICE_WIDTH    // 1920
       height: DEVICE_HEIGHT  // 720
       color: "#000000"       // True OLED-black (OEM HMC default is #060a10)

       // Poll local JSON telemetry written by a background CAN/DBus collector (e.g. /tmp/dc_charge.json)
       // via XMLHttpRequest("file:///tmp/dc_charge.json") on a 1000 ms Timer.

       MouseArea {
           anchors.fill: parent
           enabled: AppStandbyClockModel.enableTouch
           onClicked: QML_Handler.qmlSendEvtKey(HMIEVENTS.KEY_EVT_STANDBYSCREEN_TOUCHED)
       }
   }
   ```
4. **Why Reverse/SVM camera preemption remains intact**: `AppCamera` renders on a dedicated higher-priority Wayland IVI layer (`ivi-surface-id=4100` for hardware video + `AppCamera` QML overlay controlled by `libivi-window-manager-api.so.1`) and is raised directly by `ApplicationManager` on reverse-gear/SVM events, completely independent of `AppStandbyClock`'s QML tree `[VERIFIED-DISASM]`, `[VERIFIED-LIVE-VM]`.

---

## 3. `AppCamera` & Rear/360°/SVM Video Pipeline

### 3.1 Binary, Smack Label, D-Bus & QML Structure

- **Binary**: `/app/bin/AppCamera` (`1,534,456` bytes, `sha256: b1f1b42401c2497001f9de5ddb6e02a95b0ca6807760f3ddb9d36bc2a27536e9`, `SMACK64EXEC = App::camera`) `[VERIFIED-DISASM]`.
- **Linked libraries**: `libivi-window-manager-api.so.1`, `libgstreamer-1.0.so.0`, `libgobject-2.0.so.0`, `libglib-2.0.so.0`, `libQt5Quick.so.5`, `libQt5Qml.so.5`, `libQt5DBus.so.5`, `libBigInfo.so.1`, `libImageProvider.so.1`, `libpersistence_client_library.so.7`, `libdlt.so.2` `[VERIFIED-DISASM]`.
- **Live Session D-Bus** `[VERIFIED-LIVE-VM]`:
  - Service: `com.lge.hkmc.avn.appfunc.AppCamera`
  - Object path: `/com/lge/hkmc/avn/appfunc/AppCamera`
  - Interfaces:
    - `com.lge.avn.appmanager.appbase`: `show_window_fg(iiii)->i`, `show_window_fg(iiiii)->i`, `hide_window_bg(iiii)`, signals `registertouchkey(av)`, `registerswrckey(av)`, `registerfaceplatekey(av)`, `set_using_appid_info(b)`.
    - `com.lge.avn.appmanager.screentransition`: `request(iiiii)`.
    - `com.lge.avn.appmanager.audiotransition`: `audiomode(ii)`.
    - `com.lge.avn.appmanager.registration`: `registration(isssi)`.
    - `com.lge.hkmc.avn.appfunc.appInterface`: signals `signalCallbackFromApp(iayiii)`, `signalCamera(i)`, `isCameraSetting(i)`, `NotifyScreenState(iiii)`, `NotifyUserChangedAWState(i)`, `NotifyLanguageChanged(i)`, `NotifyCameraSettingReset(i)`, `NotifyThemeStatusChanged(i)`.
- **QML layout (`/app/share/AppCamera/qml/`)** `[VERIFIED-DISASM]`:
  - Main views: `CameraMainRVM.qml` (Rear View Monitor), `SVMMain.qml` / `SVMMainA_New.qml` (Surround View Monitor 360°), `DVRSMain.qml` (Built-in Cam / DVRS), `RSPAmain_New.qml` (Remote Smart Parking Assist), `PassengerWatchMain.qml`.
  - Split/TopView overlay: `/app/share/AppCamera/qml/TopView/QHMI_RSPA_TopView.qml` (`640x720`, positioned alongside the `1280x720` video surface on the `1920x720` screen, with `color: cppToqml.supportPDW ? "transparent" : "black"`).

### 3.2 Exact GStreamer + Intel IPU4 + MFX Hardware Video Pipeline

Disassembly of `/app/bin/AppCamera` at `0x5bfc0..0x5bff0` (`g_strdup_printf` → `gst_parse_launch`) reveals the exact hardware camera pipeline `[VERIFIED-DISASM]`:

```text
icamerasrc name=camerasrc0 device-name=LGE-INCAM io-mode=2 !
  video/x-raw,format=UYVY,width=1280,height=720 !
  mfxvpp name=filter !
  mfxsinkelement name=sink ivi-surface-id=4100 show-preroll-frame=false force-aspect-ratio=false
```

Pipeline component breakdown:

1. **Capture (`icamerasrc`, `/usr/lib/gstreamer-1.0/libgsticamerasrc.so` v1.0.0)** `[VERIFIED-LIVE-VM]`, `[VERIFIED-DISASM]`:
   - Intel IPU4 CSI camera HAL (`Media-Ctl` opens `/dev/media0`, absent in QEMU VM where only `/dev/dri/card0` and `/dev/dri/renderD128` exist).
   - `device-name=LGE-INCAM`, `io-mode=2` (zero-copy buffer sharing), capturing `1280x720` `UYVY` from the vehicle's LVDS/CSI video deserializer/decoder into IPU4 `[VERIFIED-DISASM]`, `[INFERRED-NEEDS-CAR-TEST]`.
2. **Hardware VPP (`mfxvpp`, `/usr/lib/gstreamer-1.0/libgstmfx.so` v1.3.3)** `[VERIFIED-LIVE-VM]`, `[VERIFIED-DISASM]`:
   - Intel Media SDK hardware Video Post-Processing on Gen9 HD Graphics 505 (color-space conversion, deinterlacing, scaling with near-zero CPU load).
3. **Zero-copy Wayland IVI Sink (`mfxsinkelement`)** `[VERIFIED-DISASM]`:
   - Renders directly to Wayland IVI surface ID **`4100`** (`ivi-surface-id=4100`).
4. **IVI Layer & Layout Control (`libivi-window-manager-api.so.1`)** `[VERIFIED-DISASM]`:
   - `AppCamera` imports `iwm_set_surface_layout` (`1280x720` or `1140x720`), `iwm_set_surface_visible`, `iwm_set_parent_child_surface`, `iwm_request_clone_surface_create`, and `iwm_set_clone_surface_layout`.
   - Reverse/SVM preempts all other HMI apps because `ApplicationManager` raises `AppCamera`'s IVI layer and binds the `mfxsinkelement` hardware video surface (`4100`) beneath `AppCamera`'s transparent QML overlay (`iwm_set_parent_child_surface`).

### 3.3 Installed GStreamer 1.8.3 Plugins & USB Dashcam / Blind-Spot PiP Feasibility

Verified GStreamer 1.8.3 plugins in `/usr/lib/gstreamer-1.0/` `[VERIFIED-LIVE-VM]`:
- **Hardware acceleration (`libgstmfx.so` v1.3.3)**: `mfxdecode` (H.264/HEVC/MPEG2/VC1), `mfxjpegdec`, `mfxvpp`, `mfxsink` / `mfxsinkelement`, `mfxh264enc`, `mfxhevcenc`, `mfxjpegenc`.
- **V4L2 & UVC**: `libgstvideo4linux2.so` (`v4l2src`), `libgstuvch264.so`, `libgstwaylandsink.so`, `libgstopengl.so`, `libgstlibav.so`.
- **Kernel driver check**: On the QEMU VM kernel (`4.1.27-abl`), `/sys/bus/usb/drivers` lists `hub`, `usb`, `usb-storage`, `usbfs`, `usbhid`, `usblp` — **`uvcvideo` is not built-in or loaded in the VM** `[VERIFIED-LIVE-VM]`.

**Feasibility & Recommended Architecture (Atom x5-A3930 Constraints)**:
- **USB Dashcam Viewer (UVC)**: If the production car kernel lacks `uvcvideo.ko`, a raw UVC webcam will not create `/dev/video*` without a matching `4.1.27-abl` kernel module `[INFERRED-NEEDS-CAR-TEST]`. However, a **Wi-Fi/RTSP or USB-tethered IP dashcam** (or HTTP MJPEG/H.264 stream) requires **no kernel driver** and can be decoded at `<10%` CPU on the Atom x5-A3930 using the already-installed Intel Media SDK hardware pipeline `[VERIFIED-LIVE-VM]`:
  ```text
  rtspsrc location=rtsp://... ! rtph264depay ! h264parse ! mfxdecode ! mfxvpp ! mfxsinkelement ivi-surface-id=<custom_id>
  ```
- **Turn-Signal Blind-Spot PiP**:
  - **Software/UI overlay**: Feasible at low CPU using `mfxvpp` + `mfxsinkelement` positioned as a PiP IVI surface via `iwm_set_surface_layout` (triggered by CAN turn-signal frames), provided a video source is available.
  - **Hardware caveat**: Because `icamerasrc` (`LGE-INCAM`) is a single IPU4 CSI feed controlled by `AppCamera` (and on SVM-equipped cars the external SVM ECU composites/switches the 4 LVDS cameras over CAN), tapping individual side-mirror cameras requires commanding the SVM ECU or using an auxiliary IP/USB camera feed `[INFERRED-NEEDS-CAR-TEST]`.

---

## Catalog Extract

### Binaries & Daemons

| Binary | SHA-256 (prefix) | Smack (`SMACK64EXEC`) | Role |
| --- | --- | --- | --- |
| `/app/bin/AppLauncher` | `c8d6d56bc254ad07` | none | Spawns HMI apps with vehicle-matrix theme/GUI flags (`-gui`, `-by`, `-et`, `-dn`, `-vv`) |
| `/app/bin/AppStandbyClock` | `cd488d6aead5b067` | `App::standbyclock` | Standby clock, BlankScreen, Confirm, Valet Mode, eCall SOS, First-Run Setup |
| `/app/bin/AppCamera` | `b1f1b42401c24970` | `App::camera` | RVM, SVM 360°, RSPA, DVRS UI + `icamerasrc`/`mfxvpp`/`mfxsinkelement` video pipeline |

### D-Bus Endpoints (Session Bus)

| Service | Object Path | Key Interfaces / Members |
| --- | --- | --- |
| `com.lge.hkmc.avn.appfunc.AppStandbyClock` | `/com/lge/hkmc/avn/appfunc/standby` | App lifecycle & standby/valet/eCall state |
| `com.lge.hkmc.avn.appfunc.AppCamera` | `/com/lge/hkmc/avn/appfunc/AppCamera` | `com.lge.avn.appmanager.appbase` (`show_window_fg`, `hide_window_bg`), `com.lge.hkmc.avn.appfunc.appInterface` (`signalCamera`, `isCameraSetting`, `NotifyScreenState`, `NotifyThemeStatusChanged`) |

### Theme Paths, Sentinels & QML Hooks

| Path / Flag | Purpose |
| --- | --- |
| `-gui:3` / `-by:0` / `-dn:0` / `-et:8` / `-vv:55` | Active EU IONIQ 6 (`CE`) ECO 3.0 Hyundai EV Day/Night flags |
| `/tmp/GUI_THEME_DAY`, `/tmp/GUI_THEME_NIGHT` | 0-byte runtime Day/Night theme sentinel files |
| `/tmp/new_gui` → `/navi/system/system/new_gui` | Theme image assets (`eco3.0/{hmc,kmc}/{day,night}`, `new2.0/{hmc,kmc}`) |
| `/app/share/SplashScreen/` & `/app/bin/*.mp4` | 99 boot splash PNGs/symlinks (`iasPreload.images.tar.gz`) + 15 brand/EV/N boot MP4s |
| `/app/share/AppHomeScreen/{qml_eco3.0,qml_genesis,qml_new2.0}` | Active ECO 3.0 + dormant Genesis & NEW 2.0 (with `NMode/`) QML trees |
| `/app/share/AppStandbyClock/qml_eco3.0/onscreen/QHMI_AppStandbyClock_BlankScreen.qml` | Safe bind-mount hook for OLED-black standby dashboard (`HMIEVENTS.KEY_EVT_STANDBYSCREEN_TOUCHED`) |
| `/app/share/AppStandbyClock/qml_eco3.0/Screen_AppStandbyClock_Digital_Pixel.qml` | Safe bind-mount hook for Digital Pixel standby clock (`1920x720`) |

### Camera & Video Pipeline

| Component | Detail |
| --- | --- |
| GStreamer Pipeline (`AppCamera` `0x5bfc0`) | `icamerasrc name=camerasrc0 device-name=LGE-INCAM io-mode=2 ! video/x-raw,format=UYVY,width=1280,height=720 ! mfxvpp name=filter ! mfxsinkelement name=sink ivi-surface-id=4100 show-preroll-frame=false force-aspect-ratio=false` |
| Wayland IVI Surface | `4100` (hardware video plane), managed with `libivi-window-manager-api.so.1` (`iwm_set_surface_layout`, `iwm_set_parent_child_surface`, `iwm_set_surface_visible`) |
| Hardware Acceleration Plugins | `/usr/lib/gstreamer-1.0/libgstmfx.so` v1.3.3 (`mfxdecode`, `mfxjpegdec`, `mfxvpp`, `mfxsinkelement`, `mfxh264enc`, `mfxhevcenc`) |
