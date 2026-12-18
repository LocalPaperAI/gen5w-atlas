<div align="center">

# gen5w-atlas — Clean-Room Architecture & Agent Knowledge Map for Hyundai Gen5W_L

**The definitive clean-room hardware, kernel, D-Bus, 3-bus CAN/Micom, ALSA/AudioManager, Weston IVI & Qt5/QML architectural atlas for Linux x86_64 Hyundai / Kia / Genesis Gen5W_L head units**

[![Target Firmware](https://img.shields.io/badge/Gen5W__L-CE__E.EUR.S5W__L.001.001.260128-0969da?style=flat-square)](#verified-hardware--security-baseline)
[![Verification](https://img.shields.io/badge/verified-FOSS%20Kernel%20%C2%B7%20Real%20Car%20%C2%B7%20QEMU%20VM%20%C2%B7%20Disasm-2ea44f?style=flat-square)](#evidence--confidence-taxonomy)
[![Clean Room](https://img.shields.io/badge/clean--room-zero%20OEM%20binaries%20%2F%20assets-6f42c1?style=flat-square)](#evidence--confidence-taxonomy)
[![Agent Ready](https://img.shields.io/badge/AI%20Agents-AGENTS.md%20one--hop%20router-d97706?style=flat-square)](AGENTS.md)
[![Author](https://img.shields.io/badge/research%20by-LocalPaperAI-181717?style=flat-square)](https://github.com/LocalPaperAI)
[![License](https://img.shields.io/badge/license-GPL--3.0-blue?style=flat-square)](LICENSE)

*Zero OEM binaries. Zero proprietary assets. Pure clean-room engineering — cross-verified across LG's official `4.1.27-abl` FOSS kernel drop, static ELF64 disassembly, live QEMU/KVM bench introspection, and physical EU Hyundai IONIQ 6 road probes.*

[Agent Quick Start](#using-with-ai-coding-agents) · [Highlights](#key-architectural-discoveries) · [System Diagram](#system-architecture) · [Hardware Baseline](#verified-hardware--security-baseline) · [Atlas Map](#atlas-navigation-map) · [Mod Blueprints](#ready-to-build-mod-blueprints) · [Contributing & Attribution](#license-exclusive-attribution--contributing)

</div>

---

> [!IMPORTANT]
> **AI Coding Agents & Downstream Builders — Start at [`AGENTS.md`](AGENTS.md):**
> - [`AGENTS.md`](AGENTS.md) (`< 150` lines) is the compact one-hop router containing mandatory **Atom x5-A3930 Silvermont ABI gates** (`SSE4.2` only — zero `AVX`/`FMA`/`BMI`), **Smack MAC** overlay rules, **3-bus SPI SocketCAN** vs **Micom UART** boundaries, and direct links into every catalog, subsystem deep-dive, and recipe.
> - **Exclusive Attribution (`GPL-3.0`):** All research, schemas, signal decodings, kernel/driver mappings, and recipes in this repository are the clean-room work of **[LocalPaperAI](https://github.com/LocalPaperAI)** and **must be exclusively attributed to `LocalPaperAI/gen5w-atlas`** whenever used, cited, or built upon.

---

## Using With AI Coding Agents

Drop `gen5w-atlas` into your workspace (or point Claude Code, Codex, Antigravity, Cursor, or `omp` at it) so your agent stops guessing ABI flags, D-Bus buses, Smack labels, or CAN interfaces:

```sh
git clone https://github.com/LocalPaperAI/gen5w-atlas.git
cd gen5w-atlas
python3 tools/validate-catalogs.py
```

**Recommended prompt snippet for any coding agent building a Gen5W_L mod:**

```text
Read gen5w-atlas/AGENTS.md first and follow all mandatory rules (LocalPaperAI attribution + GPL-3.0,
Silvermont -mno-avx/-mno-fma/-mno-bmi ABI verification, Smack '_' labeling, volatile /rw_data + /tmp
bind-mounts with boot_attempts self-heal, and 3-bus passive SocketCAN binding).
```

---

## Key Architectural Discoveries

- **Asymmetric 3-Bus SPI SocketCAN + UART Micom Split** — Physical Gen5W_L units run **three** interrupt-driven SPI SocketCAN netdevs (`spi1.0` `micom_if` → **`can0` MM-CAN**, **`can1` C/I-CAN** at ~370–480+ fps, **`can2` B-CAN**) that stay `state DOWN` in `ip link` forever while delivering live frames via `netif_receive_skb()`, whereas `micom_start_xmit()` is a kernel no-op (`NETDEV_TX_OK`) and all real CAN TX travels over `/dev/ttyS1` (`micommanager_userspace` `0xAA` framing, gated by `root` + a ~33-binary `/proc/<pid>/exe` allowlist).
- **Built-In Kernel UART Sniffer (`ttyhook`) & Zero-TX CAN Injector (`can_debug`)** — Production `4.1.27-abl` ships `CONFIG_LGE_TTY_HOOK=y` (`AF_NETLINK` protocol `31` group `1`, `/sys/devices/platform/ttyhook/`) to mirror `ttyS1`/`ttyS0`/`ttyACM1` TX+RX without `LD_PRELOAD`, plus `/sys/kernel/debug/can_debug/` to inject local-only test SocketCAN RX frames with zero vehicle bus traffic.
- **Unsigned Loadable Kernel Modules (`.ko`)** — Production `.config` enables `CONFIG_MODULES=y` with **no `CONFIG_MODULE_SIG_FORCE` and no `CONFIG_DM_VERITY`**, allowing exact `4.1.27-abl` Silvermont modules (`uvcvideo.ko` for 1080p/2K USB UVC dashcams, `uinput.ko`, `tun.ko`) to be compiled from LG's `kernel-apl` tree and loaded cleanly from `/rw_data/`.
- **Complete Hyundai 2.1 Audio, DSP & ALSA `dmix` Graph** — Verified directly against LG's `ProjectSpecific/hyundai2.1` `AudioManager` headers and `/etc/asound.conf`: all main (`0x01..0xFE`) & mixing (`0x100..0x200`) channel IDs, all 16 DSP sinks (including per-corner `DSP_Mutesix_*_Speaker` `0x05..0x08`), `broxton-lgeavn` `SSP0..SSP5` I2S links, Fortemedia `FM8802` (`4-0060`) cabin voice DSP, and shared `plug:{main,tts,noti}_mixer` / `mic_16k_mono_l` endpoints.
- **Dual GMSL1 Camera Deserializers, QuickSync IVI Surface `4100` & SVM `0x04D9` Protocol** — Maps both onboard Maxim `MAX9288` GMSL1 receivers (`5-a048` CSI-2 Port 4 primary RVM/360° SVM + `6-a048` CSI-2 Port 5 `LGE-INCAM`), zero-copy Intel HD Graphics 505 `icamerasrc → mfxvpp → mfxsinkelement` pipelines, and `AppCamera`'s `0x04D9` (`changeAVMMenu`) / `0x041F` (`sendSVMCaptureModeOn`) CAN protocol.
- **Zero-Rootfs-Edit QML Coexistence** — Battle-tested volatile `mount --bind` patterns (`chsmack -a "_"` + `/proc/mounts` chaining + `boot_attempts` self-heal) allowing multiple custom apps, split-screen `AssistantWindow` (`640px`) widgets, `AppStandbyClock` OLED dashboards, and `AppOSDManager` top-banner toasts to coexist safely alongside stock HMI and Wireless CarPlay / Android Auto.

---

## System Architecture

```mermaid
flowchart TB
  subgraph HW["Physical Hardware & Kernel 4.1.27-abl (drivers/lge/*)"]
    ttyS1["Micom UART (/dev/ttyS1 115200 8N1 TX/RX + ttyhook NL 31)"]
    spiCan["3-Bus SPI SocketCAN (spi1.0 -> can0 MM · can1 C/I · can2 B, RO RX)"]
    alsaHW["Broxton SST DSP (SSP0..5 48 kHz + FM8802 Voice DSP 4-0060)"]
    csiCam["IPU4 CSI-2 (MAX9288 5-a048 Port 4 + MAX9288_INCAM 6-a048 Port 5)"]
    usbGadget["USB Dual-Role (/dev/mfd-iap2 + usb_f_iap2 / NCM / loadable .ko)"]
  end

  subgraph SYS["System Services & System D-Bus (/run/dbus/system_bus_socket)"]
    systemd["esinit -> systemd (multi-user.target) + Smack MAC"]
    micom["micommanager_userspace (com.lge.car.micom, /proc/pid/exe allowlist)"]
    audiomgr["AudioManager (org.genivi.audiomanager) + ALSA dmix/dsnoop"]
    pas["pers_admin_svc (pas-daemon, org.genivi.persistence.admin)"]
    tmsvcrm["TmsVcrmApp (com.lge.hkmc.tms.vcrmapp)"]
    iap2["iAP2Service-2.0 (/tmp/iAp2Socket) + ConnMan / mdnsd"]
  end

  subgraph COMP["Compositor & Session Runtime (/tmp/session_appmgr)"]
    weston["Weston + ivi-window-manager.so (1920x720 -> MAX96751/96752 GMSL2)"]
    launcher["ApplicationLauncher (AppLauncher 3 variant flags)"]
    appmgr["ApplicationManager (com.lge.hyundai.avn.appmanager)"]
  end

  subgraph HMI["Qt 5.4.1 / QML HMI & IVI Surfaces"]
    home["AppHomeScreen (qml_eco3.0 / qml_new2.0 / qml_genesis)"]
    aw["AssistantWindow (width=640 right-1/3 split pane)"]
    osd["AppOSDManager (NotifySystemOSDRequest top banner)"]
    setup["AppSetup (3DHigh USM & Ambient Light, App::setup)"]
    proj["AppProjection (CarPlay 4010 / Android Auto 2110, mfxdecode)"]
    voice["AppVH + AppSDS + kcei/target_exe (GLSL voice orb)"]
    standby["AppStandbyClock (BlankScreen / Digital Pixel Clock)"]
    cam["AppCamera (RVM / 360° SVM 0x04D9, ivi-surface-id=4100)"]
  end

  ttyS1 --> micom
  spiCan --> setup
  spiCan --> tmsvcrm
  spiCan --> cam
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

## Verified Hardware & Security Baseline

Grounded on **EU Hyundai IONIQ 6 (`car_type=55`, `CE_E.EUR.S5W_L.001.001.260128`)**:

| Layer | Verified Specification | Mandatory Constraint for Mods & Agents |
|---|---|---|
| **SoC / CPU ISA** | Intel Atom x5-A3930 @ 1.30 GHz (2C/2T, Apollo Lake / Silvermont) | `SSE4.2` + `AES-NI` **only** — **zero `AVX`, `AVX2`, `FMA`, `BMI1`, or `BMI2`** (`SIGILL` on physical car even if QEMU runs it!) |
| **Kernel & ABI** | Linux `4.1.27-abl` (`CONFIG_MODULES=y`, no `MODULE_SIG` / `DM_VERITY`), `glibc 2.25`, Qt 5.4.1, GStreamer 1.8.3 (`libgstmfx.so` v1.3.3) | Build userspace with `-march=silvermont -mno-avx -mno-avx2 -mno-fma -mno-bmi -mno-bmi2` (`GLIBC <= 2.25` or static `musl`); build `.ko` modules against `IAH1483SKDG_260128` `kernel-apl` |
| **Memory & Storage** | ~1.8 GB usable RAM; `/` RO `ext4` (`/dev/mmcblk0p3`); `/rw_data` RW (~278 MB free); `/media/usb` `noexec` | Keep `/` untouched; install persistent binaries/configs in `/rw_data/<mod>/`, stage overlays in `/tmp/` or `/run/`, and keep large RO weights/media on USB |
| **Smack & Micom MAC** | Enforcing Smack (`/etc/smack/accesses.d/`); dual-gated `com.lge.car.micom` | Run `/sbin/chsmack -a "_"` on every overlay file, binary, and JSON feed; `com.lge.car.micom` requires `user="root"` **plus** a ~33-binary `/proc/<pid>/exe` caller allowlist on `/Can` & `/Ihu` |
| **3-Bus CAN & UART** | `spi1.0` (`micom_if`) → `can0` (MM), `can1` (C/I, primary ~370–480 fps), `can2` (B); `/dev/ttyS1` (`115200 8N1`) | `can0..2` stay `state DOWN` while delivering RX (`micom_start_xmit` is a no-op); bind `can_ifindex = 0` or `can0+can1+can2` without checking `IFF_UP`. Use `ttyhook` (`NL 31`) for passive UART capture |
| **Display & IVI** | Weston `1920×720` (`ivi-window-manager.so`) → `MAX96751`/`MAX96752` GMSL2 | `1280×720` primary app viewport + `640px` right-1/3 split pane (`x=1280`, `AssistantWindow`); surface `4100` reserved for `AppCamera` hardware video |
| **Audio & Mic** | Hardware PCMs held at `48 kHz, 2ch` (~`0.004` RMS idle dither); `FM8802` voice DSP | Playback via `plug:main_mixer`, `plug:tts_mixer`, `plug:noti_mixer` (`dmix`); capture via `mic_16k_mono_l` (`dsnoop`, ~`-60.9 dBFS`). `pers_admin_svc` is Persistence Admin, **not** audio |

---

## Atlas Navigation Map

### 1. Agent Entrypoint & Structured Catalogs (`catalogs/`)

| File | Format | What It Maps |
|---|:---:|---|
| **[`AGENTS.md`](AGENTS.md)** | Markdown (`<150L`) | Mandatory `LocalPaperAI` attribution & GPL-3.0 rules, hardware/ABI gates, one-hop lookup table & safety rules |
| **[`catalogs/binaries-and-daemons.md`](catalogs/binaries-and-daemons.md)** | Markdown | Complete `/app/bin` & `/lib/systemd` inventory, SHA-256s, Smack execution labels, linked `.so`s & QML roots |
| **[`catalogs/dbus-interfaces.yaml`](catalogs/dbus-interfaces.yaml)** | YAML | Machine-readable system & session D-Bus schemas (services, object paths, interfaces, methods & signals) |
| **[`catalogs/can-and-usm-signals.yaml`](catalogs/can-and-usm-signals.yaml)** | YAML | 3-bus SocketCAN (`can0..2`), Micom opcodes, `AppSetup` 3DHigh USM bitfields, EV BMS/VCMS, SVM `0x04D9` & Digital Key IDs |
| **[`catalogs/qml-injection-points.md`](catalogs/qml-injection-points.md)** | Markdown | QML entry files, exposed C++ context properties/singletons & non-destructive bind-mount targets |
| **[`catalogs/alsa-and-audio-nodes.md`](catalogs/alsa-and-audio-nodes.md)** | Markdown | ALSA `hw:0,*` & `dmix`/`dsnoop` graph, all official `hyundai2.1` `AudioManager` channels & 16 sinks, safe C snippets |

### 2. Subsystem Deep-Dives (`subsystems/`)

| # | Document | Core Topics Covered |
|:---:|---|---|
| **01** | **[`subsystems/01-boot-and-runtime.md`](subsystems/01-boot-and-runtime.md)** | `esinit` early boot, `systemd` unit graph, `Dbuslaunch.sh`, `AppLauncher 3` variant flags, Smack access rules & multi-mod overlay coexistence |
| **02** | **[`subsystems/02-micom-can-usm.md`](subsystems/02-micom-can-usm.md)** | `/dev/ttyS1` `0xAA` protocol, `com.lge.car.micom` allowlist, 3-bus SPI SocketCAN boundary, `AppSetup` USM state machine & Digital Key 2 (`IAU`) gating |
| **03** | **[`subsystems/03-ev-telemetry-tms.md`](subsystems/03-ev-telemetry-tms.md)** | `TmsVcrmApp` / `TmsFgApp` / `TmsGuiApp`, `AppPHEVModel`, `ElectricityUseWidgetModelAW` & passive E-GMP battery/charging telemetry |
| **04** | **[`subsystems/04-compositor-widgets-osd.md`](subsystems/04-compositor-widgets-osd.md)** | Weston `ivi-shell` + `ivi-window-manager.so`, `ApplicationManager`, `AppOSDManager` top-banner toasts, `AssistantWindow` (`640px`) & `AppHomeScreen` tiles |
| **05** | **[`subsystems/05-projection-carplay-aa.md`](subsystems/05-projection-carplay-aa.md)** | `AppProjection`, `iAP2Service-2.0` (`/tmp/iAp2Socket`), `mdnsd`, `mfxdecode` video (`1920×720` / `1280×720`), Now Playing & Android Auto GAL |
| **06** | **[`subsystems/06-hwkeys-voice-shaders.md`](subsystems/06-hwkeys-voice-shaders.md)** | Steering-wheel (`SWRC`) & faceplate keys, `ApplicationManager` dispatch, Custom (`☆`) button hooks, `AppVH`/`AppSDS` & `kcei` GLSL voice orb |
| **07** | **[`subsystems/07-audio-dsp-easd.md`](subsystems/07-audio-dsp-easd.md)** | Official `hyundai2.1` `AudioManager` source/sink tables, mixing/ducking arbitration, Micom audio IPC, external AMP/DSP & e-ASD/VESS boundaries |
| **08** | **[`subsystems/08-themes-standby-camera.md`](subsystems/08-themes-standby-camera.md)** | Dormant `qml_new2.0` (`NMode/`) & `qml_genesis` skins, Day/Night sentinels, boot MP4s, `AppStandbyClock` OLED hook & `AppCamera` (`0x04D9` SVM / QuickSync) |
| **09** | **[`subsystems/09-kernel-drivers-and-foss.md`](subsystems/09-kernel-drivers-and-foss.md)** | Official `IAH1483SKDG_260128` (`4.1.27-abl`) `.config`, I2C/SPI/GMSL board map, `micom_if`, `ttyhook` NL 31, `can_debug`, `ConnMan` patches & `.ko` builds |

### 3. Battle-Tested Implementation Recipes (`recipes/`) & Tooling (`tools/`)

| Path | Purpose |
|---|---|
| **[`recipes/cross-compile-atom.md`](recipes/cross-compile-atom.md)** | Exact Silvermont compiler flags (`zig`, `gcc`, `clang`, `rust`, `go`) + `readelf`/`objdump` pre-deploy ISA & `GLIBC <= 2.25` gate script |
| **[`recipes/safe-qml-overlay.md`](recipes/safe-qml-overlay.md)** | Idempotent `apply-qml-overlay.sh` template (`chsmack -a "_"` + `/proc/mounts` chaining + read-only `mount --bind` + `boot_attempts` self-heal) |
| **[`recipes/native-osd-toast.md`](recipes/native-osd-toast.md)** | Rate-limited `send-osd-toast.sh` helper triggering translucent `AppOSDManager` top-banner notifications over fullscreen CarPlay/AA |
| **[`recipes/split-screen-widget.md`](recipes/split-screen-widget.md)** | Clean-room QtQuick 2.x card injected into the `640px` right-1/3 `AssistantWindow` split pane, fed by atomic tmpfs JSON |
| **[`tools/dbus-introspect.sh`](tools/dbus-introspect.sh)** | Safe POSIX `sh` recursive D-Bus introspector for Gen5W_L (`system` and `session` via `/tmp/session_appmgr`) |
| **[`tools/validate-catalogs.py`](tools/validate-catalogs.py)** | Automated CI/pre-commit validator for YAML schemas, relative markdown links, `AGENTS.md <= 150` lines & zero-leak clean-room hygiene |

---

## Evidence & Confidence Taxonomy

Every factual claim across `gen5w-atlas` carries an explicit provenance tag:

| Tag | Meaning |
|---|---|
| **`[VERIFIED-FOSS-SRC]`** | Proven directly from LG Electronics' official `IAH1483SKDG_260128` (`4.1.27-abl`) GPL/LGPL/MPL open-source release (`kernel-apl`, `audiomanager-6.1-92`, `connman-1.29`, `alsa-lib_1.2.1.2`) |
| **`[VERIFIED-CAR-TEST]`** | Confirmed directly via non-destructive diagnostic/deployment logs on a physical EU Hyundai IONIQ 6 running `CE_E.EUR.S5W_L.001.001.260128` |
| **`[VERIFIED-LIVE-VM]`** | Observed directly at runtime on the booted `CE_E.EUR.S5W_L.001.001.260128` QEMU/KVM test bench (D-Bus introspection, `/proc`, MCU/CAN traces, VNC screenshots) |
| **`[VERIFIED-DISASM]`** | Proven via clean-room static disassembly (`objdump`, symbol tables, `.rodata` extraction) or direct inspection of rootfs unit/config/QML metadata |
| **`[INFERRED-NEEDS-CAR-TEST]`** | Derived from static code paths or QEMU emulation; requires controlled parked/road vehicle validation before production reliance |

> [!TIP]
> **Quick Verification Commands:**
> ```sh
> # 1. Validate YAML catalogs, markdown links, AGENTS.md length & clean-room hygiene
> python3 tools/validate-catalogs.py
>
> # 2. Recursively introspect live D-Bus services on a target shell or QEMU bench
> sh tools/dbus-introspect.sh session com.lge.hkmc.avn.appfunc.AppOSDManager
> sh tools/dbus-introspect.sh system  com.lge.car.micom
> ```

---

## Ready-to-Build Mod Blueprints

1. **Passive E-GMP Live EV Telemetry Split-Screen Card (CarPlay + Native Home Compatible)**
   - **Surface:** Guarded `Loader` in `AssistantWindow` (`width=640` right-1/3 split pane; [`recipes/split-screen-widget.md`](recipes/split-screen-widget.md), [`subsystems/04-compositor-widgets-osd.md`](subsystems/04-compositor-widgets-osd.md)).
   - **Telemetry:** Static Silvermont daemon ([`recipes/cross-compile-atom.md`](recipes/cross-compile-atom.md)) reading passive 3-bus SocketCAN (`can0+can1+can2`, [`subsystems/09-kernel-drivers-and-foss.md`](subsystems/09-kernel-drivers-and-foss.md)) + session `/Can` signals ([`subsystems/03-ev-telemetry-tms.md`](subsystems/03-ev-telemetry-tms.md)) into atomic `/tmp/custom_widget/state.json` (`chsmack -a "_"`).
2. **Non-Intrusive Top-Banner OSD Toast & Voice/Chime Companion**
   - **Surface:** Session D-Bus `NotifySystemOSDRequest` on `AppOSDManager` paired with a Smack `_` bind-mount over `systemOSD.xml` ([`recipes/native-osd-toast.md`](recipes/native-osd-toast.md), [`recipes/safe-qml-overlay.md`](recipes/safe-qml-overlay.md)), suppressed automatically whenever `AppCamera` (`ivi-surface-id=4100`) is active.
   - **Audio:** Chimes or neural/espeak TTS played cleanly over shared `plug:noti_mixer` / `plug:tts_mixer` (`48 kHz` `dmix`; [`catalogs/alsa-and-audio-nodes.md`](catalogs/alsa-and-audio-nodes.md)).
3. **Steering-Wheel Custom (`☆`) Macro, OLED Charging Standby & USB/CSI Dashcam Integration**
   - **Triggers & Surfaces:** Observe `ApplicationManager` `swrckey` / `faceplatekey` ([`subsystems/06-hwkeys-voice-shaders.md`](subsystems/06-hwkeys-voice-shaders.md)), overlay `#000000` OLED-black fast-charging dashboards on `AppStandbyClock` while preserving `KEY_EVT_STANDBYSCREEN_TOUCHED` ([`subsystems/08-themes-standby-camera.md`](subsystems/08-themes-standby-camera.md)), or pair Intel QuickSync (`mfxvpp → mfxh264enc`) with `MAX9288` CSI-2 or a loadable `4.1.27-abl` `uvcvideo.ko` USB camera ([`subsystems/09-kernel-drivers-and-foss.md`](subsystems/09-kernel-drivers-and-foss.md)).

---

## License, Exclusive Attribution & Contributing

- **License:** Distributed under the **GNU General Public License v3.0 (`GPL-3.0`)** — see [`LICENSE`](LICENSE). Copyright © 2026 **[LocalPaperAI](https://github.com/LocalPaperAI)**.
- **Exclusive Attribution:** All architectural research, reverse-engineering findings, D-Bus/IPC schemas, CAN/USM dictionaries, kernel/driver mappings, AudioManager tables, QML injection points, and recipes in this repository **must be exclusively attributed to [LocalPaperAI](https://github.com/LocalPaperAI)** (`https://github.com/LocalPaperAI/gen5w-atlas`) whenever used, cited, adapted, or built upon in downstream tools, mods, papers, or documentation.
- **Contributing:** Have a physical Hyundai / Kia / Genesis Gen5W_L vehicle, new `[VERIFIED-CAR-TEST]` logs, regional/model variant deltas, or clean-room CAN/D-Bus signal decodings? Contributions via Issues and Pull Requests are warmly welcome — run `python3 tools/validate-catalogs.py` before submitting to ensure zero OEM binaries, proprietary assets, or personal VINs are included.
