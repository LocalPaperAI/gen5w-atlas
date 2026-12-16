# QML Architecture & Safe Injection Points Catalog (`CE_E.EUR.S5W_L.001.001.260128`)

> **Target:** `CE_E.EUR.S5W_L.001.001.260128` (EU IONIQ 6, Gen5W\_L `1920x720`, Qt5 / `QtQuick 2.x`)
> **Tags:** `[VERIFIED-LIVE-VM]` (running QEMU bench: screenshots, `/proc`, `/tmp`, QML metadata) | `[VERIFIED-DISASM]` (ELF disassembly, strings, shipped QML/XML) | `[INFERRED-NEEDS-CAR-TEST]` (requires live-car validation)

---

## 1. Safe Overlay & Runtime Rules

1. **Qt5 Runtime:** Shipped QML targets Qt 5.4 / `QtQuick 2.x` (`import QtQuick 2.0`) under `QT_QPA_PLATFORM=wayland` and `QT_WAYLAND_SHELL_INTEGRATION=ivi` (`[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]`). Write clean-room components using stock `QtQuick 2.0` primitives only.
2. **Never Remount `/` RW:** `/` (`/dev/mmcblk0p3` `ext4`) is `ro` (`[VERIFIED-LIVE-VM]`). Keep persistent mod files in `/rw_data/<mod>/`, stage active overlays in `/tmp/overlays/<mod>/` or `/run/<mod>/`, and apply `mount --bind` + `mount -o remount,ro,bind` (`[VERIFIED-LIVE-VM]`). Rebooting without the startup script restores stock firmware.
3. **Mandatory Smack Floor Label (`_`):** Every bind-mounted QML file and local JSON feed **must** have `chmod 0644` and `/sbin/chsmack -a "_"` (`[VERIFIED-LIVE-VM]`); otherwise `App::home`, `App::setup`, `App::standbyclock`, `App::projection`, and `App::camera` fail `open()` with `EACCES` (`lsm=SMACK action=denied`) (`[VERIFIED-DISASM]`).
4. **Coexistence (`/proc/mounts`):** Check `/proc/mounts` first, never stack duplicate mounts from the same mod, read from the *currently visible* target file to preserve prior mods (`ioniqapp`, `luce`, `sinon`-related payloads), and apply marker-guarded (`// === BEGIN <mod> ===`) `Loader` patches; see [`../recipes/safe-qml-overlay.md`](../recipes/safe-qml-overlay.md) (`[VERIFIED-LIVE-VM]`).
5. **Boot-Attempt Self-Heal:** Increment `/rw_data/<mod>/boot_attempts` before mounting, reset to `0` after >30 s of healthy app uptime, and skip mounting if `boot_attempts >= 2` ([`../recipes/split-screen-widget.md`](../recipes/split-screen-widget.md)).
6. **Non-Blocking Data & Zero Verbatim OEM QML:** Never run synchronous `dbus-send` on the Qt Quick render thread. Use a Silvermont-compiled background collector ([`../recipes/cross-compile-atom.md`](../recipes/cross-compile-atom.md)) writing atomically (`write .tmp` -> `chsmack -a "_"` -> `chmod 0644` -> `mv -f`) to `/tmp/<mod>/state.json`, polled by QML `XMLHttpRequest` (`[VERIFIED-LIVE-VM]`). Never copy verbatim OEM QML or OEM assets.

---

## 2. Application QML Roots & Window Layering Summary

Weston (`ivi-shell.so`, `ias-backend.so`, `ivi-window-manager.so`, `ivi-controller.so`, `1920x720` HDMI1) assigns layers `1000` (base), `2000` (workspace bg), `3000` (workspace), `4000` (application), internal popup layer `4` (`set_popup_surface_layout()`), and separate statusbar/notification/OSD routes (`[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]`).

| Process / Binary | Smack | Active QML / Asset Root | Theme / Variant Subtrees | IVI Surface / Layer Role | Viewport Geometry | Doc | Tag |
|---|---|---|---|---|---|---|---|
| `/app/bin/AppHomeScreen` | `App::home` | `/app/share/AppHomeScreen/qml_eco3.0/` | Active `qml_eco3.0/` (`-gui:3`: `HomeScreen/`, `Climate/`, `PHEV/{ev,hev,phev}`, `RearSeatFeatures/`, `component/`, `popup/`); dormant `qml_genesis/` (`-gui:2`), `qml_new2.0/` (`-gui:1`, incl. `NMode/`) | Application layer (`4000`) | `1920x720`; grid tiles `(12,102) 618x603`, `(642,102) 627x405`, `(1281,102) 627x405` | [03](../subsystems/03-ev-telemetry-tms.md), [04](../subsystems/04-compositor-widgets-osd.md), [08](../subsystems/08-themes-standby-camera.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `AssistantWindow` (in `AppHomeScreen` PID) | `App::home` | `/app/share/AssistantWindow/qml/` | `main.qml` -> `Screen_AppAW.qml` or `Screen_AppAW4G.qml` | Split-screen side pane alongside `1280x720` app/projection | Local `x=0, w=640`; `y=0, h=720` (full) or `y=90, h=630` (statusbar); global `x=1280..1919` | [04](../subsystems/04-compositor-widgets-osd.md), [`../recipes/split-screen-widget.md`](../recipes/split-screen-widget.md) | `[VERIFIED-LIVE-VM]` `[INFERRED-NEEDS-CAR-TEST]` |
| `/app/bin/AppOSDManager` | `_` | `/app/share/AppOSDManager/qml_eco3.0/` | `mainOSD.qml`; `/app/share/AppOSDManager/systemOSD/systemOSD.xml` | Dedicated OSD layout (`set_osd_surface_layout()`); overlays Home Screen | `1920`-wide translucent top banner | [04](../subsystems/04-compositor-widgets-osd.md), [`../recipes/native-osd-toast.md`](../recipes/native-osd-toast.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `NotificationManager` | `_` | — | — | IVI surface `1030` (not a generic widget host) | System notification surface | [04](../subsystems/04-compositor-widgets-osd.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `SystemPopup` / `Statusbar` | — | `/app/share/SystemPopup/qml_eco3.0/`; `/app/share/Statusbar/qml_eco3.0/` | `popup/noti_popup.xml`, `PopupGenerator.qml`, `mainNoti.qml`; `libStatusbar.so` | Popup layer `4` (modal); separate statusbar-OSD route | Statusbar `90` px height | [04](../subsystems/04-compositor-widgets-osd.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `/app/bin/AppSetup` | `App::setup` | `/app/share/AppSetup/qml_eco3.0/` | `qml_eco3.0/` (`usm/`, `button/`, `usm/light/soundmoodlamp/`); `qml_genesis/` (`usm/E_ASD/`) | Application layer (`4000`) | `1920x720` | [02](../subsystems/02-micom-can-usm.md), [06](../subsystems/06-hwkeys-voice-shaders.md), [07](../subsystems/07-audio-dsp-easd.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `/app/bin/AppStandbyClock` | `App::standbyclock` | `/app/share/AppStandbyClock/qml_eco3.0/` | Active `qml_eco3.0/` (`Screen_AppStandbyClock_Digital_Pixel.qml`); dormant `qml_genesis/`, `new_qml/` | Raised on Power/Screen-Off, Standby, Confirm, Valet, eCall SOS | `1920x720` (`loader_4` statusbar `h=90, z=2`) | [08](../subsystems/08-themes-standby-camera.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `/app/bin/AppProjection` | `App::projection` | `/app/share/AppProjection/qml/` | `main.qml` + localization | IVI surface `2110` + CarPlay `mfxsink` `ivi-surface-id=4010` | `1920x720` full or `1280x720` + `640x720` side at `x=1280` | [05](../subsystems/05-projection-carplay-aa.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `/app/bin/AppCamera` | `App::camera` | `/app/share/AppCamera/qml/` | `CameraMainRVM.qml`, `SVMMain{,A_New}.qml`, `DVRSMain.qml`, `RSPAmain_New.qml`, `TopView/QHMI_RSPA_TopView.qml` | High-priority layer: `mfxsinkelement` `ivi-surface-id=4100` beneath QML overlay | `1280x720` (or `1140x720`) video + `640x720` `TopView` | [08](../subsystems/08-themes-standby-camera.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `/app/bin/AppEngineerMode` | — | `/app/share/AppEngineerMode/qml/` | `Variant/` (`141` files), `AppEngineerMode_System_Sound*.qml` | Diagnostic surface | `1920x720` | [02](../subsystems/02-micom-can-usm.md), [07](../subsystems/07-audio-dsp-easd.md) | `[VERIFIED-DISASM]` |
| `/app/bin/kcei/target_exe` | `App::vh` | `/app/bin/kcei/` (GLStudio, **not QML**) | `motion_type.cfg` + `{amoeba,eco,galaxy,galaxy_haze,blur,genesis}.glsl` | Standalone Wayland/IVI GLES2 surface (`ivi_surface_interface`) | `motion_type.cfg` `1600 300 1.0` | [06](../subsystems/06-hwkeys-voice-shaders.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `AppNavi` / `AppAutoKey` | — | — | — | `AppNavi`: IVI `3000`/`3001`; `AppAutoKey`: IVI `11000` (Qt Widgets; no `/app/share/AppAutoKey`) | — | [04](../subsystems/04-compositor-widgets-osd.md), [06](../subsystems/06-hwkeys-voice-shaders.md) | `[VERIFIED-DISASM]` |

---

## 3. High-Value Non-Destructive Injection Hooks

### 3.1 Home Screen Tiles & Split-Screen `AssistantWindow` ([04](../subsystems/04-compositor-widgets-osd.md), [`../recipes/split-screen-widget.md`](../recipes/split-screen-widget.md))

| Target QML Path / Hook | Mechanism & Geometry | Safe Overlay Pattern | Tag |
|---|---|---|---|
| `/app/share/AssistantWindow/qml/main.qml` | Loads `Screen_AppAW.qml` (or `Screen_AppAW4G.qml` via `AWModel.memCarSize`) + OSD loaders | Hook the selected `Screen_AppAW*.qml` rather than `main.qml` | `[VERIFIED-LIVE-VM]` |
| `/app/share/AssistantWindow/qml/Screen_AppAW.qml` (`Screen_AppAW4G.qml`) | `640`-px `QHMI_RingList` (`640x720` at `y=0` full; `640x630` at `y=90` statusbar); pointer/flick/touch via `AWQML_Controller.qmlSendEvent(...)` | Insert marker-guarded `Loader` (`z: 50`, `anchors.fill: parent`, `active: typeof AWModel !== "undefined" ? AWModel.isSSShow : true`) before root `}` -> `file:///tmp/overlays/<mod>/CustomSplitCard.qml` | `[VERIFIED-LIVE-VM]` `[INFERRED-NEEDS-CAR-TEST]` |
| `/app/share/AppHomeScreen/qml_eco3.0/HomeScreen/Screen_HomeScreen_Widget.qml` -> `QWidgetItem.qml` | `Loader` tiles: `naviWidget[0]` `(12,102) 618x603`; `listWidget[0]` `(642,102) 627x405`; `listWidget[1]` `(1281,102) 627x405`; built-in `/app/plugins/RadioWidget` (`RadioPlugin`) | Separate tree from `AssistantWindow`; extend via `QWidgetItem.qml` or `AppHomeModel` tile slots | `[VERIFIED-LIVE-VM]` |

### 3.2 Global OSD Overlays & `AppOSDManager` ([04](../subsystems/04-compositor-widgets-osd.md), [`../recipes/native-osd-toast.md`](../recipes/native-osd-toast.md))

| Target Path / Endpoint | Mechanism & Behavior | Safe Usage / Overlay Pattern | Tag |
|---|---|---|---|
| `com.lge.hkmc.avn.appfunc.AppOSDManager` (`/com/lge/hkmc/avn/appfunc/AppOSDManager`, `...appInterface`) | Session `NotifySystemOSDRequest(i appId, i index, i plane, i show)` (+ 5-arg `priority`); tested live `(0,300,0,1)` -> full-width translucent top banner (~5–6 s) | **Preferred:** trigger `systemOSD.xml` indices with >=3–5 s cooldown; never send `@OSD:` text to raw `NotifyOSDRequest(ay)` | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `/app/share/AppOSDManager/qml_eco3.0/mainOSD.qml` & `/app/share/AppOSDManager/systemOSD/systemOSD.xml` | `systemOSD.xml` maps integer `index` -> string key & timeout (`300` -> `STR_VM_OSD_FEATUREUNAVAILABLE`, `timeout=50`) | Bind-mount `mainOSD.qml`/`systemOSD.xml` for custom text; test over active CarPlay/AA (`[INFERRED-NEEDS-CAR-TEST]`) | `[VERIFIED-LIVE-VM]` `[INFERRED-NEEDS-CAR-TEST]` |
| `/app/share/SystemPopup/qml_eco3.0/` (`PopupGenerator.qml`, `mainNoti.qml`, `popup/noti_popup.xml`) | Modal dialogs on IVI popup layer `4` | **Avoid for toasts:** steals touch focus & requires dismissal | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `/app/share/Statusbar/qml_eco3.0/` | Top `90` px statusbar (`libStatusbar.so`: `AppStatusbarEngine::request`, `askCurrentFrontApp`) | Reference layout only | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |

### 3.3 EV Telemetry & Eco 3.0 Screens ([03](../subsystems/03-ev-telemetry-tms.md))

| Target QML Path (`/app/share/AppHomeScreen/qml_eco3.0/PHEV/...`) | UI Role & Notes | Tag |
|---|---|---|
| `ev/Screen_EV_Main.qml`, `Screen_EV_EnergyInformation_Main.qml`, `Screen_EV_EnergyInfo_Eco3.qml`, `Screen_EV_EcoDriving_Eco3.qml` | EV hub, Eco 3.0 energy breakdown & eco-driving pages (categories may be app-aggregated) | `[VERIFIED-LIVE-VM]` |
| `ev/Screen_EV_Setting_Main.qml`, `Screen_EV_Scheduling_Main.qml`, `Screen_EV_DischargingVtoG_Main.qml` | EV settings, scheduling, V2G/V2L & solar-roof pages (keep passive; do not mutate writable controls) | `[VERIFIED-LIVE-VM]` |
| `components/common/ev/QEVBatteryEco3_Progress.qml`, `QEVChargingLimitEco3.qml`, `QEVVehicletoLoadLimitEco3.qml`, `QEvV2GTargetSoc.qml` | Reusable SOC, charge-limit, V2L & V2G widgets | `[VERIFIED-LIVE-VM]` |
| `components/common/ev/QEVEnergyInfoBarPerEco3.qml`, `QEVEnergyInfoVehicle2BarPerEco3.qml`, `QEVEnergyInfoChargingEco3.qml`, `QEVEco3Item_consumption.qml` | Eco 3.0 energy bar & consumption items | `[VERIFIED-LIVE-VM]` |
| `components/subcomponent/ev/Setting/QHMI_EV_Setting_{BatteryConditionMode,Wintermode,Charging_limitEco3,Popup_V2G_Setting}.qml` | Preconditioning, winter mode, charge-limit & V2G setting subcomponents | `[VERIFIED-LIVE-VM]` |

### 3.4 USM, Vehicle Settings, e-ASD & Custom Buttons ([02](../subsystems/02-micom-can-usm.md), [06](../subsystems/06-hwkeys-voice-shaders.md), [07](../subsystems/07-audio-dsp-easd.md))

| Target QML Path | UI Role & Notes | Tag |
|---|---|---|
| `/app/share/AppSetup/qml_eco3.0/usm/...` & `usm/light/soundmoodlamp/...` (`10` modules) | Main USM & SoundMoodLamp screens (`modelUsm`, `modelSML` -> 1000 ms buffer + 120 ms retry -> Micom `/Can`) | `[VERIFIED-DISASM]` |
| `/app/share/AppSetup/qml_eco3.0/button/Q_AppSettingCustomCustomKey.qml`, `Q_AppSettingCustomSWRC.qml` | Custom ☆ (`E_CUSTOM_KEY_*`) & SWRC custom (`E_CUSTOM_SWRC_KEY_*`) assignment UIs | `[VERIFIED-DISASM]` |
| `/app/share/AppSetup/qml_eco3.0/usm/...` (`Q_AppSettingUsmActiveSoundDesign.qml`, `Q_AppSettingUsmEcoVessSound.qml`) & `/app/share/AppSetup/qml_genesis/usm/E_ASD/Q_AppSettingUsmEASDAdvancedSettings.qml` | e-ASD (`usmDMActiveSoundDesign`, `usmASDActiveNoiseControl`), VESS (`usmEcoVessSound`), and dormant Genesis e-ASD (`usmEASD*`) | `[VERIFIED-DISASM]` |
| `/app/share/AppEngineerMode/qml/Variant/` (`141` files) & `AppEngineerMode_System_Sound*.qml` | Variant flags (`...Country.qml`, `...Vehicle_ce_ev.qml`, `...LeftList.qml`, `Variant_Rhd_lhd_View.qml`, `Variant_LCD.qml`) & sound gain UI | `[VERIFIED-DISASM]` |

### 3.5 Projection (`AppProjection`), Voice (`kcei`) & Standby/Camera Overlays ([05](../subsystems/05-projection-carplay-aa.md), [06](../subsystems/06-hwkeys-voice-shaders.md), [08](../subsystems/08-themes-standby-camera.md))

| Target Path | Mechanism, Geometry & Critical Invariants | Tag |
|---|---|---|
| `/app/share/AppProjection/qml/main.qml` | `1920x720` canvas (`DEVICE_WIDTH`×`DEVICE_HEIGHT`); `640` px side region at `x=1280` (loader `x=1280` or `x=1920`); `MouseArea` `EngineListenerMain.onClicked(x,y,phase)` & 5-point `MultiPointTouchArea` (IDs `0,1` via `onTouched(id,x,y,phase)`) | `[VERIFIED-DISASM]` |
| `/app/bin/kcei/motion_type.cfg` & `{amoeba,eco,galaxy,galaxy_haze,blur,genesis}.glsl` | GLES2 orb config (`galaxy`, `vr_list_bg_r.png`, `255`, `1600 300 1.0`, `Galaxy*`/`AmoebaVariant`/`BackgroundColor`) & uniforms (`iTime`, `modulateColor`, `hazeOpacity`, `inputs[10]`, `weights[10]`, `offsets/factors/magnitudes/heights[6]`, `orbSize`, `orbRotation`, `animationState`, `drawState`) | `[VERIFIED-DISASM]` |
| `/app/share/AppStandbyClock/qml_eco3.0/main.qml` | `1920x720`; `loader_1`/`loader_2` (`Digital_Pixel`, `Digital`, `Analog`, `Logo`, `Confirm`, `ValetMode`), `loader_4` (`h=90, z=2`), `ons_Creator` | `[VERIFIED-DISASM]` |
| `/app/share/AppStandbyClock/qml_eco3.0/onscreen/QHMI_AppStandbyClock_BlankScreen.qml` & `Screen_AppStandbyClock_Digital_Pixel.qml` | **OLED-black (`#000000`) DC fast-charge dashboard hook.** MUST keep `MouseArea { enabled: AppStandbyClockModel.enableTouch; onClicked: QML_Handler.qmlSendEvtKey(HMIEVENTS.KEY_EVT_STANDBYSCREEN_TOUCHED) }`; `AppCamera` (IVI `4100`) preempts independently | `[VERIFIED-DISASM]` `[VERIFIED-LIVE-VM]` |
| `/app/share/AppCamera/qml/` (`{CameraMainRVM,SVMMain,SVMMainA_New,DVRSMain,RSPAmain_New,PassengerWatchMain}.qml`, `TopView/QHMI_RSPA_TopView.qml`) | QML overlays above `icamerasrc` -> `mfxvpp` -> `mfxsinkelement` (`ivi-surface-id=4100`); `TopView` is `640x720` (`color: cppToqml.supportPDW ? "transparent" : "black"`) | `[VERIFIED-DISASM]` |
| `/tmp/GUI_THEME_{DAY,NIGHT}`, `/tmp/new_gui`, `/app/share/SplashScreen/` (`99` PNGs), `/app/bin/*.mp4` (`15` MP4s) | 0-byte Day/Night sentinels; `/tmp/new_gui` -> `/navi/system/system/new_gui` (`eco3.0/{hmc,kmc}/{day,night}`, `new2.0/{hmc,kmc}`); `iasPreload.images.tar.gz` & brand/EV/N boot MP4s | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |

---

## 4. Registered QML Context Properties, Models & Imports Inventory

> Always guard external QML references with `typeof <name> !== "undefined"`. `AppSetup` entries are from C++ registration disassembly (`[VERIFIED-DISASM]`); `AppHomeScreen` / `AssistantWindow` identifiers are from shipped QML expressions (`[VERIFIED-LIVE-VM]`), so their exact `Q_PROPERTY`/`NOTIFY` contracts require live verification (`[INFERRED-NEEDS-CAR-TEST]`).

| Model / Context Property / Import | Scope | Verified Members, Slots, Signals & Enums | Caveats | Tag |
|---|---|---|---|---|
| `modelUsm` (`AppSetting_ModelUsm`) | `AppSetup` | `setUsm*` (`setUsmLightAmbientLightCheckbox`, `setUsmLightIndoorMoodBrightness`, `setUsmLightsCustomColorUpper/Bottom`, `setUsmCluster*`, `setUsmDA*`, `setUsmEco*`, `setUsmEASD*`, `setUsmDMActiveSoundDesign`, `setUsmASDActiveNoiseControl`, `setUsmEcoVessSound`, etc.); slots `slot_DATC_*`, `slotC_*SeatHeat*`, `slotClu_Usm_WelcomeSound`, `slotH3rd_*` | `1` of `25` `QObject*` context props; writes Micom `/Can` | `[VERIFIED-DISASM]` |
| `modelSML` (`Appsetting_ModelSoundMoodLamp`) | `AppSetup` | `setMlGlowOnlyColorIdx`, `setMoodLamp*`, `setDisableSoundMood`, `slot_SML_*` | `1` of `25` `QObject*` context props | `[VERIFIED-DISASM]` |
| Other `AppSetup` context props (`25` `QObject*` + `2` `QVariant` total) | `AppSetup` | Named `QObject*` in [02](../subsystems/02-micom-can-usm.md): `modelGeneral`, `modelCustom`, `AppSettingModel`, `AppSettingEngine`, `SetupThemeHelper`, `AppSettingSoundModel`, `modelProfile`, `modelTheme`, `modelSound`, `QMLController`, `StringModel`, `defineModel`, `ConstantModel`, `listMyEngineSoundModel`, `ListSearchingMenuModel`, `Listwifi`, `AWComponent`, `STComponent`, `QML_Handler`, `screenNext`; `2` `QVariant`: `DEVICE_WIDTH`, `DEVICE_HEIGHT` | `22` of `25` `QObject*` names listed in [02](../subsystems/02-micom-can-usm.md); button QML uses `AppSetting_Enum.E_CUSTOM_{KEY,SWRC_KEY}_*` | `[VERIFIED-DISASM]` |
| `AWModel`, `AWDefinesModel`, `AWQML_Controller`, `CARD_HMIEVENTS_AW`, `CARD_ENUMS_AW` | `AssistantWindow` | `AWModel.isSSShow`, `fullMode`, `showOSD`, `memCarSize`, transparency state; `AWQML_Controller.qmlSendEvent(...)` | Guard `AWModel` in injected `Loader` | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `AppHomeModel` | `AppHomeScreen` | `naviWidget[0].sourceInput`, `listWidget[0/1].sourceInput`, `ignStatus`, `vehicleBodyType`, screen/nav state | Exact C++ `Q_PROPERTY` contract unverified | `[VERIFIED-LIVE-VM]` `[INFERRED-NEEDS-CAR-TEST]` |
| `AppPHEVModel` | `AppHomeScreen` (`PHEV/ev/`) | `batLevel`, `display_Batlevel`, `display_DTE`, `DTE`, `rangeUnit`, `batteryConditionMode`, `heatBatteryPercent`, `pwrInstantBattery`, `pwrInstantHeat`, `pwrInstantDrivingKw`, `pwrInstantEclectric`, `consumptionPower`, `supportV2L`, `supportV2G`, `powerInUseV2L`, `dischargingLevel`, `V2LDischargeTime`, `V2GState`, `chargingMode`, `chargingSettingCurrentIndex`, `evSettingChargingCurrentModel`, `settingTargetSOCCondition` | QML-referenced identifiers; units & `AssistantWindow` availability unverified | `[VERIFIED-LIVE-VM]` `[INFERRED-NEEDS-CAR-TEST]` |
| `ElectricityUseWidgetModelAW`, `ElectricityUseWidgetScreenManagerModel` | `AppHomeScreen` | `batCarePercent`, `batteryPwrInstant`, `climatePercent`, `consumptionPwr`, `drivingPercent`, `drivingPwrInstant`, `electricPercent`, `electricPwrInstant`, `heatPwrInstant` | QML-referenced identifiers; source CAN IDs & units unverified | `[VERIFIED-LIVE-VM]` `[INFERRED-NEEDS-CAR-TEST]` |
| `AppHomeScreen` imports & helpers | `AppHomeScreen` | Imports: `APPENUMS 1.0`, `AppHome_Enum 1.0`, `ElectricityUseWidgetEnums 1.0`, `HMIEVENTS 1.0`, `QtQuick 2.0`; objects: `AppSettingModel`, `ConstantModel`, `defineModel`, `QML_Handler` | Standard QML imports | `[VERIFIED-LIVE-VM]` |
| `AppStandbyClockEngine`, `AppStandbyClockModel`, `ConstantModel`, `ImagesModel`, `QML_Handler`, `DEVICE_{WIDTH,HEIGHT}` | `AppStandbyClock` | `AppStandbyClockModel.wideScreen`, `showStatusbar`, `enableTouch`, `getLastState()` (`=== 4` Power-Off); `QML_Handler.qmlSendEvtKey(HMIEVENTS.KEY_EVT_STANDBYSCREEN_TOUCHED)`; imports `QtQuick 2.0`, `HMIEVENTS 1.0`, `APPENUMS 1.0` | Verified in `main.qml` & `BlankScreen.qml` | `[VERIFIED-DISASM]` |
| `cppToqml` (`AppCamera`), `EngineListenerMain` (`AppProjection`), `variant` (`AppEngineerMode`) | `AppCamera` / `AppProjection` / `AppEngineerMode` | `cppToqml.dayNightSuffix` (`"#GUI_NIGHT"`), `isECO`, `supportPDW`; `EngineListenerMain.onClicked`/`onTouched`; `variant.RHD`, `nLCD_type`, `NSPORTSType`, `pCode`, `nProduct_No` | Verified in QML/disassembly | `[VERIFIED-DISASM]` |

---

## 5. Cross-References

- [`binaries-and-daemons.md`](binaries-and-daemons.md) — Binaries, Smack labels, D-Bus owners, and shared libraries.
- [`dbus-interfaces.yaml`](dbus-interfaces.yaml) — Full D-Bus endpoints (`AppOSDManager`, `ApplicationManager`, `AppHomeScreen`, `AppCamera`).
- [`../recipes/safe-qml-overlay.md`](../recipes/safe-qml-overlay.md) — Reusable `apply-qml-overlay.sh` (`chsmack -a "_"` + `mount --bind`).
- [`../recipes/split-screen-widget.md`](../recipes/split-screen-widget.md) — Complete `AssistantWindow` 640px widget + self-heal watchdog + tmpfs JSON feed.
- [`../recipes/native-osd-toast.md`](../recipes/native-osd-toast.md) — Rate-limited `AppOSDManager` top-banner helper.
