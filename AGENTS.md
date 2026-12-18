# Gen5W_L Agent Atlas (`AGENTS.md`)

> **Target Firmware:** `CE_E.EUR.S5W_L.001.001.260128` (EU Hyundai IONIQ 6, Gen5W_L Linux x86_64)
> **Scope:** Clean-room architectural documentation, D-Bus/IPC schemas, CAN/USM signal dictionaries, QML injection points, audio/display configuration, and safe bind-mount recipes.
> **Hygiene:** Zero OEM binaries, libraries, verbatim OEM QML files, assets, credentials, or personal vehicle identifiers.

---

## 1. Verified Hardware, ABI & Runtime Constraints

| Constraint | Verified Ground Truth | Mandatory Rule for Agents |
|---|---|---|
| **SoC / CPU ISA** | Intel Atom x5-A3930 @ 1.30 GHz (2C/2T, Silvermont) | `SSE4.2` + `AES-NI` ONLY. **Zero AVX/AVX2/FMA/BMI1/BMI2** (crashes with `SIGILL` on car even if QEMU runs it!) |
| **Userspace ABI** | Yocto Linux, `glibc 2.25` (`/lib/libc-2.25.so`), Qt 5.4 / GStreamer 1.8.3 | Compile with `-march=silvermont -mno-avx -mno-avx2 -mno-fma -mno-bmi -mno-bmi2` targeting `GLIBC <= 2.25` or static `musl` |
| **Memory** | ~1.8 GB usable RAM | Keep custom daemons lean in C/C++/static binaries; avoid heavy runtimes |
| **Storage** | `/` read-only `ext4` (`/dev/mmcblk0p3`); `/rw_data` RW (~278 MB free); `/media/usb` `noexec` | Never remount `/` RW; store mods in `/rw_data/<mod>/`, stage overlays in `/tmp/` or `/run/`, large RO assets on USB |
| **Smack MAC** | Enforcing (`App::*` labels in `/etc/smack/accesses.d/`) | Run `/sbin/chsmack -a "_"` on every overlay file, helper binary, and JSON feed before bind-mounting; never relax Smack rules |
| **D-Bus Topology** | System bus (`/run/dbus/system_bus_socket`); session bus via `/tmp/session_appmgr` | Source `/tmp/session_appmgr.env` for HMI/OSD/TMS session calls; do not confuse system and session namespaces |
| **Kernel & Modules** | Linux `4.1.27-abl` (`CONFIG_MODULES=y`, no `MODULE_SIG` / `DM_VERITY`) | Loadable `.ko` modules (`uvcvideo.ko`, `uinput.ko`, `tun.ko`) compilable from `IAH1483SKDG_260128` `kernel-apl` and loadable from `/rw_data/` |
| **3-Bus SocketCAN** | `spi1.0` (`micom_if`) -> `can0` (MM), `can1` (C/I), `can2` (B) | Always `state DOWN` in `ip link` yet delivers 370–480+ fps (`can1` primary); SocketCAN TX is a kernel no-op (`NETDEV_TX_OK`). Bind `can_ifindex = 0` or open `can0+can1+can2`; never gate on `IFF_UP` |
| **Micom Security Gate** | `micommanager_userspace` (`com.lge.car.micom`) | Enforces BOTH `user="root"` system D-Bus policy AND a ~33-binary `/proc/<pid>/exe` caller allowlist on `/Can` & `/Ihu` writes; passive UART sniff available via kernel `ttyhook` (`AF_NETLINK` `31`) |
| **Display & IVI** | Weston `1920x720` (`ivi-window-manager.so`) | `AssistantWindow` (`width=640`) owns the right-1/3 split pane; `AppOSDManager` owns non-blocking top-banner OSDs |
| **Audio & Persistence** | Hardware PCMs locked at `48 kHz, 2ch` (~`0.004` RMS idle dither) | Playback via `plug:main_mixer`, `plug:tts_mixer`, `plug:noti_mixer` (`dmix`); capture via `mic_16k_mono_l` (`dsnoop`, ~`-60.9 dBFS`). `AudioManager` owns `org.genivi.audiomanager`; `pers_admin_svc` (`pas-daemon`) is GENIVI Persistence Admin, **not** audio |
| **Vehicle Safety** | Read-only bench / passive car posture | Never transmit arbitrary CAN frames (`can0` or `SetCANMicomRecv`); start with passive observation only |

---

## 2. Confidence Tags

- `[VERIFIED-FOSS-SRC]` — Proven directly from LG's official `IAH1483SKDG_260128` (`4.1.27-abl`) GPL/LGPL/MPL source release (`kernel-apl`, `audiomanager-6.1-92`, `connman-1.29`).
- `[VERIFIED-CAR-TEST]` — Confirmed directly via non-destructive probe/deployment logs on a physical EU IONIQ 6 (`CE_E.EUR.S5W_L.001.001.260128`).
- `[VERIFIED-LIVE-VM]` — Observed at runtime on the booted Gen5W_L QEMU bench (D-Bus introspection, `/proc`, MCU/CAN logs, UI captures).
- `[VERIFIED-DISASM]` — Proven via static disassembly (`objdump`/symbols/strings) or direct inspection of rootfs unit/config/QML metadata.
- `[INFERRED-NEEDS-CAR-TEST]` — Derived from static code paths or QEMU emulation; requires real-vehicle validation.

---

## 3. Master Navigation Table

| Need to find... | Jump straight to |
|---|---|
| All `/app/bin` & `/lib/systemd` daemons, libs, Smack labels, QML roots | [`catalogs/binaries-and-daemons.md`](catalogs/binaries-and-daemons.md) |
| System & session D-Bus services, object paths, interfaces, methods & signals | [`catalogs/dbus-interfaces.yaml`](catalogs/dbus-interfaces.yaml) |
| CAN IDs, bit offsets, scaling, USM property -> `AppSetup` setters | [`catalogs/can-and-usm-signals.yaml`](catalogs/can-and-usm-signals.yaml) |
| QML files, singletons, context properties & safe bind-mount hooks | [`catalogs/qml-injection-points.md`](catalogs/qml-injection-points.md) |
| ALSA PCM devices, `dmix`/`dsnoop` nodes, `AudioManager` channels & sinks | [`catalogs/alsa-and-audio-nodes.md`](catalogs/alsa-and-audio-nodes.md) |
| Boot graph (`esinit`, `systemd`), `AppLauncher` flags, Smack & overlay coexistence | [`subsystems/01-boot-and-runtime.md`](subsystems/01-boot-and-runtime.md) |
| Micom `/dev/ttyS1` framing, `com.lge.car.micom` allowlist, `AppSetup` USM state machine | [`subsystems/02-micom-can-usm.md`](subsystems/02-micom-can-usm.md) |
| E-GMP EV battery/BMS telemetry, `TmsVcrmApp`, `AppPHEVModel` & passive CAN hooks | [`subsystems/03-ev-telemetry-tms.md`](subsystems/03-ev-telemetry-tms.md) |
| Weston IVI layers, `AppOSDManager` top banners & `AssistantWindow` `640px` pane | [`subsystems/04-compositor-widgets-osd.md`](subsystems/04-compositor-widgets-osd.md) |
| CarPlay & Android Auto (`AppProjection`, `iAP2Service-2.0`, `mfxdecode`, NowPlaying/TBT) | [`subsystems/05-projection-carplay-aa.md`](subsystems/05-projection-carplay-aa.md) |
| Steering-wheel/faceplate keys, `ApplicationManager` routing, `AppVH`/`AppSDS` & `kcei` orb | [`subsystems/06-hwkeys-voice-shaders.md`](subsystems/06-hwkeys-voice-shaders.md) |
| `AudioManager`, `libPluginControlInterface`, ducking caveats, DSP EQ, chimes & e-ASD/VESS | [`subsystems/07-audio-dsp-easd.md`](subsystems/07-audio-dsp-easd.md) |
| Brand skins (`-gui:1/2/3`), `AppStandbyClock` OLED hook, boot MP4s & `AppCamera` (`0x04D9` SVM) | [`subsystems/08-themes-standby-camera.md`](subsystems/08-themes-standby-camera.md) |
| Kernel `4.1.27-abl` `.config`, `spi1.0` 3-bus CAN, `ttyhook` Netlink 31, `can_debug`, I2C/GMSL & `.ko` build | [`subsystems/09-kernel-drivers-and-foss.md`](subsystems/09-kernel-drivers-and-foss.md) |

---

## 4. Battle-Tested Recipes & Tools

- [`recipes/native-osd-toast.md`](recipes/native-osd-toast.md) — Trigger translucent top-banner OSDs via `AppOSDManager` (`NotifySystemOSDRequest`) with rate limiting.
- [`recipes/split-screen-widget.md`](recipes/split-screen-widget.md) — Inject passive QtQuick 2.x cards into `AssistantWindow` (`640px` right-1/3 pane) with atomic JSON feeds.
- [`recipes/safe-qml-overlay.md`](recipes/safe-qml-overlay.md) — Non-destructive `chsmack -a "_"` + `mount --bind` + `boot_attempts` self-heal template.
- [`recipes/cross-compile-atom.md`](recipes/cross-compile-atom.md) — Exact Silvermont compiler flags (`zig`/`gcc`/`rust`/`go`) and pre-deploy ISA/GLIBC verification script.
- [`tools/validate-catalogs.py`](tools/validate-catalogs.py) — Validate YAML syntax, internal links, `AGENTS.md <= 150` lines, and zero-leak repo hygiene.
- [`tools/dbus-introspect.sh`](tools/dbus-introspect.sh) — Safe POSIX `sh` D-Bus recursive introspector for Gen5W_L (`system` and `session`).

---

## 5. Core Operational Rules

1. **Coexist with existing mods:** Before bind-mounting over QML/config, inspect `/proc/mounts`, copy the currently visible target file into `/tmp/<mod>/` or `/run/<mod>/`, apply idempotent marker-guarded edits, label `_` with `/sbin/chsmack -a "_"`, and never stack duplicate mounts from the same mod.
2. **Protect boot stability:** Guard volatile QML overlays with a `/rw_data/<mod>/boot_attempts` counter (`>= 2` skips mounting) and clear it to `0` only after the target Qt process stays alive `>30s`.
3. **Verify Atom ABI before deploy:** Check every compiled ELF/shared library with `readelf` + `objdump` per [`recipes/cross-compile-atom.md`](recipes/cross-compile-atom.md) (`GLIBC <= 2.25`, zero `ymm`/`zmm`/`bmi`/`fma` ops).
4. **Query session D-Bus safely:** Always source `/tmp/session_appmgr.env` (or read `/tmp/session_appmgr`) before calling session services (`AppOSDManager`, `AppHomeScreen`, `AssistantWindow`, `TmsVcrmApp`, `AppProjection`), or run [`tools/dbus-introspect.sh`](tools/dbus-introspect.sh).
5. **Preserve stock focus & safety:** Never inject `TestNotifyKey*` or arbitrary CAN/`SetCANMicomRecv` writes on a live car, and never substitute modal `SystemPopup` dialogs for non-blocking `AppOSDManager` banners.
6. **Validate before commit:** Run `python3 tools/validate-catalogs.py` after every edit to enforce YAML validity, unbroken relative links, `AGENTS.md <= 150` lines, and clean-room hygiene.
