# Gen5W_L Agent Atlas (`AGENTS.md`)

> **Target Firmware:** `CE_E.EUR.S5W_L.001.001.260128` (EU Hyundai IONIQ 6, Gen5W_L Linux x86_64)
> **Scope:** Clean-room architectural documentation, D-Bus/IPC schemas, CAN/USM signal dictionaries, QML injection points, audio/display configuration, and safe bind-mount recipes.
> **Hygiene:** Zero OEM binaries, libraries, verbatim OEM QML files, assets, credentials, or personal vehicle identifiers.

---

## 1. Verified Hardware & ABI Constraints (Real Car Ground Truth)

| Constraint | Value | Rule for Agents |
|---|---|---|
| **SoC / CPU** | Intel Atom x5-A3930 @ 1.30 GHz (2C/2T, Silvermont) | `SSE4.2` + `AES-NI` ONLY. **NO AVX, AVX2, FMA, BMI1/BMI2** (`SIGILL` on real car even if QEMU runs it!) |
| **Userspace ABI** | Yocto Linux, `glibc 2.25` | Compile with `-march=silvermont -mno-avx -mno-avx2 -mno-fma -mno-bmi -mno-bmi2` targeting `GLIBC <= 2.25` or static `musl` |
| **Memory** | ~1.8 GB usable RAM | Keep daemons lean; prefer C/C++ or lightweight scripts over heavy runtimes |
| **Storage** | `/` read-only `ext4`; `/rw_data` persistent RW (~278 MB free) | Small binaries/scripts in `/rw_data/`; large read-only assets on `/media/usb/...` (mounted `noexec`) |
| **Audio** | Hardware ALSA PCMs held open at `48 kHz, 2ch` (idle dither ~`0.004` RMS) | Route custom playback via ALSA `dmix` (`plug:main_mixer`, `plug:tts_mixer`, `plug:noti_mixer`); capture via `mic_16k_mono_l` (idle ~`-60.9 dBFS`) |
| **Smack MAC** | Enforcing on UNECE firmware | Set floor label `chsmack -a "_"` on custom read-only overlay files before volatile `mount --bind` |

---

## 2. Confidence Tags

- `[VERIFIED-LIVE-VM]` — Observed at runtime on the live Gen5W QEMU/KVM bench (D-Bus introspection, `/proc`, MCU/CAN logs, UI screenshots).
- `[VERIFIED-DISASM]` — Proven via static disassembly (`objdump`/symbols/strings) or direct inspection of rootfs unit/config/QML metadata.
- `[INFERRED-NEEDS-CAR-TEST]` — Derived from static code paths or QEMU emulation; requires real-vehicle validation.

---

## 3. Master Navigation Table

| Need to find... | Jump straight to |
|---|---|
| All `/app/bin` & `/lib/systemd` daemons, libs, D-Bus names, QML roots | [`catalogs/binaries-and-daemons.md`](catalogs/binaries-and-daemons.md) |
| D-Bus services, object paths, interfaces, methods & signals | [`catalogs/dbus-interfaces.yaml`](catalogs/dbus-interfaces.yaml) |
| CAN IDs, bit offsets, scaling, USM property -> `AppSetup` setters | [`catalogs/can-and-usm-signals.yaml`](catalogs/can-and-usm-signals.yaml) |
| QML files, singletons, context properties & safe bind-mount hooks | [`catalogs/qml-injection-points.md`](catalogs/qml-injection-points.md) |
| ALSA PCM devices, `dmix` nodes, capture inputs, AudioManager streams | [`catalogs/alsa-and-audio-nodes.md`](catalogs/alsa-and-audio-nodes.md) |
| Boot graph, `systemd`, Smack labels & mod overlay layering | [`subsystems/01-boot-and-runtime.md`](subsystems/01-boot-and-runtime.md) |
| Micom `/dev/ttyS1` framing, `com.lge.car.micom`, `AppSetup` state machine | [`subsystems/02-micom-can-usm.md`](subsystems/02-micom-can-usm.md) |
| Hidden E-GMP EV battery/BMS telemetry & TMS daemons | [`subsystems/03-ev-telemetry-tms.md`](subsystems/03-ev-telemetry-tms.md) |
| Compositor, global OSD toasts (`AppOSDManager`) & split-screen widgets | [`subsystems/04-compositor-widgets-osd.md`](subsystems/04-compositor-widgets-osd.md) |
| CarPlay & Android Auto (`AppProjection`, `iAP2Service-2.0`, NowPlaying/TBT) | [`subsystems/05-projection-carplay-aa.md`](subsystems/05-projection-carplay-aa.md) |
| Steering-wheel keys, Voice/`☆` hooks, `AppSDS` & `kcei` GLSL orb | [`subsystems/06-hwkeys-voice-shaders.md`](subsystems/06-hwkeys-voice-shaders.md) |
| AudioManager, `pas-daemon`, ducking, DSP EQ, chimes & e-ASD | [`subsystems/07-audio-dsp-easd.md`](subsystems/07-audio-dsp-easd.md) |
| Brand themes, `AppStandbyClock`, boot MP4s & `AppCamera` V4L2/GStreamer | [`subsystems/08-themes-standby-camera.md`](subsystems/08-themes-standby-camera.md) |

---

## 4. Battle-Tested Recipes & Tools

- [`recipes/native-osd-toast.md`](recipes/native-osd-toast.md) — Trigger native translucent top-banner OSD popups over any app (including CarPlay).
- [`recipes/split-screen-widget.md`](recipes/split-screen-widget.md) — Inject custom right-1/3 split-screen widgets.
- [`recipes/safe-qml-overlay.md`](recipes/safe-qml-overlay.md) — Non-destructive `chsmack -a "_"` + `mount --bind` + self-heal template.
- [`recipes/cross-compile-atom.md`](recipes/cross-compile-atom.md) — Exact compiler flags & ISA/GLIBC verification for Atom x5-A3930.
- [`tools/validate-catalogs.py`](tools/validate-catalogs.py) — Validate YAML/JSON catalogs, cross-links, and zero-leak hygiene.
- [`tools/dbus-introspect.sh`](tools/dbus-introspect.sh) — Safe on-target D-Bus service/object/interface dumper.
