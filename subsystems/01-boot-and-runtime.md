# Boot and Runtime Architecture

**Target:** `CE_E.EUR.S5W_L.001.001.260128`, EU IONIQ 6 Gen5W_L. Findings below distinguish extracted firmware/runtime observations from interpretations. No OEM binary or verbatim OEM QML is included. [VERIFIED-LIVE-VM]

## Boot path and service dependencies

`esinit` is the early userspace script: it mounts `/proc`, `/sys`, `/run`, and `/tmp`, waits briefly for MICOM SPI validation (up to ten 300-ms polls), derives hardware/product variant values, prepares the Weston logo/runtime directories, and launches Weston asynchronously unless the SPI validation failure marker remains. The later systemd units are enabled through `multi-user.target.wants`; their declared `After=`/`Requires=` relationships, rather than a single strict serial boot sequence, define the ordering shown below. [VERIFIED-DISASM]

```mermaid
flowchart TD
  kernel[Kernel / init] --> esinit[esinit: proc/sysfs/tmpfs, MICOM SPI, variant]
  esinit --> weston[Weston spawned asynchronously]
  esinit --> systemd[systemd multi-user.target]
  systemd --> dbus[dbus.service: system bus]
  systemd --> micom[dbus-com.lge.car.micom.service\nmicommanager_userspace]
  systemd --> pas[pas-daemon.service]
  systemd --> usb[usb-automount.service]
  dbus --> session[Dbuslaunch.service\ncreates session bus files]
  micom --> session
  session --> appL[ApplicationLauncher.service\nAppLauncher.sh → AppLauncher 3]
  pas --> appL
  micom --> appL
  micom --> audio[AudioManager.service]
  micom --> iap[carplay_iAP2.service\niAP2Service-2.0]
  usb --> iap
  iap --> appL
  micom --> mdns[carplay_mdnsd.service\nmdnsd]
  session --> media[MediaBrowser.service]
  appL --> tm[TimeManager.service]
  pas --> tm
  appL --> appmgr[ApplicationManager + managed apps]
```

`Dbuslaunch.service` is a oneshot with `RemainAfterExit=true`, ordered after `micom.service` (not a declared dependency on Weston or the system D-Bus in this unit). `Dbuslaunch.sh` removes stale session bus address/environment files, starts `dbus-daemon --session --print-address --fork`, writes its address to `/tmp/session_appmgr`, then exports it as `DBUS_SESSION_BUS_ADDRESS` in `/tmp/session_appmgr.env`. `ApplicationLauncher.service` is a oneshot, `RemainAfterExit=true`; it has `After=Dbuslaunch.service dbus-com.lge.car.micom.service pas-daemon.service`, requires the MICOM D-Bus unit, and imports the session environment. `AppLauncher.sh` sets Qt/Wayland and loader environment and backgrounds `/app/bin/AppLauncher 3`. [VERIFIED-DISASM]

The `dbus-com.lge.car.micom.service` is `Type=dbus`, requires and follows system `dbus.service` and `dlt.service`, and starts `/app/bin/micommanager_userspace`, claiming `com.lge.car.micom`. `AudioManager.service` requires/follows this MICOM service and restarts its AudioManager process on failure. `carplay_iAP2.service` requires/follows MICOM and USB automount and is explicitly `Before=ApplicationLauncher.service`; its `ExecStartPre` is `/etc/iap2_mod.sh`. `carplay_mdnsd.service` requires/follows MICOM. [VERIFIED-DISASM]

`MediaBrowser.service` requires/follows Dbuslaunch, loads `/tmp/session_appmgr.env`, starts `/app/bin/MediaBrowser`, and restarts on failure. `TimeManager.service` requires system D-Bus and `pas-daemon`, is ordered after ApplicationLauncher and PAS, and starts `/lib/systemd/scripts/setup_timemanager.sh`. The apparent `After=ApplicationLauncher` while `ApplicationLauncher.service` has `After=Dbuslaunch` gives the session-bus/application ordering; `Requires=` does not imply a particular ordering unless paired with `After=`. [VERIFIED-DISASM]

Weston should not be modeled as a systemd unit dependency based on the inspected configuration: `esinit` launches `/usr/bin/weston --tty=1` in the background after creating `/run/wayland` and `/run/user/root`. Launcher environment sets `QT_QPA_PLATFORM=wayland` and `XDG_RUNTIME_DIR=/var/run/user/root` (which aliases/relates to the runtime directory in the live environment); this is a startup race boundary worth observing when adding a volatile UI overlay. [VERIFIED-DISASM]

## System and session D-Bus

The system bus is configured by `dbus.service` using `dbus-daemon --system --address=systemd: --nofork --nopidfile --systemd-activation`; the conventional live socket is `/run/dbus/system_bus_socket`. MICOM is a system-bus service name: `com.lge.car.micom`. [VERIFIED-DISASM]

The application session bus is a separate bus created by `Dbuslaunch.sh`. Its address and environment are communicated through `/tmp/session_appmgr` and `/tmp/session_appmgr.env`, respectively; `ApplicationLauncher`, `MediaBrowser`, and other session clients consume that environment. Do not confuse session-bus discovery with system-bus service activation. [VERIFIED-DISASM]

## AppLauncher and process supervision

`/app/bin/AppLauncher.sh` runs `/app/bin/AppLauncher 3` in the background after setting `QV4_MM_MAX_CHUNK_SIZE=16384`, `LD_LIBRARY_PATH=/app/lib:/navi/navi/Lib`, `LD_PRELOAD=/usr/lib/libEGL.so.1`, `XDG_RUNTIME_DIR`, `QT_QPA_PLATFORM=wayland`, and the QV4 interpreter options. Its systemd wrapper is one-shot and remains active after the shell exits; it does not itself restart AppLauncher. AppLauncher is the process supervisor/loader for configured application groups: a live VM process listing showed `/app/bin/AppLauncher 3` and child app processes (`ApplicationManager`, `AppHomeScreen`, `AppCamera`, `AppStandbyClock`) with a common generated option vector. [VERIFIED-LIVE-VM]

Static strings in `/app/bin/AppLauncher` include `/rw_data/applaunch-config.json`, `/app/bin/CarOption.csv`, and option format strings. The process-observed options and strings establish the existence/values, not full semantics for every vendor-specific field; meanings below are intentionally conservative. [VERIFIED-DISASM]

| Flag | What is supportably known |
|---|---|
| `-cv:N` | Car/variant configuration integer; observed `5`. [VERIFIED-LIVE-VM] |
| `-vv:N` | Vehicle variant/config integer; observed `55`. [VERIFIED-LIVE-VM] |
| `-sv:N` | Software/vehicle setting integer; observed `6259`. [VERIFIED-LIVE-VM] |
| `-dt:N` | Device/type configuration integer; observed `4`. [VERIFIED-LIVE-VM] |
| `-l:N` | Language selector; observed `3`. [VERIFIED-LIVE-VM] |
| `-ck:N`, `-pp:N`, `-usm:N` | Additional config/USM selectors; observed `0`, `3`, `1`; exact expansions are not established here. [VERIFIED-LIVE-VM] |
| `-et:N`, `-pt:N`, `-by:N`, `-pi:N`, `-pf:N` | Additional configuration selectors; observed `8`, `128`, `0`, `3`, `0`; exact expansions are not established here. [VERIFIED-LIVE-VM] |
| `-cbp:N`, `-asvr:N`, `-gui:N`, `-sc:N`, `-vc:N`, `-kt:N` | Platform/GUI/config selectors; observed `1`, `0`, `3`, `1`, `65`, `0`; do not infer user-facing meaning from abbreviations alone. [VERIFIED-LIVE-VM] |
| `-dn:N`, `-nm:N`, `-p2s2:N`, `-ke:VALUE`, `-pvv:VALUE` | Further platform/model/variant selectors; observed `0`, `0`, `1`, `new`, `0x37`. [VERIFIED-LIVE-VM] |
| `-os:N`, `-osr:N`, `-un:N`, `-er:N`, `-is:N`, `-isa:N`, `-isrcv:N` | Additional option-vector fields; observed `1`, `9`, `1`, `0`, `1`, `0`, `0`. [VERIFIED-LIVE-VM] |
| `-pitch:WxH`, `-evm:N`, `-mp:N`, `-cnt:N` | Dimension/tuning and mode/count fields; observed `0.1521x0.1521`, `0`, `1`, and process-dependent counts. [VERIFIED-LIVE-VM] |
| `-l`, `-cv`, `-vv`, etc. | Binary format strings prove they are generated argument keys; a numeric suffix/placeholder is not a CLI help description. [VERIFIED-DISASM] |

Additional format strings recovered statically include `-pt`, `-cbp`, `-ecpt`, `-asvr`, `-evm`, `-mp`, `-isa`, `-isrcv`, `-pitch`, and related flags. Their configuration role/meaning must be confirmed by tracing parser reads and consumers; avoid changing vehicle/profile fields as a generic extension technique. [VERIFIED-DISASM]

## Smack compatibility topology (read-only guidance)

Smack is enforcing in the target context. OEM executable labels use the `App::*` namespace, with explicit policy rules in `/etc/smack/accesses.d/`. The `floor` policy grants `_` (the floor label) only enumerated access to application labels; app-specific files grant narrowly scoped cross-app and data permissions. For example, `home` can reach selected app labels and `Data::commonphev`; `micommanager` is permitted to communicate with a broad set of app labels and `System::micominterface`; `projection` has `System::iap20` and `System::i2c-1` access; `setup` can access USM/common data labels. This is a compatibility map, not a bypass recipe. [VERIFIED-DISASM]

| Subject / object | Observed policy or role | Extension implication |
|---|---|---|
| `_` → `App::*` | `floor` file lists individual app labels with `rwx---`; floor rules are not blanket permission for every operation. [VERIFIED-DISASM] | Label overlay source files `_` with `/sbin/chsmack -a "_"` before bind mounting so normal app subjects can read them under the floor rules. [VERIFIED-LIVE-VM] |
| `App::home` | Has `App::*` relations plus selected data labels in `accesses.d/home`. [VERIFIED-DISASM] | A successful root shell does not mean a differently labeled UI process can read its payload. [INFERRED-NEEDS-CAR-TEST] |
| `App::micommanager` | Accesses `System::micominterface`, MICOM logs and multiple application labels. [VERIFIED-DISASM] | Keep custom helper binaries/scripts floor-labeled; do not relabel an OEM daemon or broaden the policy. [VERIFIED-DISASM] |
| `App::projection` | Explicit `System::iap20` and `System::i2c-1` entries. [VERIFIED-DISASM] | IPC/device access remains subject to each source label and rule; bind mount alone does not grant capabilities. [VERIFIED-DISASM] |
| `App::manager`, `App::setup` | Manager cross-app entries; setup also has explicit Data labels. [VERIFIED-DISASM] | Prefer existing sanctioned IPC and data interfaces over direct access to private app state. [INFERRED-NEEDS-CAR-TEST] |

`/etc/smack_setup.sh` recursively applies the floor label to `/rw_data` and `/media/usb` in its compatibility branch, then applies transmute behavior. The intended extension pattern therefore labels custom overlay files as `_` explicitly (`/sbin/chsmack -a "_"`) before mounting; relying on host-side ownership/mode or a parent directory label is insufficient evidence of the resulting inode label. Do not edit access rules, weaken Smack, or relabel protected OEM files. [VERIFIED-DISASM]

## Storage and overlay coexistence

The root filesystem is `/dev/mmcblk0p3` mounted read-only ext4 in the observed VM; writable mutable application data lives under `/rw_data`, alongside `/log_data` and other storage. The live `/rw_data` inventory includes `app_data`, `ioniqapp`, `luce`, and `sinon`-related payloads (the `sinon` deployment may use a nested path rather than a top-level `sinon` directory). Keep persistent payload/source and systemd drop-in assets under an owned `/rw_data/<project>/` namespace; stage active replacements in `/run/<project>/` (tmpfs), not the read-only root. [VERIFIED-LIVE-VM]

A live `luce` start script documents a volatile, bind-mounted composition of `/etc/asound.conf`, AppSetup QML, and AppHomeScreen QML; its design explicitly allows stacking with `ioniqApp` and has a post-boot self-heal for a late overlay. The `ioniqapp` directory contains `bin`, `qml`, `home`, `ui`, and `systemd` subtrees. These are independent payload namespaces, not a supported “last writer wins” mechanism for the same destination. [VERIFIED-LIVE-VM]

Race-safe overlay coexistence pattern: (1) keep immutable source files in distinct project directories under `/rw_data`; (2) copy/materialize a specific chosen revision under `/run/<project>`; (3) set each mounted file's Smack label to `_`; (4) validate destination existence and expected baseline/hash; (5) coordinate one mount owner per destination and a deterministic order after the owning service creates/opens its files; (6) use explicit stacked source composition when two features need the same QML file, rather than mounting competing copies; (7) verify `/proc/mounts` and service logs after attachment; (8) unmount only mounts owned by that feature on stop. The examples describe volatile and reversible bind overlays only; they do not instruct persistent rootfs modification. [VERIFIED-LIVE-VM]

The `luce` unit pattern observed in the live payload uses `Type=forking`, a PID file under `/run/luce`, environment variables pointing to `/rw_data/luce`, `Restart=on-failure`, and a `Before=AppManager.service multi-user.target` ordering. That is an example of a project-owned service lifecycle, not proof that every `ioniqapp` or `sinon` unit is enabled/ordered identically. [VERIFIED-LIVE-VM]

## Catalog Extract

| Component | Unit / path | Smack label | D-Bus name / topology | Evidence |
|---|---|---|---|---|
| Early init + compositor | `/lib/systemd/esinit`; launches `/usr/bin/weston` | script label unavailable in rootfs metadata; custom payloads should use `_` | none identified | [VERIFIED-DISASM] |
| System D-Bus | `dbus.service`; `/run/dbus/system_bus_socket` | system daemon | `org.freedesktop.DBus` system bus | [VERIFIED-DISASM] |
| Session-bus bootstrap | `Dbuslaunch.service`; `/app/bin/Dbuslaunch.sh` | script label unavailable in rootfs metadata | address `/tmp/session_appmgr`; environment `/tmp/session_appmgr.env` | [VERIFIED-DISASM] |
| MICOM manager | `dbus-com.lge.car.micom.service`; `/app/bin/micommanager_userspace` | `App::micommanager` policy domain | `com.lge.car.micom` | [VERIFIED-DISASM] |
| App supervisor | `ApplicationLauncher.service`; `/app/bin/AppLauncher.sh` → `AppLauncher 3` | supervisor label not established; launched apps use app-specific domains | loads session environment | [VERIFIED-LIVE-VM] |
| Audio manager | `AudioManager.service`; `/usr/bin/AudioManager` | not established by reviewed metadata | requires MICOM service | [VERIFIED-DISASM] |
| Persistence service | `pas-daemon.service`; `/usr/bin/pers_admin_svc` | not established | GENIVI persistence; system D-Bus | [VERIFIED-DISASM] |
| CarPlay iAP2 | `carplay_iAP2.service`; `/app/bin/iAP2Service-2.0` | projection policy includes `System::iap20` | system MICOM dependency; service itself not independently mapped | [VERIFIED-DISASM] |
| CarPlay discovery | `carplay_mdnsd.service`; `/app/bin/mdnsd` | not established | requires MICOM service | [VERIFIED-DISASM] |
| Media Browser | `MediaBrowser.service`; `/app/bin/MediaBrowser` | not established | session bus via environment file | [VERIFIED-DISASM] |
| Time Manager | `TimeManager.service`; `/lib/systemd/scripts/setup_timemanager.sh` | not established | requires system D-Bus/PAS; ordered after launcher | [VERIFIED-DISASM] |
| UI app example | `/app/bin/AppHomeScreen` | `App::home` | app group managed by launcher | [VERIFIED-DISASM] |
| Runtime overlay example | `/rw_data/ioniqapp`, `/rw_data/luce`, `/rw_data/luce/systemd`; `sinon`-related payload namespace | set overlay files to `_` before bind | use private project unit/runtime directories | [VERIFIED-LIVE-VM] |
