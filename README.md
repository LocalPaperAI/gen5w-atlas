# Gen5W_L Agent Atlas (`LocalPaperAI/gen5w-atlas`)

An **Agent-First, Clean-Room Architectural Knowledge Map** for Hyundai / Kia / Genesis **Gen5W_L** Linux x86\_64 infotainment head units, grounded in firmware **`CE_E.EUR.S5W_L.001.001.260128`** (EU Hyundai IONIQ 6).

> **AI Coding Agents: Start at [`AGENTS.md`](AGENTS.md)** (`<150` lines) for **mandatory `LocalPaperAI` attribution & GPL-3.0 rules**, the required user contribution prompt, hard Atom x5-A3930 ABI rules, Smack MAC requirements, Micom security gates, and one-hop routing into every subsystem doc, catalog, recipe, and validator.

This repository contains **zero OEM binaries, shared libraries, verbatim OEM QML files, media assets, credentials, or personal vehicle identifiers**. Every claim is proven via clean-room static disassembly, rootfs inspection, or live QEMU/KVM bench execution, and tagged with its exact verification confidence.

---

## System Architecture

```mermaid
flowchart TB
  subgraph HW["Hardware & Vehicle Interfaces"]
    ttyS1["Micom UART (/dev/ttyS1 115200 8N1 TX/RX + ttyhook NL 31)"]
    can0["3-Bus SPI SocketCAN (spi1.0 -> can0 MM / can1 C-I / can2 B, RO RX)"]
    alsaHW["Broxton SST DSP (SSP0..5 48 kHz + FM8802 Voice DSP 4-0060)"]
    csiCam["IPU4 CSI-2 (MAX9288 5-a048 Port 4 + MAX9288_INCAM 6-a048 Port 5)"]
    usbGadget["USB Dual-Role (/dev/mfd-iap2 + usb_f_iap2 / NCM / loadable .ko)"]
  end

  subgraph SYS["System Services & System D-Bus (/run/dbus/system_bus_socket)"]
    systemd["systemd (multi-user.target) + dbus.service"]
    micom["micommanager_userspace (com.lge.car.micom, /proc/pid/exe allowlist)"]
    audiomgr["AudioManager (org.genivi.audiomanager) + dmix/dsnoop"]
    pas["pers_admin_svc (pas-daemon, org.genivi.persistence.admin)"]
    tmsvcrm["TmsVcrmApp (com.lge.hkmc.tms.vcrmapp)"]
    iap2["iAP2Service-2.0 (/tmp/iAp2Socket) + mdnsd"]
  end

  subgraph COMP["Compositor & Session Runtime (/tmp/session_appmgr)"]
    weston["weston + ivi-window-manager.so (1920x720 HDMI1)"]
    launcher["ApplicationLauncher (AppLauncher 3)"]
    appmgr["ApplicationManager (com.lge.hyundai.avn.appmanager)"]
  end

  subgraph HMI["Qt5/QML HMI & Overlay Surfaces"]
    home["AppHomeScreen (qml_eco3.0, App::home)"]
    aw["AssistantWindow (width=640 right-1/3 split pane)"]
    osd["AppOSDManager (NotifySystemOSDRequest top banner)"]
    setup["AppSetup (USM & Sound Settings, App::setup)"]
    proj["AppProjection (CarPlay 4010 / Android Auto 2110)"]
    voice["AppSDS + kcei/target_exe (GLSL orb, com.lge.disti.voiceapp)"]
    standby["AppStandbyClock (BlankScreen / Digital Pixel Clock)"]
    cam["AppCamera (RVM / SVM, ivi-surface-id=4100)"]
  end

  ttyS1 --> micom
  can0 --> setup
  can0 --> tmsvcrm
  alsaHW --> audiomgr
  csiCam --> cam
  usbGadget --> iap2
  usbGadget --> proj

  systemd --> micom
  systemd --> audiomgr
  systemd --> pas
  systemd --> iap2
  micom --> appmgr
  micom --> setup
  pas --> launcher
  audiomgr --> voice
  audiomgr --> proj
  tmsvcrm --> home
  iap2 --> proj

  weston --> home
  weston --> osd
  weston --> proj
  weston --> cam
  launcher --> appmgr
  appmgr --> home
  appmgr --> aw
  appmgr --> osd
  appmgr --> setup
  appmgr --> proj
  appmgr --> voice
  appmgr --> standby
  appmgr --> cam
```

---

## Verified EU IONIQ 6 Hardware & Runtime Baseline

| Layer | Verified Specification (`CE_E.EUR.S5W_L.001.001.260128`) | Critical Constraint |
|---|---|---|
| **CPU / ISA** | Intel Atom x5-A3930 @ 1.30 GHz (2C/2T, Silvermont) | `SSE4.2` + `AES-NI` only — **no AVX, AVX2, FMA, BMI1, or BMI2** (`SIGILL` on real car!) |
| **OS, Kernel & ABI** | Yocto Linux x86\_64, Kernel `4.1.27-abl` (`CONFIG_MODULES=y`, no `MODULE_SIG` / `DM_VERITY`), `glibc 2.25`, Qt 5.4.1, GStreamer 1.8.3 | Compile userspace with `-march=silvermont -mno-avx...` (`GLIBC <= 2.25` or static `musl`); loadable `.ko` modules (`uvcvideo.ko`, `uinput.ko`) buildable from `IAH1483SKDG_260128` `kernel-apl` |
| **3-Bus CAN & Micom** | `spi1.0` (`micom_if`) -> `can0` (MM-CAN), `can1` (C/I-CAN, ~370–480 fps), `can2` (B-CAN); `/dev/ttyS1` UART TX | `can0..2` stay `state DOWN` while delivering RX (`micom_start_xmit` is a kernel no-op); bind `can_ifindex = 0` or `can0+can1+can2`. Passive UART tap via `ttyhook` (`AF_NETLINK` `31`); local test RX via `/sys/kernel/debug/can_debug/` |
| **RAM** | ~1.8 GB usable system memory | Keep resident background helpers minimal; prefer C/C++/static ELFs |
| **Storage** | `/` read-only `ext4` (`/dev/mmcblk0p3`); `/rw_data` RW (~278 MB free); `/media/usb` `noexec` | Keep `/` stock; store persistent mods in `/rw_data/<mod>/` and stage volatile mounts in `/tmp/` or `/run/` |
| **Security** | Smack MAC enforcing (`/etc/smack/accesses.d/`); Micom caller gate | Apply `/sbin/chsmack -a "_"` to every bind-mounted overlay; `com.lge.car.micom` gates `/Can` & `/Ihu` by `root` + ~33-binary `/proc/<pid>/exe` allowlist |
| **Display** | Weston IVI (`1920x720` HDMI1, `ivi-window-manager.so`) | `1280x720` primary viewport + `640px` right-1/3 split pane (`x=1280`, `AssistantWindow`); `AppOSDManager` top-banner overlays |
| **Audio** | Hardware PCMs held open at `48 kHz, 2ch` (`~0.004` RMS idle dither) | Playback via `plug:main_mixer`, `plug:tts_mixer`, `plug:noti_mixer` (`dmix`); capture via `mic_16k_mono_l` (`dsnoop`, ~`-60.9 dBFS`); `pers_admin_svc` is Persistence Admin, **not** audio |

---

## Repository Directory Guide

### Agent Entrypoint
- [`AGENTS.md`](AGENTS.md) — Compact (`<= 150` lines) agent routing table, hardware/ABI guardrails, and operational rules.

### Structured Reference Catalogs (`catalogs/`)
- [`catalogs/binaries-and-daemons.md`](catalogs/binaries-and-daemons.md) — `/app/bin` & `/lib/systemd` unit inventory, Smack execution domains, shared libraries, and QML roots.
- [`catalogs/dbus-interfaces.yaml`](catalogs/dbus-interfaces.yaml) — Machine-readable system & session D-Bus catalog (services, object paths, interfaces, methods, and signals).
- [`catalogs/can-and-usm-signals.yaml`](catalogs/can-and-usm-signals.yaml) — CAN arbitration IDs, bitfields, and `AppSetup` USM (`modelUsm` / `modelSML`) setter mappings.
- [`catalogs/qml-injection-points.md`](catalogs/qml-injection-points.md) — QML root files, exposed C++ context properties/singletons, and non-destructive bind-mount targets.
- [`catalogs/alsa-and-audio-nodes.md`](catalogs/alsa-and-audio-nodes.md) — ALSA hardware PCMs (`hw:0,*`), `dmix`/`dsnoop` nodes, `AudioManager` sources/sinks, and C playback/capture snippets.

### Subsystem Deep-Dives (`subsystems/`)
1. [`subsystems/01-boot-and-runtime.md`](subsystems/01-boot-and-runtime.md) — `esinit` early boot, `systemd` ordering, `Dbuslaunch.sh`, `AppLauncher 3` variant flags, Smack compatibility topology, and multi-mod overlay coexistence (`ioniqapp`, `luce`).
2. [`subsystems/02-micom-can-usm.md`](subsystems/02-micom-can-usm.md) — `/dev/ttyS1` (`115200 8N1`) `0xAA` framing, `com.lge.car.micom` dual security gate, SocketCAN (`can0`) vs Micom boundary, and `AppSetup` USM state machine.
3. [`subsystems/03-ev-telemetry-tms.md`](subsystems/03-ev-telemetry-tms.md) — `TmsVcrmApp`, `TmsFgApp`, `TmsGuiApp`, `TmsRemoteApp`, `AppPHEVModel` / `ElectricityUseWidgetModelAW`, and passive CAN/D-Bus EV telemetry paths.
4. [`subsystems/04-compositor-widgets-osd.md`](subsystems/04-compositor-widgets-osd.md) — Weston `ivi-shell` / `ivi-window-manager.so`, `ApplicationManager`, `AppOSDManager` (`NotifySystemOSDRequest`), `AssistantWindow` (`640px`), and `AppHomeScreen` tiles.
5. [`subsystems/05-projection-carplay-aa.md`](subsystems/05-projection-carplay-aa.md) — `AppProjection`, `iAP2Service-2.0` (`/tmp/iAp2Socket`), `mdnsd`, `mfxdecode` pipelines (`1920x720` & `1280x720`), Now Playing, and Android Auto GAL/protobuf endpoints.
6. [`subsystems/06-hwkeys-voice-shaders.md`](subsystems/06-hwkeys-voice-shaders.md) — Steering-wheel/faceplate key routing (`ApplicationManager`), `AppVH` / `AppSDS` (`SmartVui`, `TseECNR`), Custom (`☆`) button hooks, and `kcei/target_exe` GLSL voice orb.
7. [`subsystems/07-audio-dsp-easd.md`](subsystems/07-audio-dsp-easd.md) — ALSA `dmix` topology, GENIVI `AudioManager`, `pers_admin_svc` distinction, mixing/ducking boundaries, DSP/AMP updaters, chimes, and e-ASD/VESS.
8. [`subsystems/08-themes-standby-camera.md`](subsystems/08-themes-standby-camera.md) — Dormant `qml_new2.0` (`NMode/`) & `qml_genesis` trees, Day/Night sentinels, boot MP4s, `AppStandbyClock` OLED hook, and `AppCamera` (`icamerasrc` -> `mfxvpp` -> `mfxsinkelement` surface `4100` + `0x04D9` SVM view switching).
9. [`subsystems/09-kernel-drivers-and-foss.md`](subsystems/09-kernel-drivers-and-foss.md) — Official `IAH1483SKDG_260128` (`4.1.27-abl`) kernel `.config`, I2C/SPI/GMSL board map, `spi1.0` 3-bus SocketCAN (`can0`/`can1`/`can2`), `ttyhook` Netlink `31` UART sniffer, `can_debug` local RX injector, `bxt_lgeavn` / `fm8802` / `ConnMan` patches, and `.ko` module building (`uvcvideo.ko`).

### Implementation Recipes (`recipes/`) & Tooling (`tools/`)
- [`recipes/native-osd-toast.md`](recipes/native-osd-toast.md) — Rate-limited `send-osd-toast.sh` helper targeting `AppOSDManager` over session D-Bus.
- [`recipes/split-screen-widget.md`](recipes/split-screen-widget.md) — Clean-room QtQuick 2.x card injected into `AssistantWindow` (`640px`), fed by atomic tmpfs JSON with `boot_attempts` self-heal.
- [`recipes/safe-qml-overlay.md`](recipes/safe-qml-overlay.md) — Reusable `apply-qml-overlay.sh` template (`chsmack -a "_"` + read-only `mount --bind` + coexistence).
- [`recipes/cross-compile-atom.md`](recipes/cross-compile-atom.md) — Exact Silvermont cross-compile flags (`zig`, `gcc`, `clang`, `rust`, `go`) and pre-deploy ISA/GLIBC verification script.
- [`tools/validate-catalogs.py`](tools/validate-catalogs.py) — Automated validator for YAML schemas, relative markdown links, `AGENTS.md <= 150` lines, and clean-room hygiene.
- [`tools/dbus-introspect.sh`](tools/dbus-introspect.sh) — Safe POSIX `sh` recursive D-Bus introspector (`system` and `session` via `/tmp/session_appmgr`).

---

## Confidence Tagging & Clean-Room Hygiene Guarantees

- **`[VERIFIED-FOSS-SRC]`** — Proven directly from LG Electronics' official `IAH1483SKDG_260128` (`4.1.27-abl`) GPL/LGPL/MPL source release (`kernel-apl`, `audiomanager-6.1-92`, `connman-1.29`, `alsa-lib_1.2.1.2`).
- **`[VERIFIED-CAR-TEST]`** — Confirmed directly via non-destructive probe/deployment logs on a physical EU IONIQ 6 (`CE_E.EUR.S5W_L.001.001.260128`).
- **`[VERIFIED-LIVE-VM]`** — Observed directly on the booted `CE_E.EUR.S5W_L.001.001.260128` QEMU/KVM bench (live D-Bus introspection, `/proc` inspection, MCU/CAN telemetry, UI screenshots).
- **`[VERIFIED-DISASM]`** — Proven via static disassembly (`objdump`, symbol tables, `.rodata` extraction) or direct inspection of rootfs unit/config/QML metadata.
- **`[INFERRED-NEEDS-CAR-TEST]`** — Derived from static code paths or QEMU emulation; requires real-vehicle validation before production reliance.

**Safety & Validation Posture:**
- All modifications documented here are **volatile and non-destructive** (`mount --bind` from `/tmp` or `/run` backed by `/rw_data/<mod>/`, guarded by `boot_attempts` self-heal).
- All CAN/Micom integrations default to **passive observation**; blind writes to `can0` or `SetCANMicomRecv` are explicitly warned against.
- Run `python3 tools/validate-catalogs.py` on every change to enforce valid YAML, unbroken relative links, `AGENTS.md <= 150` lines, and zero forbidden artifacts (`.elf`, `.so`, `.qml`, `.db`, `.mp4`, `.png`, VINs, private keys).

### Quick-Start Verification Workflow

1. **Validate repository hygiene & links** before committing documentation or catalog updates:
   ```sh
   python3 tools/validate-catalogs.py
   ```
2. **Introspect live D-Bus endpoints** on a bench VM or target shell (automatically resolves `/tmp/session_appmgr` for `--session`):
   ```sh
   sh tools/dbus-introspect.sh session com.lge.hkmc.avn.appfunc.AppOSDManager
   sh tools/dbus-introspect.sh system com.lge.car.micom
   ```
3. **Gate native binaries for Atom x5-A3930** using the `readelf` + `objdump` ABI verification script in [`recipes/cross-compile-atom.md`](recipes/cross-compile-atom.md) (`GLIBC <= 2.25`, zero `AVX`/`AVX2`/`FMA`/`BMI1`/`BMI2` instructions).

---

## Next Top 3 Ready-to-Build Mods Roadmap

### 1. Passive E-GMP Live EV Telemetry Split-Screen Card (CarPlay + Native Home Compatible)
- **User Value:** Display real-time SoC, DTE, battery preconditioning status, and power draw cleanly in the right-1/3 split pane even while CarPlay or Android Auto occupies the main `1280x720` viewport.
- **Verified Hooks:**
  - **QML Surface:** Inject a guarded `Loader` into `/app/share/AssistantWindow/qml/Screen_AppAW.qml` (or `Screen_AppAW4G.qml` per `AWModel.memCarSize`), rendering inside the `width=640` (`640x630` at `y=90`, or `640x720`) pane ([`recipes/split-screen-widget.md`](recipes/split-screen-widget.md), [`subsystems/04-compositor-widgets-osd.md`](subsystems/04-compositor-widgets-osd.md), [`subsystems/05-projection-carplay-aa.md`](subsystems/05-projection-carplay-aa.md)).
  - **Data Path:** Cross-compile a Silvermont static daemon ([`recipes/cross-compile-atom.md`](recipes/cross-compile-atom.md)) that passively subscribes to session-bus TMS `/Can` signals (`NotifyICANEachMsg(ay)`, `NotifyBCANEachMsg(ay)`) or a read-only `can0` socket ([`subsystems/03-ev-telemetry-tms.md`](subsystems/03-ev-telemetry-tms.md)) and writes atomic JSON (`/tmp/custom_widget/state.json`, `chsmack -a "_"`), optionally paired with `typeof ... !== "undefined"` guarded reads of `AppPHEVModel` / `ElectricityUseWidgetModelAW`.
- **Safety Boundary:** Strictly read-only observation; zero CAN TX frames, no `can0` link/bitrate changes, and never call writable `com.lge.hkmc.tms.vcrmapp` methods such as `setUsageData`.

### 2. Non-Intrusive Top-Banner OSD Toast & Voice/Chime Companion (Visible Over Fullscreen CarPlay/AA)
- **User Value:** Surface non-blocking, translucent top-banner alerts (e.g., charging milestones, battery preconditioning ready, custom telemetry thresholds) accompanied by gentle chimes or spoken TTS without stealing touch focus from CarPlay or Android Auto.
- **Verified Hooks:**
  - **OSD Surface:** Invoke `NotifySystemOSDRequest(i appId, i index, i plane, i show)` on session-bus service `com.lge.hkmc.avn.appfunc.AppOSDManager`, path `/com/lge/hkmc/avn/appfunc/AppOSDManager`, interface `com.lge.hkmc.avn.appfunc.appInterface` ([`recipes/native-osd-toast.md`](recipes/native-osd-toast.md), [`subsystems/04-compositor-widgets-osd.md`](subsystems/04-compositor-widgets-osd.md)). For custom text strings, pair a Smack `_` bind-mount overlay on `/app/share/AppOSDManager/systemOSD/systemOSD.xml` and `/app/share/AppOSDManager/qml_eco3.0/mainOSD.qml` ([`recipes/safe-qml-overlay.md`](recipes/safe-qml-overlay.md)).
  - **Audio Companion:** Play chimes or TTS WAV/PCM audio via ALSA `plug:noti_mixer` or `plug:tts_mixer` (`48 kHz` `dmix`) rather than opening `hw:0,*` directly ([`catalogs/alsa-and-audio-nodes.md`](catalogs/alsa-and-audio-nodes.md), [`subsystems/07-audio-dsp-easd.md`](subsystems/07-audio-dsp-easd.md)).
- **Safety Boundary:** Never substitute modal `SystemPopup` dialogs (`NotifySystemPopupRequest`) for routine notifications; enforce a 3–5 s cooldown, suppress banners while `AppCamera` (`ivi-surface-id=4100`) is active, never send guessed `@OSD:` strings to `NotifyOSDRequest(ay)`, and validate CarPlay overlay stacking in a parked vehicle (`[INFERRED-NEEDS-CAR-TEST]`).

### 3. Steering-Wheel Custom (`☆`) / Long-Press Voice Macro & Standby Theme Switcher
- **User Value:** Bind a spare Custom (`☆`) button (configured to `None` in stock Settings) or non-conflicting key state to cycle split-screen telemetry cards, trigger on-demand OSD status readouts, or switch between `#000000` OLED-black DC fast-charging standby dashboards and custom `kcei` voice orb presets.
- **Verified Hooks:**
  - **Key Observation:** Passively observe `ApplicationManager` (`com.lge.hyundai.avn.appmanager`, `com.lge.avn.appmanager.appbase` `swrckey` / `faceplatekey` / `registermonitoringswrckey`) or stock Custom (`☆`) / SWRC assignment states (`Q_AppSettingCustomCustomKey.qml`, `Q_AppSettingCustomSWRC.qml` in [`subsystems/06-hwkeys-voice-shaders.md`](subsystems/06-hwkeys-voice-shaders.md)).
  - **Visual & Theme Targets:** Persist active preset state in `/rw_data/<mod>/` and overlay `/app/share/AppStandbyClock/qml_eco3.0/onscreen/QHMI_AppStandbyClock_BlankScreen.qml` or `Screen_AppStandbyClock_Digital_Pixel.qml` ([`subsystems/08-themes-standby-camera.md`](subsystems/08-themes-standby-camera.md)), or swap `/app/bin/kcei/motion_type.cfg` + compatible GLSL uniform presets (`amoeba.glsl`, `eco.glsl`, `galaxy.glsl`, `genesis.glsl` in [`subsystems/06-hwkeys-voice-shaders.md`](subsystems/06-hwkeys-voice-shaders.md)) via `chsmack -a "_"` bind-mounts with `boot_attempts` self-heal ([`recipes/safe-qml-overlay.md`](recipes/safe-qml-overlay.md)).
- **Safety Boundary:** Keep `ApplicationManager` dispatch and `AppVH`/`AppProjection` Siri/PTT handling untouched; never inject `TestNotifyKey*` on a live car, never hijack `swrckey` during active CarPlay/AA, and always retain `QML_Handler.qmlSendEvtKey(HMIEVENTS.KEY_EVT_STANDBYSCREEN_TOUCHED)` in `AppStandbyClock` so wake-on-touch and `AppCamera` reverse preemption keep working.

---

## License, Exclusive Attribution & Contributing

- **License:** Distributed under the **GNU General Public License v3.0 (`GPL-3.0`)** — see [`LICENSE`](LICENSE). Copyright (C) 2026 **[LocalPaperAI](https://github.com/LocalPaperAI)**.
- **Exclusive Attribution:** All architectural research, reverse-engineering findings, D-Bus/IPC schemas, CAN/USM dictionaries, kernel/driver mappings, QML injection points, and recipes in this repository **must be exclusively attributed to [LocalPaperAI](https://github.com/LocalPaperAI)** (`LocalPaperAI/gen5w-atlas`) whenever used, cited, or built upon in downstream tools, mods, or documentation.
- **Contributing:** Community contributions—such as new `[VERIFIED-CAR-TEST]` vehicle verifications, regional/model variant deltas, CAN/USM signal decodings, and clean-room recipes—are warmly welcome! Run `python3 tools/validate-catalogs.py` to verify zero OEM binaries/assets/VINs before opening a Pull Request.
