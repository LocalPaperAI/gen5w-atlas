# Binaries, Daemons & Shared Libraries Catalog (`CE_E.EUR.S5W_L.001.001.260128`)

> **Target:** `CE_E.EUR.S5W_L.001.001.260128` (EU IONIQ 6, Gen5W\_L Linux `x86_64`)
> **Tags:** `[VERIFIED-LIVE-VM]` (QEMU bench: `/proc`, live D-Bus, MCU/CAN logs) | `[VERIFIED-DISASM]` (ELF disassembly, `.rodata`/strings, systemd units, rootfs) | `[INFERRED-NEEDS-CAR-TEST]` (requires live-car validation)

---

## 1. Execution Constraints, Smack MAC & Supervision Split

### 1.1 ABI & Hardware Constraints

| Constraint | Value | Rule for Agents | Tag |
|---|---|---|---|
| **CPU / GPU** | Intel Atom x5-A3930 @ 1.30 GHz (2C/2T, **Silvermont**), Gen9 HD 505 | **SSE4.2 + AES-NI ONLY. NO AVX, AVX2, FMA, BMI1/BMI2** (`SIGILL` on car). | `[VERIFIED-LIVE-VM]` |
| **Userspace** | Yocto Linux, kernel `4.1.27-abl` (VM), `glibc 2.25` (`/lib/libc-2.25.so`) | Build with `-march=silvermont -mno-avx -mno-avx2 -mno-fma -mno-bmi -mno-bmi2` (`GLIBC <= 2.25`) or static `musl`; see [`../recipes/cross-compile-atom.md`](../recipes/cross-compile-atom.md). | `[VERIFIED-LIVE-VM]` |
| **Storage / RAM** | ~1.8 GB RAM; `/` (`/dev/mmcblk0p3` `ext4`) `ro`; `/rw_data` (~278 MB free); `/media/usb` (`noexec`) | Never remount `/` RW. Put small binaries in `/rw_data/<mod>/bin/`, staging in `/tmp/` or `/run/<mod>/`. | `[VERIFIED-LIVE-VM]` |
| **App Env** | `QT_QPA_PLATFORM=wayland`, `QT_WAYLAND_SHELL_INTEGRATION=ivi`, `LD_LIBRARY_PATH=/app/lib:/navi/navi/Lib`, `LD_PRELOAD=/usr/lib/libEGL.so.1`, `QV4_MM_MAX_CHUNK_SIZE=16384` | Set by `/app/bin/AppLauncher.sh` (`XDG_RUNTIME_DIR=/var/run/user/root`). Session D-Bus clients must source `/tmp/session_appmgr.env` or read `/tmp/session_appmgr`. | `[VERIFIED-DISASM]` `[VERIFIED-LIVE-VM]` |

### 1.2 Smack MAC Overview

Smack is enforcing. OEM binaries carry `App::*` `SMACK64EXEC` labels governed by `/etc/smack/accesses.d/` (`[VERIFIED-DISASM]`):
- **Floor (`_`):** `/etc/smack/accesses.d/floor` grants `_` enumerated `rwx---` access to individual `App::*` labels; `/etc/smack_setup.sh` labels `/rw_data` and `/media/usb` as `_` with transmute (`[VERIFIED-DISASM]`). Any bind-mounted file or helper binary/script **must** carry `/sbin/chsmack -a "_"` (`[VERIFIED-LIVE-VM]`).
- **Domain Isolation:** `App::home` accesses selected `App::*` + `Data::commonphev`; `App::micommanager` accesses `System::micominterface`; `App::projection` accesses `System::iap20` + `System::i2c-1`; `App::setup` accesses USM/common data (`[VERIFIED-DISASM]`). Never edit `/etc/smack/accesses.d/` or relabel OEM daemons.

### 1.3 Supervision Split (`esinit` / `systemd` vs `AppLauncher` / `ApplicationManager`)

1. **`esinit` -> Weston + `systemd`:** `/lib/systemd/esinit` mounts `/proc`, `/sys`, `/run`, `/tmp`, polls MICOM SPI (10×300 ms), prepares `/run/wayland` & `/run/user/root`, spawns `/usr/bin/weston --tty=1` asynchronously (not a systemd unit), and hands off to `systemd` (`multi-user.target.wants`) (`[VERIFIED-DISASM]`).
2. **`systemd` Core Units:** `dbus.service` (`/run/dbus/system_bus_socket`), `dlt.service`, `dbus-com.lge.car.micom.service`, `pas-daemon.service`, `usb-automount.service`, `Dbuslaunch.service` (`/app/bin/Dbuslaunch.sh` -> `/tmp/session_appmgr{,.env}`), `AudioManager.service`, `carplay_iAP2.service`, `carplay_mdnsd.service`, `MediaBrowser.service`, `TimeManager.service`, `alsa-dev.service`, `alsa-state.service`, `ApplicationLauncher.service` (`[VERIFIED-DISASM]`).
3. **`AppLauncher` & `ApplicationManager`:** `ApplicationLauncher.service` (`Type=oneshot`, `RemainAfterExit=true`) runs `AppLauncher.sh` -> `/app/bin/AppLauncher 3`, which reads `/rw_data/applaunch-config.json` and `/app/bin/CarOption.csv` (`[VERIFIED-DISASM]`), serves `com.lge.avn.applauncher` (`/Request`: `launch`, `terminate`, `appkill`; `/Inform`: `launched`, `preloadcomplete`, `appterminate`), and spawns `ApplicationManager` + HMI apps with vehicle-matrix flags (`[VERIFIED-LIVE-VM]`). `ApplicationManager` (`com.lge.hyundai.avn.appmanager`) brokers IVI surfaces, focus, AV mode, and HW keys (`[VERIFIED-DISASM]`).

#### `AppLauncher` Vehicle-Matrix CLI Vector (Live EU IONIQ 6 `CE_E`)

| Flag | Live Value | Decoded Meaning (`[VERIFIED-DISASM]` / `[VERIFIED-LIVE-VM]`) |
|---|---|---|
| `-gui:<N>` | `3` | GUI type: `1` = NEW GUI 2.0 (`qml_new2.0`/`new_qml`), `2` = GENESIS (`qml_genesis`), `3` = ECO 3.0 (`qml_eco3.0`) |
| `-by:<N>` | `0` | Buyer: `0` = Hyundai (`HMC`), `1` = Kia (`KMC`) |
| `-et:<N>` | `8` | Powertrain (`ECO ARG`): `0` = ICE, `8` = EV, `16` = PHEV, `24` = HEV |
| `-dn:<N>` | `0` | Day/Night: `0` = Day/Night, `2` = Night Only, `100` = NONE (Genesis) |
| `-vv:<N>` / `-pvv:0x..` | `55` / `0x37` | Vehicle code: `0x37`=`CE` (IONIQ 6), `0x26`=`NE` (IONIQ 5), `0x1D`=`CV` (EV6), `0x20`=`IK PE` |
| `-cv:<N>` / `-vc:<N>` | `5` / `65` | Country (`5`=EUR); variation ASCII (`65`=`'A'`, `66`=`'B'`, `67`=`'C'`) |
| `-nm:<N>` / `-pf:<N>` / `-ke:<str>` | `0` / `0` / `new` | N-Mode (`1`/`2` enables N-Mode QML); Kia emblem (`old`/`new`/`na`) |
| `-pitch:<WxH>` | `0.1521x0.1521` | Display pixel-pitch tuple |
| Remaining flags | `-sv:6259 -dt:4 -l:3 -ck:0 -pp:3 -usm:1 -pt:128 -pi:3 -cbp:1 -asvr:0 -sc:1 -kt:0 -p2s2:1 -os:1 -osr:9 -un:1 -er:0 -is:1 -isa:0 -isrcv:0 -evm:0 -mp:1 -cnt:1` | `-l:3` = language selector; remaining generated config fields (`AppLauncher`) |

---

## 2. Core System & Platform Daemons

> **Note:** Linux `TASK_COMM_LEN` truncates `owner_binary` to 15 chars in [`dbus-interfaces.yaml`](dbus-interfaces.yaml) (e.g., `micommanager_us`, `ApplicationMana`, `NotificationMan`, `UserProfileMana`, `lightmediascann`, `thumbnail_extra`).

| Binary / Script | Unit / Supervisor | Smack | Owned D-Bus Services (`[Sys]` / `[Sess]`) | Primary Role & IPC Notes | Doc | Tag |
|---|---|---|---|---|---|---|
| `/lib/systemd/esinit` | Early `init` | — | — | Mounts `/proc,/sys,/run,/tmp`; MICOM SPI poll; launches `weston`; starts `systemd` | [01](../subsystems/01-boot-and-runtime.md) | `[VERIFIED-DISASM]` |
| `/usr/bin/weston` | `esinit` (`--tty=1`) | `_` | — | Wayland/IVI compositor (`ivi-shell.so`, `ias-backend.so`, `ivi-window-manager.so`, `ivi-controller.so`); HDMI1 `1920x720`; layers `1000..4000` | [04](../subsystems/04-compositor-widgets-osd.md) | `[VERIFIED-LIVE-VM]` |
| `dbus-daemon` (system) | `dbus.service` | sys | `[Sys]` `org.freedesktop.DBus` | System bus at `/run/dbus/system_bus_socket` | [01](../subsystems/01-boot-and-runtime.md) | `[VERIFIED-DISASM]` |
| `/app/bin/Dbuslaunch.sh` | `Dbuslaunch.service` | sys | `[Sess]` session bus | Starts `dbus-daemon --session`; writes `/tmp/session_appmgr` & `/tmp/session_appmgr.env` | [01](../subsystems/01-boot-and-runtime.md) | `[VERIFIED-DISASM]` |
| `/app/bin/micommanager_userspace` (`542,856` B, SHA-256 `e5f040ffc41cc980...`) | `dbus-com.lge.car.micom.service` | `App::micommanager` | `[Sys]` `com.lge.car.micom` (`/Can`, `/Eng`, `/Hdr`, `/Ihu`, `/Radio`, `/Tmc`, `/Tmu`, `/com/lge/car/micom`) | `/dev/ttyS1` (`115200 8N1`, `0xAA` XOR UART) MCU bridge. Dual gate: `com.lge.car.micom.conf` (`user="root"`) + `/proc/<pid>/exe` allowlist (~33 OEM bins) on `/Can` & `/Ihu` | [02](../subsystems/02-micom-can-usm.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `/usr/bin/AudioManager` | `AudioManager.service` | `_` | `[Sys]` `org.genivi.audiomanager` (`/org/genivi/audiomanager/commandinterface`) | GENIVI audio routing/arbitration (48 main / 58 mixing / 16 sink records) | [07](../subsystems/07-audio-dsp-easd.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `/usr/bin/pers_admin_svc` | `pas-daemon.service` | `_` | `[Sys]` `org.genivi.persistence.admin`, `...admin_svc` (`/org/genivi/persistence/admin`) | GENIVI Persistence Admin (settings/last-memory for `AppSetup`, `AppVH`, `BluetoothHMI`; not audio) | [01](../subsystems/01-boot-and-runtime.md), [07](../subsystems/07-audio-dsp-easd.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `usb-automount` | `usb-automount.service` | `App::usbautomount` | `[Sys]` `com.lge.car.automount` | USB automounter (`/media/usb`, `noexec`); required before `carplay_iAP2.service` | [01](../subsystems/01-boot-and-runtime.md) | `[VERIFIED-LIVE-VM]` |
| `credmand` | `systemd` | `App::crypto` | `[Sys]` `com.lge.car.credman` (`/com/lge/car/credman`) | Credential manager (`AgentManager1`, `ServiceManager1`) | `dbus-interfaces.yaml` | `[VERIFIED-LIVE-VM]` |
| `CryptoService` | system/session | `App::crypto` | `[Sess]` `com.lge.security.crypto.CryptoInterface` (`/CryptoService`) | Crypto IPC service (on Micom `/proc/<pid>/exe` allowlist) | [02](../subsystems/02-micom-can-usm.md) | `[VERIFIED-LIVE-VM]` |
| `connmand` | `systemd` | `App::connman` | `[Sys]` `net.connman` (`/`) | ConnMan network manager (`can0` excluded in daemon args) | [03](../subsystems/03-ev-telemetry-tms.md) | `[VERIFIED-LIVE-VM]` |
| `/app/bin/AppLauncher` (`sha256: c8d6d56bc254ad07...`) | `ApplicationLauncher.service` | `_` | `[Sess]` `com.lge.avn.applauncher` (`/Inform`, `/Request`) | Spawns `ApplicationManager` + HMI apps with vehicle-matrix flags | [01](../subsystems/01-boot-and-runtime.md), [08](../subsystems/08-themes-standby-camera.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `/app/bin/ApplicationManager` | `AppLauncher 3` | `App::manager` | `[Sess]` `com.lge.hyundai.avn.appmanager` (`/Information`, `/registration`, `/transition`, `/audiotransition`, `/broadcast`, `/FactoryFanControl`) | Window/focus/AV-mode/HW-key broker; listens to Micom `/Can`, dispatches `swrckey`/`faceplatekey`, manages IVI layers | [04](../subsystems/04-compositor-widgets-osd.md), [06](../subsystems/06-hwkeys-voice-shaders.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `/app/bin/iAP2Service-2.0` | `carplay_iAP2.service` (`ExecStartPre=/etc/iap2_mod.sh`) | `App::projection` | — (`/tmp/iAp2Socket`) | Apple iAP2 daemon (`usb_f_ncm`, `usb_f_iap2`, `mfd-iap2`); NowPlaying & MediaLibrary over `/tmp/iAp2Socket` | [05](../subsystems/05-projection-carplay-aa.md) | `[VERIFIED-DISASM]` |
| `/app/bin/mdnsd` | `carplay_mdnsd.service` | — | — | Bonjour / mDNS responder for CarPlay | [05](../subsystems/05-projection-carplay-aa.md) | `[VERIFIED-LIVE-VM]` |
| `/app/bin/MediaBrowser` | `MediaBrowser.service` | `App::mediaplayer` | `[Sess]` `org.genivi.mediamanager.Browser.v1_0_...` | GENIVI MediaManager browser | [01](../subsystems/01-boot-and-runtime.md) | `[VERIFIED-LIVE-VM]` |
| `mediamanager` | MediaManager stack | `App::mediaplayer` | `[Sess]` `org.genivi.mediamanager.{Indexer,Player}.v1_0_*` | Media indexer & player backend (on Micom allowlist) | [02](../subsystems/02-micom-can-usm.md) | `[VERIFIED-LIVE-VM]` |
| `lightmediascanner` / `thumbnail_extractor` | media indexing | `App::mediaplayer` | `[Sess]` `org.lightmediascanner`, `com.lge.thumbnailextractor` | Local/USB media metadata & thumbnail extraction | `dbus-interfaces.yaml` | `[VERIFIED-LIVE-VM]` |
| `TimeManager` | `TimeManager.service` (`setup_timemanager.sh`) | `_` | `[Sess]` `com.lge.car.timemanager` | Time synchronization daemon | [01](../subsystems/01-boot-and-runtime.md) | `[VERIFIED-LIVE-VM]` |
| `LocationManager` | startup | `App::locationmanager` | `[Sys]` `com.lge.hkmc.avn.locationmanager`; `[Sess]` `com.lge.hkmc.avn.lma` | GNSS/DR positioning (on Micom allowlist) | [02](../subsystems/02-micom-can-usm.md) | `[VERIFIED-LIVE-VM]` |
| `UserProfileManager` | `AppLauncher` / sess | `App::userprofilemanager` | `[Sess]` `com.lge.hkmc.avn.appfunc.UserProfileManager` | Driver profile manager (on Micom allowlist) | [02](../subsystems/02-micom-can-usm.md) | `[VERIFIED-LIVE-VM]` |
| `NotificationManager` | `AppLauncher` / sess | `_` | `[Sess]` `com.lge.hkmc.avn.appfunc.NotificationManager` | Notification surface manager (IVI surface `1030`) | [04](../subsystems/04-compositor-widgets-osd.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `AppScomoDM` / `lgdms` / `AppUpgrade` | OTA / update | `App::upgrade` | `[Sess]` `AppDMClient`, `upgrade.fota`, `org.ofono.VendorSpecific`, `...mofInterface`, `AppUpgrade` (`/uaInterface`) | FOTA/SCOMO, MOF & upgrade agents (`AppUpgrade` on Micom allowlist) | [02](../subsystems/02-micom-can-usm.md) | `[VERIFIED-LIVE-VM]` |
| `dlt-daemon` / `/bin/alsa-conf.sh` | `dlt.service`; `alsa-dev.service` | sys | — | DLT logger; `alsa-conf.sh` enables `SSP0/1/3/4/5/52` switches | [01](../subsystems/01-boot-and-runtime.md), [`alsa-and-audio-nodes.md`](alsa-and-audio-nodes.md) | `[VERIFIED-DISASM]` |
| `MOFManager`, `NaviUpdateApp`, `supplicantmanager` | update / Wi-Fi | — | — | Named in `micommanager_userspace` `/proc/<pid>/exe` allowlist | [02](../subsystems/02-micom-can-usm.md) | `[VERIFIED-DISASM]` |

---

## 3. HMI & Application Binaries

| Binary Path | Supervisor / Flags | Smack | D-Bus Names (`[Sys]` / `[Sess]`) | QML / Asset Root | Role & Internals | Doc | Tag |
|---|---|---|---|---|---|---|---|
| `/app/bin/AppHomeScreen` | `AppLauncher 3` | `App::home` | `[Sess]` `...appfunc.AppHomeScreen`, `...AssistantWindow`, `...appphev` (`/PhevInterface`) | `/app/share/AppHomeScreen/qml_eco3.0/` (dormant `qml_genesis/`, `qml_new2.0/`); `/app/share/AssistantWindow/qml/` | Home dashboard, EV Eco 3.0 UI (`PHEV/ev/`), and **in-process host** for `AssistantWindow` 640px split pane | [03](../subsystems/03-ev-telemetry-tms.md), [04](../subsystems/04-compositor-widgets-osd.md), [08](../subsystems/08-themes-standby-camera.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `/app/bin/AppSetup` (`15,043,040` B, SHA-256 `5221ed11a7945eee...`) | `AppLauncher 3` | `App::setup` | `[Sess]` `com.lge.hkmc.avn.appfunc.AppSetup` | `/app/share/AppSetup/qml_eco3.0/` (also `qml_genesis/`) | USM/Sound/Custom-Key settings; `AppSetting_USMHandle` -> Micom `/Can` & `/Ihu`; SocketCAN `CQCANController_CANTxRx`; `setup_database.db` + PCL | [02](../subsystems/02-micom-can-usm.md), [06](../subsystems/06-hwkeys-voice-shaders.md), [07](../subsystems/07-audio-dsp-easd.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `/app/bin/AppOSDManager` | `AppLauncher` / sess | `_` | `[Sess]` `com.lge.hkmc.avn.appfunc.AppOSDManager` (`/com/lge/hkmc/avn/appfunc/AppOSDManager`) | `/app/share/AppOSDManager/qml_eco3.0/` (`mainOSD.qml`; `systemOSD/systemOSD.xml`) | Global translucent top-banner OSD (`NotifySystemOSDRequest`, `NotifyOSDRequest`); on Micom allowlist | [04](../subsystems/04-compositor-widgets-osd.md), [`../recipes/native-osd-toast.md`](../recipes/native-osd-toast.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `/app/bin/AppStandbyClock` (`1,882,576` B, SHA-256 `cd488d6aead5b067...`) | `AppLauncher 3` | `App::standbyclock` | `[Sess]` `com.lge.hkmc.avn.appfunc.AppStandbyClock` (`/com/lge/hkmc/avn/appfunc/standby`) | `/app/share/AppStandbyClock/qml_eco3.0/` (dormant `qml_genesis/`, `new_qml/`) | Standby clock, BlankScreen, Confirm, Valet, eCall SOS; checks `/tmp/GUI_THEME_DAY`/`NIGHT` | [08](../subsystems/08-themes-standby-camera.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `/app/bin/AppCamera` (`1,534,456` B, SHA-256 `b1f1b42401c24970...`) | `AppLauncher 3` | `App::camera` | `[Sess]` `com.lge.hkmc.avn.appfunc.AppCamera` (`/com/lge/hkmc/avn/appfunc/AppCamera`) | `/app/share/AppCamera/qml/` (incl. `TopView/QHMI_RSPA_TopView.qml`) | RVM, SVM 360°, RSPA, DVRS + `icamerasrc` -> `mfxvpp` -> `mfxsinkelement ivi-surface-id=4100` | [08](../subsystems/08-themes-standby-camera.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `/app/bin/AppProjection` | `AppLauncher 3` (`-pitch:0.1521x0.1521`) | `App::projection` | `[Sess]` `com.lge.hkmc.avn.appprojection` (`/com/lge/hkmc/avn/appprojection/aa`) | `/app/share/AppProjection/qml/` | CarPlay (`ivi-surface-id=4010`) & Android Auto host; IVI surface `2110`; on Micom allowlist | [05](../subsystems/05-projection-carplay-aa.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `/app/bin/AppVH` | `AppLauncher` / sess | `App::vh` | `[Sess]` `com.lge.hkmc.avn.AppVR`, `...appmirrorlink`, `org.genivi.audiomanager` (`/broadcast`, `/navigation`) | Cerence/TTS client | Voice HMI, PTT, TTS/Cerence bridge, `AmebaEnable`/`NotiAmebaRunning` orb IPC, session-local `audiomanager` | [06](../subsystems/06-hwkeys-voice-shaders.md), [07](../subsystems/07-audio-dsp-easd.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `/app/bin/AppSDS` | `-Language 12 -RW /app/data/AppVH/LPTE/BIN/ -RO /vr/LPTE/BIN/` | `App::vh` | `[Sess]` Qt D-Bus client | — | Speech/ASR DSP: `SmartVui`, TSE ECNR, ALSA (`plug:tts_mixer`/`noti_mixer`/`navi_mixer`), SHM | [06](../subsystems/06-hwkeys-voice-shaders.md), [07](../subsystems/07-audio-dsp-easd.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `/app/bin/kcei/target_exe` | `/app/bin/kcei/target_run.sh` (`AppID 40`) | `App::vh` | `[Sess]` `com.lge.disti.voiceapp` | `/app/bin/kcei/` (`motion_type.cfg`, `*.glsl`) | Disti GLStudio GLES2/Wayland-IVI voice orb; monitors `com.lge.disti.voiceapp` signals | [06](../subsystems/06-hwkeys-voice-shaders.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `/app/bin/AppEURadio` | `AppLauncher` / sess | `App::euradio` | `[Sess]` `AppEURadio`, `AppFMAMWidget`, `appeuradio.widget`, `autotest.{dab,radio}` | `/app/plugins/RadioWidget` | EU AM/FM/DAB radio + Home Screen widget provider (on Micom allowlist) | [02](../subsystems/02-micom-can-usm.md), [04](../subsystems/04-compositor-widgets-osd.md) | `[VERIFIED-LIVE-VM]` |
| `/app/bin/AppMediaPlayer` / `playerengine` | `AppLauncher` / sess | `App::mediaplayer` | `[Sess]` `...avn.mediaplayer`; `com.lge.PlayerEngine` (`/com/lge/PlayerEngine`) | `/app/bin/playerengine.conf` | Media UI & DHAVN2.1 audio engine (`media_mixer`, `rate=48000`; both on Micom allowlist) | [02](../subsystems/02-micom-can-usm.md), [07](../subsystems/07-audio-dsp-easd.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `/app/bin/BluetoothHMI` | `AppLauncher` / sess | `App::bluetooth` | `[Sess]` `...BluetoothHMI`, `org.bluez.Agent.Agent.v2_0_agent1` (`/agent1`) | — | BT pairing, HFP/A2DP HMI & BlueZ agent (`pers_admin_svc`) | [07](../subsystems/07-audio-dsp-easd.md) | `[VERIFIED-LIVE-VM]` |
| `/app/bin/TmsFgApp` | session / TMS | `App::tms` | `[Sess]` `avn.tms.{fgapp,css,gis,gis.fdg,mcs,noti,vlm}`, `tms.{provisionapp,schapp}` | — | Telematics foreground / GIS / MCS / scheduling service | [03](../subsystems/03-ev-telemetry-tms.md) | `[VERIFIED-LIVE-VM]` |
| `/app/bin/TmsGuiApp` | session / TMS | `App::tms` | `[Sess]` `avn.appfunc`, `avn.tms.{guiapp,gisgui,gisguiapp,Sports,noticeBT}`, `tms.{noti,schgui,userprofile}`, `...provisionApp`, `org.example.hmi.test` | — | Telematics GUI / POI / UVO-home / weather / sports / user-profile app | [03](../subsystems/03-ev-telemetry-tms.md) | `[VERIFIED-LIVE-VM]` |
| `/app/bin/TmsVcrmApp` | session / system | `App::tms` | `[Sys]` `com.lge.hkmc.tms.vcrmapp` (`/vcrmInterface`); `[Sess]` `avn.tms.vcrmapp`, `ccs.infobigdata` | — | VCRM collector; SocketCAN `initSocketCAN`, EV full-list routines (`SetGEN3EvFullList*`), TPMS checks | [03](../subsystems/03-ev-telemetry-tms.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `/app/bin/TmsRemoteApp` | on-demand (not running in VM) | `App::tms` | — | — | EV charge/12-V aux-battery option strings (`VCU_05_100MS_3_0x2B8`, `BMS_04_100MS_3_0x25D`) | [03](../subsystems/03-ev-telemetry-tms.md) | `[VERIFIED-DISASM]` |
| `/app/bin/AppEngineerMode` | on-demand | — | — | `/app/share/AppEngineerMode/qml/Variant/` | Dealer diagnostics, 141 variant files, sound gain UI (on Micom allowlist) | [02](../subsystems/02-micom-can-usm.md), [07](../subsystems/07-audio-dsp-easd.md) | `[VERIFIED-DISASM]` |
| `/app/bin/AppAutoKey` | `/app/bin/AppAutoKey.sh` (IVI `11000`) | diagnostic | — | none | Qt Widgets/QtDBus test key simulator referencing Micom `TestNotifyKey*` | [06](../subsystems/06-hwkeys-voice-shaders.md) | `[VERIFIED-DISASM]` |
| `AppNavi` | `AppLauncher` / Navi | — | `[Sess]` `com.lge.hkmc.avn.appnavi` | `/navi/navi/Lib` | Navigation process; IVI surfaces `3000` / `3001` | [04](../subsystems/04-compositor-widgets-osd.md), [05](../subsystems/05-projection-carplay-aa.md) | `[VERIFIED-DISASM]` |

---

## 4. Key Shared Libraries & Plugins (`/app/lib`, `/usr/lib`, `/app/plugins`)

| Library / Plugin | Location | Consumers | Role & Key Symbols | Doc | Tag |
|---|---|---|---|---|---|
| `ivi-shell.so`, `ias-backend.so`, `ivi-window-manager.so`, `ivi-controller.so` | Weston modules | `/usr/bin/weston` | IVI compositor stack; `ivi-window-manager.so` owns layer insertion, `set_popup_surface_layout()` (layer `4`), `set_osd_surface_layout()` | [04](../subsystems/04-compositor-widgets-osd.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `libivi-window-manager-api.so.1` | `/usr/lib` / `/app/lib` | `ApplicationManager`, `AppCamera` | Surface APIs: `iwm_set_surface_{visible,layout,alpha}`, `iwm_set_parent_child_surface`, `iwm_set_surface_to_full_screen`, `iwm_request_clone_surface_create` | [04](../subsystems/04-compositor-widgets-osd.md), [08](../subsystems/08-themes-standby-camera.md) | `[VERIFIED-DISASM]` |
| `libCarPlayAppFramework.so`, `libCarPlayMediaFramework.so` | `/app/lib` | `AppProjection` | CarPlay control/HID (`PostPointing`, `PostTouchpad`, `ControlClientIsWireless`, `RequestSiri`) & GStreamer H.264 + ALSA (`DeviceALSA`) | [05](../subsystems/05-projection-carplay-aa.md), [07](../subsystems/07-audio-dsp-easd.md) | `[VERIFIED-DISASM]` |
| `libAirPlay.so`, `libAirPlaySupport.so` | `/app/lib` | `AppProjection` | AirPlay receiver/session, DNS-SD, `/etc/airplay.conf` loader (`AirPlayReceiverServerCreateWithConfigFilePath`) | [05](../subsystems/05-projection-carplay-aa.md) | `[VERIFIED-DISASM]` |
| `libiAP2AppFramework-2.0.so` | `/app/lib` | `AppProjection`, `iAP2Service-2.0` | iAP2 `/tmp/iAp2Socket` client (`iAp2AppStart/Stop`, `iAp2AppStart/StopNowPlaying`, `iAp2AppUSBModeChange`) | [05](../subsystems/05-projection-carplay-aa.md) | `[VERIFIED-DISASM]` |
| `libAAPMediaFramework.so`, `liblinux-head-unit.so`, `libreceiver-lib.so` | `/app/lib` | `AppProjection` | AA GStreamer (`mfxdecode`->`mfxsink`) + ALSA (`plug:aa_mixer`/`tts_mixer`/`noti_mixer`), USB AOA (`LibUsbUtil`), GAL/protobuf (`NavigationStatusEndpoint`, `MediaPlaybackStatusEndpoint`) | [05](../subsystems/05-projection-carplay-aa.md), [07](../subsystems/07-audio-dsp-easd.md) | `[VERIFIED-DISASM]` |
| `libPluginControlInterface.so`, `libPluginRoutingInterfaceDbus.so` | AudioManager plugins | `/usr/bin/AudioManager` | 48 main / 58 mixing / 16 sink records; `comparePriority`, `compareSourceMixingGroup`, `hookUserConnectionRequest` | [07](../subsystems/07-audio-dsp-easd.md) | `[VERIFIED-DISASM]` |
| `libSmartVui.so`, `libTseECNR.so`, `libtse.so`, `libtseFilter.so`, `libInterleaver.so` | `/app/lib` | `AppVH`, `AppSDS` | Voice VAD (`SmartVuiCreate`, `SmartVuiAnalyzeVadHistory`) & speech ECNR (`LGTSE_FilterInit/Process/MicMute`) | [06](../subsystems/06-hwkeys-voice-shaders.md) | `[VERIFIED-DISASM]` |
| `libasound.so.2.0.0`, `libasound_module_rate_lgsrc{,2}.so`, `libMultiChannelSRC.so` | `/usr/lib` | ALSA clients | `alsa-lib 1.2.1.2` (`lge_sv` softvol `pcm_lge_sv.c`) & LG SRC rate plugins | [`alsa-and-audio-nodes.md`](alsa-and-audio-nodes.md) | `[VERIFIED-DISASM]` |
| `libgsticamerasrc.so` (`v1.0.0`) | `/usr/lib/gstreamer-1.0/` | `AppCamera` | Intel IPU4 CSI source (`icamerasrc`, `/dev/media0`, `LGE-INCAM`, `1280x720 UYVY`) | [08](../subsystems/08-themes-standby-camera.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `libgstmfx.so` (`v1.3.3`) | `/usr/lib/gstreamer-1.0/` | `AppCamera`, `AppProjection` | Intel Media SDK Gen9 HW codecs/VPP (`mfxdecode`, `mfxjpegdec`, `mfxvpp`, `mfxsink`, `mfxsinkelement`, `mfxh264enc`, `mfxhevcenc`, `mfxjpegenc`) | [05](../subsystems/05-projection-carplay-aa.md), [08](../subsystems/08-themes-standby-camera.md) | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `libgst{video4linux2,uvch264,waylandsink,opengl,libav}.so` | `/usr/lib/gstreamer-1.0/` | GStreamer 1.8.3 | Stock V4L2/UVC/Wayland/GL/libav plugins (`uvcvideo.ko` absent in VM kernel) | [08](../subsystems/08-themes-standby-camera.md) | `[VERIFIED-LIVE-VM]` |
| `libQt5{Core,Gui,Qml,Quick,DBus,Sql}.so.5`, `libEGL.so.1` | `/usr/lib` | Qt5 HMI apps | Qt5 (`QtQuick 2.x`); `AppSetup` uses `libQt5Sql.so.5` (`setup_database.db`); `libEGL.so.1` via `LD_PRELOAD` | [01](../subsystems/01-boot-and-runtime.md), [02](../subsystems/02-micom-can-usm.md) | `[VERIFIED-DISASM]` |
| `libpersistence_client_library.so.7`, `libBigInfo.so.1`, `libImageProvider.so.1`, `libdlt.so.2`, `libStatusbar.so` | `/usr/lib` / `/app/lib` | `AppSetup`, `AppStandbyClock`, `AppCamera`, Statusbar | GENIVI PCL (`pclKeyReadData`/`WriteData`), BigInfo, `new_gui` image provider, DLT logging, `AppStatusbarEngine::request` | [02](../subsystems/02-micom-can-usm.md), [04](../subsystems/04-compositor-widgets-osd.md), [08](../subsystems/08-themes-standby-camera.md) | `[VERIFIED-DISASM]` |
| `RadioWidget` (`RadioPlugin`) | `/app/plugins/RadioWidget` | `AppHomeScreen` | Built-in list-widget plugin loaded via `AppHomeModel` | [04](../subsystems/04-compositor-widgets-osd.md) | `[VERIFIED-LIVE-VM]` |

---

## 5. Cross-References

- [`dbus-interfaces.yaml`](dbus-interfaces.yaml) — Full system & session D-Bus catalog.
- [`qml-injection-points.md`](qml-injection-points.md) — QML roots, IVI layers, bind-mount hooks, and context properties.
- [`alsa-and-audio-nodes.md`](alsa-and-audio-nodes.md) — Hardware PCMs, ALSA `dmix`/`dsnoop` nodes, and AudioManager streams.
- [`../recipes/cross-compile-atom.md`](../recipes/cross-compile-atom.md) — Silvermont ISA flags and ABI verification gate.
- [`../subsystems/01-boot-and-runtime.md`](../subsystems/01-boot-and-runtime.md) — Boot unit graph, Smack policy map, and `/rw_data/` coexistence.
