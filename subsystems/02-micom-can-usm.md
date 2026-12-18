# 02 — Micom Bridge, CAN Routing, and USM (User Settings Menu)

> Confidence tags: `[VERIFIED-FOSS-SRC]` (proven from LG `IAH1483SKDG_260128` GPL/MPL source), `[VERIFIED-CAR-TEST]` (confirmed on physical EU IONIQ 6), `[VERIFIED-LIVE-VM]` (observed directly on booted `CE_E.EUR.S5W_L.001.001.260128` QEMU target), `[VERIFIED-DISASM]` (observed directly in pulled ELF disassembly, `.rodata` tables, or static QML metadata), `[INFERRED-NEEDS-CAR-TEST]` (inferred vehicle-side behavior requiring live-car verification).

Gen5W_L isolates vehicle CAN/body interfaces behind a dedicated microcontroller (Micom / MCU) bridged over UART, paired with Linux SocketCAN (`can0`) for direct CAN reception. All User Settings Menu (USM) toggles, ambient/sound-mood lighting controls, ADAS options, and vehicle-coding handshakes flow from `AppSetup` (`App::setup`) through `micommanager_userspace` (`App::micommanager`) onto the `com.lge.car.micom` system D-Bus service.

```mermaid
flowchart LR
  UI["AppSetup QML<br/>(modelUsm / modelSML)"] -->|"Q_INVOKABLE"| Handle["AppSetting_USMHandle<br/>(cache + 1000ms buf + 120ms retry)"]
  Handle -->|"11B [id_hi,id_lo,0x08,b0..b7]"| DBus["System D-Bus<br/>com.lge.car.micom"]
  DBus -->|"/proc/&lt;pid&gt;/exe allowlist"| Micom["micommanager_userspace<br/>(App::micommanager)"]
  Micom -->|"0xAA+op+len+payload+XOR<br/>/dev/ttyS1 115200 8N1"| MCU["Micom / MCU"]
  MCU -->|"BCAN / ICAN / MCAN"| CAN["SocketCAN can0<br/>(257 IDs)"]
  CAN -->|"CQCANController_CANTxRx"| Handle
```

---

## 1. `micommanager_userspace` & `/dev/ttyS1` UART Architecture

### 1.1 Service Lifecycle & Binary Identity

- **Binary & unit:** `/app/bin/micommanager_userspace` (ELF64 PIE, `542,856` B, SHA-256 `e5f040ffc41cc980d49ab4dd607f1ba763e1b57ee7b6d612289b8907bd6d7949`, Smack `App::micommanager`, release banner `2015.10.19`) `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]`. (`dbus-interfaces.yaml` logs `owner_binary: "micommanager_us"` from Linux `15`-char `TASK_COMM_LEN` truncation.) Activated by `/lib/systemd/system/dbus-com.lge.car.micom.service` (`Type=dbus`, `BusName=com.lge.car.micom`, `Requires=dbus.service dlt.service`) `[VERIFIED-LIVE-VM]`; see [01-boot-and-runtime.md](01-boot-and-runtime.md).

### 1.2 Dual Enforcement: D-Bus Policy + `/proc/<pid>/exe` Caller Allowlist

Access to `com.lge.car.micom` is gated at two independent layers `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]`:

1. **System D-Bus XML Policy (`/etc/dbus-1/system.d/com.lge.car.micom.conf`):** Permits `<allow own="com.lge.car.micom"/>` and `<allow send_destination="com.lge.car.micom"/>` strictly for `user="root"` `[VERIFIED-LIVE-VM]`.
2. **Caller Executable Allowlist (`0xb1e0`, init `0xa3b0..0xa680`):** Every method on `/Can` (`40` calls) and `/Ihu` (`198` calls) resolves `QDBusMessage::service()` -> `servicePid()` -> `/proc/<pid>/exe` (`QFileInfo::fileName()`) and rejects unlisted binaries with `"Dose not listed in binary_list : "` (`0x4f368`), logging `"File is not a symbolic link"` (`0x4f8ed`) / `"Target file does not exist"` (`0x4f8d2`) on invalid links `[VERIFIED-DISASM]`. The allowlist covers `~33` OEM binaries (`AppSetup`, `AppEngineerMode`, `AppHomeScreen`, `AppLauncher`, `AppProjection`, `AppCamera`, `AppOSDManager`, `AppMediaPlayer`, `AppEURadio`, `AppSDS`, `AppStandbyClock`, `AppUpgrade`, `AppVH`, `ApplicationManager`, `CryptoService`, `LocationManager`, `MOFManager`, `NaviUpdateApp`, `NotificationManager`, `UserProfileManager`, `iAP2Service-2.0`, `mediamanager`, `micommanager_userspace`, `playerengine`, `supplicantmanager`, etc.) and returns `false` otherwise `[VERIFIED-DISASM]`.

### 1.3 Serial Transport & Frame Format (`/dev/ttyS1`)

At startup (`0x7de0..0x8020`), `micommanager_userspace` reads `/sys/module/micom/parameters/hw_version` (`fd 8`, `0` in VM), opens `/dev/ttyS1` (`fd 9`, `O_RDWR|O_NOCTTY`), sets raw `termios` (`c_cflag=0x18b2` -> `115200` baud `8N1`, `CREAD|CLOCAL`, `IGNPAR`, `VTIME=4`, `VMIN=1`; confirmed via `stty -F /dev/ttyS1 -a`), and starts priority-`7` `CUartCommThread` (`0xbe50..0xc050`: mutex pop, `write()`, `msleep(5)`) `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]`.

`sendToMicom` (`0xde00..0xdf38`) and `checkValidCheckSum` (`0xd370`, `0xd4c0`) implement an `N + 5`-byte frame: `[0xAA] [opcode_hi] [opcode_lo] [len=N] [payload[0..N-1]] [xor_checksum]` `[VERIFIED-DISASM]`. Checksum is the XOR of `[0..N+3]` (whole-frame XOR `== 0`). RX checks `size >= 4`, re-syncs to `0xAA`, requires `size >= len + 5`, and drops non-zero XOR frames `[VERIFIED-DISASM]`.

---

## 2. `com.lge.car.micom` System D-Bus Object Tree

Live recursive introspection on the booted VM aligns 100% with [../catalogs/dbus-interfaces.yaml](../catalogs/dbus-interfaces.yaml) across eight active object paths on `system`: `/Can` (`com.lge.car.micom.can`, `47M/18S`), `/Eng` (`.eng`, `26M/19S`), `/Hdr` (`.hdr`, `8M/12S`), `/Ihu` (`.ihu`, `96M/34S`), `/Radio` (`.radio`, `16M/11S`), `/Tmc` (`.tmc`, `11M/10S`), `/Tmu` (`.tmu`, `21M/15S`), and `/com/lge/car/micom` (`.audio`, `16M/7S`) `[VERIFIED-LIVE-VM]`. Legacy strings in `AppSetup` `.rodata` (`0xbc596f..`) such as `.system`, `.powermanagement`, `.sysinfo`, `.dtc`, `.lcd`, `.asdm`, `.cem`, `.dim`, `.pam`, `.vddm`, and `.dab` have no registered D-Bus objects on `CE_E.EUR.S5W_L.001.001.260128` `[VERIFIED-DISASM]` `[VERIFIED-LIVE-VM]`.

### 2.1 `ay` Payload Conventions & Initial-State Handshakes

Nearly every D-Bus method and signal uses raw `QByteArray` (`ay`) payloads wrapping the UART command body without the `0xAA`/opcode/length/checksum header `[VERIFIED-DISASM]`:

- **Zero-arg / initial requests (`/Can`):** `SetDATCInitialRequest()`, `SetCARSETInitialRequest()`, `SetPGSInitialRequest()`, `SetAVMInitialRequest()`, `SetClusterInitialRequest()`, `SetUSMInitialRequest()` (`0x0185`), `SetExternalClockInitialRequest()`, `SetLowFuelWarnningRequest()`, `SetLevelGearInitialRequest()` (`0x0188`), `SetDVRSInitialRequest()`, `SetCANAMP_HU_P_01Request()` (`0x018e`), and `SetGreenCarInitialRequest(ay)` `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]`.
- **Single-frame CAN TX (`/Can`):** `SetCANMicomRecv(ay)` (`0x0400`) sends `[canid_hi, canid_lo, 0x08, b0..b7]` (11 B); `SetCANFixedMicomRecv(ay:canid, i:startbit, i:size, i:data)` (`0x0403`) delegates bit packing; `SetExtMMCanTxReq(ay)` (`0x30900` -> `0x0480`) requires `13` B (`"Data length is not 13"` otherwise) `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]`.
- **USM & Coding Queries (`/Ihu`):** `AskUSMSetting(ay) -> (ay)`, `AskUSMMessageTimeout(ay) -> (ay)`, `SetETCUSMMode(ay)`, `SetCustomSetting(ay)`, `AskCustomSetting(ay) -> (ay)`, `AskVariantCoding() -> (ay)`, `AskVehicleTypeAndEnergySource() -> (ay)`, and `SetETCCPUAliveMsg(ay)` (`0x019a`, `1` B `0x00` heartbeat) `[VERIFIED-LIVE-VM]`.

### 2.2 Live VM MCU Traffic vs Physical Vehicle Behavior

Live QEMU `vm_mcu stats` and `vm_logs mcu` reveal constant polling between the head unit and the MCU stub `[VERIFIED-LIVE-VM]`:
- **High-frequency HU -> MCU TX opcodes:** `0x0482` `AskExtMMCanReq` (`45,692` calls; `11`-byte request frames), `0x0400` `SetCANMicomRecv` (`18,790` calls), `0x0289` `AskCANMMCANMicomReq` (`9,097` calls), `0x019a` `SetETCCPUAliveMsg`, `0x0185` `SetUSMInitialRequest`, `0x0180` `SetDATCInitialRequest`, `0x0188`, `0x018e`, `0x0700`, `0x0800`, `0x0880`, `0x0882`, `0x028a`, `0x028b`.
- **MCU -> HU RX opcodes:** Periodic `0x839a` (`16` bytes) and `0x8393` (`3` bytes) telemetry/status packets observed in `vm_logs mcu` `[VERIFIED-LIVE-VM]`, plus `0x8370..0x8378`, `0x8389`, `0x8401`, `0x8404`, `0x8405`, `0x8461`, `0x8481`, `0x8801`, and `0x8881` handled in `micommanager_userspace`'s `/Can` RX dispatcher (`0x31684..0x31810`) `[VERIFIED-DISASM]`. Note that in `gen5w-vm`, the MCU UART stub returns synthetic responses rather than live vehicle ECU ACKs, so timeout counters and physical BCM round-trips remain `[INFERRED-NEEDS-CAR-TEST]`.

---

## 3. CAN-via-Micom vs 3-Bus SPI SocketCAN (`can0`, `can1`, `can2`) Boundary & Vehicle Safety

Official kernel source (`drivers/lge/micom/micom_if_core.c`, `CONFIG_LGE_MULTIPLE_CAN_INTERFACE=y`, `CONFIG_LGE_EXTENDED_CAN_ID=y`; see [09-kernel-drivers-and-foss.md](09-kernel-drivers-and-foss.md)) and real-car probes prove that Gen5W_L splits CAN across two asymmetric physical transports `[VERIFIED-FOSS-SRC]` `[VERIFIED-CAR-TEST]`:

1. **Outbound CAN TX & Synthetic Events via UART (`com.lge.car.micom` `/Can` over `/dev/ttyS1`):** Owned by `micommanager_userspace` for outbound USM/camera writes (`SetCANMicomRecv`, `SetCANFixedMicomRecv`, `SetExtMMCanTxReq`) and initial snapshots (`SetUSMInitialRequest`, `AskCANMMCANMicomReq`). Note: on the physical EU IONIQ 6, raw periodic vehicle CAN frames do **not** stream continuously over `com.lge.car.micom` D-Bus signals; high-rate RX flows through SPI SocketCAN below `[VERIFIED-CAR-TEST]`.
2. **Inbound 3-Bus SPI SocketCAN (`spi1.0` `micom_if` -> `can0`, `can1`, `can2`):**
   - `micom_spi_probe()` registers **three** read-only Linux SocketCAN netdevs fed by interrupt-driven SPI bursts (`GPIO 335`, 5-packet burst mode): **`can0` = MM-CAN** (`0x8401`/`0x8404`/`0x8289`/`0x8481`), **`can1` = C-CAN / I-CAN** (`0x8801`/`0x828A`/`0x8881`, carrying ~85% of live chassis/powertrain/cluster frames at 370–480+ fps on the physical EU IONIQ 6), and **`can2` = B-CAN** (`0x8701`) `[VERIFIED-FOSS-SRC]` `[VERIFIED-CAR-TEST]`.
   - **Always `state DOWN`, Always Receiving, Hardware Read-Only:** `micom_can_handle_event()` calls `netif_receive_skb()` directly without `open_candev()`, and `net/can/af_can.c` (`can_receive()`) does not check `IFF_UP` on RX — so `can0`/`can1`/`can2` remain `state DOWN` in `ip link` while actively delivering frames to `PF_CAN` sockets! Outbound `micom_start_xmit()` is a dummy `return NETDEV_TX_OK;` no-op `[VERIFIED-FOSS-SRC]`. Custom daemons **must** bind to `addr.can_ifindex = 0` (all buses) or open `can0` + `can1` + `can2` without gating on `IFF_UP`.
   - **Built-in Kernel Sniff & Test Hooks:** `CONFIG_LGE_TTY_HOOK=y` (`NETLINK_TTYHOOK_SERVICE = 31`, `/sys/devices/platform/ttyhook/`) passively mirrors `/dev/ttyS1` TX/RX without `LD_PRELOAD`, and `/sys/kernel/debug/can_debug/` injects local-only test SocketCAN RX packets with zero physical bus transmission `[VERIFIED-FOSS-SRC]` (see [09-kernel-drivers-and-foss.md](09-kernel-drivers-and-foss.md)).
   - **OEM Consumers:** Apps such as `AppSetup` embed `CQCANController_CANTxRx` and `QCANControllerListener3DHigh` `[VERIFIED-DISASM]`. Live `vm_can ids` reports `257` kernel-filtered IDs across `7` BCM/filtered sockets plus `7` raw sockets `[VERIFIED-LIVE-VM]`.

> [!WARNING]
> **Vehicle Bus Safety — Avoid Arbitrary Micom Writes:** While SocketCAN `can0`/`can1`/`can2` TX is a kernel no-op, calling `SetCANMicomRecv`, `SetCANFixedMicomRecv`, or `SetExtMMCanTxReq` over `/dev/ttyS1` transmits real frames onto the vehicle bus. Start with passive `PF_CAN` observation (`can_ifindex = 0`) or local `/sys/kernel/debug/can_debug/` injection `[VERIFIED-FOSS-SRC]`.

---

## 4. `AppSetup` (`App::setup`) USM State Machine & Signal Mapping

### 4.1 Binary, Persistence & QML Context Architecture

- **Binary, DB & D-Bus:** `/app/bin/AppSetup` (`15,043,040` B, SHA-256 `5221ed11a7945eee448c39f8c0a6b52ee2e3130ff8df5fb8b0a9d1c2343200b3`, Smack `App::setup`) registers `com.lge.hkmc.avn.appfunc.AppSetup` (`introspected_root: false`), persists settings via `libQt5Sql.so.5` (`/app/data/AppSetup/setup_database.db`, fallback `/app/share/AppSetup/data/setup_database.db`) and `libpersistence_client_library.so.7` (`pclKeyReadData`/`pclKeyWriteData`), and exposes `25` `QObject*` + `2` `QVariant` context properties (listed in Section 5) to `/app/share/AppSetup/qml_eco3.0/usm/...` `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]`.
- **D-Bus Proxies (`AppSetting_USMHandle::initUsmHandle` @ `0x532200..0x532520`):** Connects `QDBusAbstractInterface` proxies for `com.lge.car.micom` `/Ihu` and `/Can` on `systemBus()` with `setTimeout(2000)` (`2000 ms`) `[VERIFIED-DISASM]`.

### 4.2 USM State Machine: Caching, Buffering, Timers & Paired Writes

Disassembly of `AppSetting_ModelUsm` setters (`0x480000..0x532000`), `AppSetting_USMHandle` (`0x532000..0x566000`), and `onSettingTimerTimeout` (`0x7292d0`) / `onSettingTimer_BufferTimeout` (`0x7145f0`) establishes a strict four-stage state machine `[VERIFIED-DISASM]`:

1. **Cached Value Gate:** Setters compare incoming vs cached members before calling `0x5495f0` (e.g., `setUsmLightAmbientLightCheckbox` @ `0x4d5242` checks `[r12+0x2a5]`; `setUsmLightIndoorMoodBrightness` @ `0x4d3d26` checks `[r13+0x274]`; `setUsmLightsCustomColorUpper` @ `0x4e807f` checks `[rbp+0x10d8]`). Equal values emit zero D-Bus/CAN traffic.
2. **Buffer-Hold & `1000 ms` Timer (`[this+0xdd0]`, `0x72a9b0`):** When `[this+0xdd0] != 0`, updates queue in a `QMap` behind a `1000 ms` (`0x3e8`) buffer timer (`0x72a9b0`), flushed by `onSettingTimerTimeout` (`0x7292d0`) / `onSettingTimer_BufferTimeout` (`0x7145f0`).
3. **CAN DB Dispatch (`0x5495f0` -> `0x2b0040`):** `[obj+0xc0]` == `2` (`E_CAN_3DHigh`) or `3` (`E_CAN_3DHighExt`) invokes `mmusSetUSMCANMicomRecv3DHigh(type, signal, data, ext)` (`0x542420`), packing `[canid_hi, canid_lo, 0x08, b0..b7]` (default `0x00`/`0xFF` masks), calling `0x5361f0` -> `/Can` `SetCANMicomRecv`, and starting the `120 ms` (`0x78`) `m_settingTimer` (`0x5430c2` / `0x565084`); otherwise `mmusSetUSMCANMicomRecvGeneral` (`0x538f90`) handles `E_CAN_2D` / `E_CAN_3DLow`.
4. **Paired `QtConcurrent` Writes:** `setUsmLightsCustomColorUpper` (`0x4e7df0..0x4e85bc`) waits on a `2000 ms` `QWaitCondition` (`0x49d7c0`), sends `0x4AD` (`type=0x6a`, `sig=4`), then queries `0x2b0040`: `0` queues `0x48b280` on `QThreadPool` to send cached bottom color `[rax+0x10dc]` via `0x05F` `sig=5`; `1` queues `0x48b040` (`0x05F` `sig=3`=`2`, `0x4AC` `sig=18`=`1`).

### 4.3 Verified 3DHigh USM `type` -> CAN ID Map & Encodings

Across `mmusSetUSMCANMicomRecv3DHigh` (`0x542420..0x5495f0`), `567` call sites across `291` functions map `42` USM `type` IDs to CAN IDs `[VERIFIED-DISASM]`:

- `0x000..0x2FF`: `0x02e->0x02E`, `0x05f->0x05F`, `0x013->0x0C2`, `0x0c5->0x0C5`, `0x0c7->0x0C7`, `0x096->0x0C8`, `0x01f->0x1EB`, `0x01e->0x1EC`, `0x242->0x242`, `0x228->0x2A3`, `0x2a5->0x2A5`.
- `0x300..0x6FF`: `0x3e3->0x3E3`, `0x022->0x41D`, `0x0dc->0x43C`, `0x487->0x487`, `0x034->0x49F`, `0x036->0x4A0`, `0x03d->0x4A2`, `0x4a5->0x4A5`, `0x058->0x4A6`, `0x065->0x4A8`, `0x066->0x4A9`, `0x067->0x4AA`, `0x068->0x4AB`, `0x069->0x4AC`, `0x06a->0x4AD`, `0x06b->0x4AE`, `0x0db->0x4C2`, `0x0e7->0x4C4`, `0x4c5->0x4C5`, `0x0e9->0x4C7`, `0x10e->0x4CA`, `0x173->0x4D8`, `0x033->0x4D9`, `0x1aa->0x4DD`, `0x197->0x4F2`, `0x1c0->0x4F3`, `0x221->0x4FF`, `0x008->0x630`, `0x009->0x631`, `0x196->0x63F`, `0x658->0x658`.

Bitfield tables in `.rodata` (`Byte[0..7]@BitOffset:BitWidth`) for `0x05F`, `0x4AE`, `0x4AD`, `0x4A8..0x4AB`, and handler-mapped clusters (`0x4AC`, `0x43C`, `0x4FF`, `0x0C8`, etc.) are cataloged in Section 5 `[VERIFIED-DISASM]`.

### 4.4 Vehicle & Regional Variant Flags (`AppEngineerMode/qml/Variant/*`)

USM menu visibility and CAN DB selection are conditioned by Engineering Mode variant flags (`141` QML variant files under `/app/share/AppEngineerMode/qml/Variant`) `[VERIFIED-DISASM]`:
- **Powertrain `eco` flag (`VariantLeftList`):** `0x08`=`EV`, `0x10`=`PHEV`, `0x18`=`HEV`, `0x20`=`FCEV`.
- **Vehicle & market (`AppEngineerMode_Variant_Vehicle_ce_ev.qml`, `AppEngineerMode_Variant_Country.qml`, `/sys/module/micom/parameters/*`):** IONIQ 6 (`ce_ev`, `car_type=55`, `pCode=0x37`, `nProduct_No` `0x01..0x25` for `EUR`/`AUS`/`TUR`/`ISR`, `EX`/`IN` amp, `DAB`/`NODAB`, `TMU`/`NOTMU`, `RVM_C`/`SVM_B`), active countries `05` Europe / `0C` Australia, plus `eco_type` (`0x03=EV`, `0x05=N MODE`), `optNSport`, `optUNECE`, `camera_type`, `optAmpMakerID` `[VERIFIED-DISASM]` `[VERIFIED-FOSS-SRC]`.
- **ECU Hardware Gating Example — Hyundai Digital Key 2 (`IAU` / `WPC` / `TmsFgApp`):** Full Digital Key 2 UI (`/app/share/AppSetup/qml_eco3.0/usm/DigitalKey2/*`) and `TmsFgApp` Digital Key Service (`dksServiceManager`, `ProvisionApp` `digitalKey2Option`) ship compiled into EU `260128`, but `AppSetup` (`slotH3rd_IAU_DigitalKey2Opt(int)` @ `0x6f58b4..0x6f5975`) keeps menu item `0x266` (`IDXU_DIGITAL_KEY_2`) hidden (`state=1`) unless a physical **Integrated Authentication Unit (`IAU`)** broadcasts `H3rd_IAU_DigitalKey2Opt` in `{1, 2, 3}` on CAN (`AppEngineerMode` `0x7b3564` monitors `0x0408` `IAU_3G`, `0x0358` `IAU`, `0x0406` `WPC_3G`, `0x03D7` `IBU`; Bluelink ECU inventory caches to `/rw_data/app_data/TmsVRM/ecuDATA.json`) `[VERIFIED-DISASM]` `[VERIFIED-CAR-TEST]`.

---

## 5. Catalog Extract

### Binaries & Daemons

| Binary / Unit | Path | Smack Label | D-Bus Names | Role | Confidence |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `micommanager_userspace` | `/app/bin/micommanager_userspace` | `App::micommanager` | `com.lge.car.micom` (system) | UART `/dev/ttyS1` (`115200 8N1`) bridge to vehicle MCU; D-Bus server for CAN, IHU, Eng, Radio, Audio, HDR, TMC, TMU | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| `dbus-com.lge.car.micom.service` | `/lib/systemd/system/dbus-com.lge.car.micom.service` | — | `com.lge.car.micom` | Systemd `Type=dbus` activation unit (`Requires=dbus.service dlt.service`) | `[VERIFIED-LIVE-VM]` |
| `com.lge.car.micom.conf` | `/etc/dbus-1/system.d/com.lge.car.micom.conf` | — | `com.lge.car.micom` | System bus policy limiting `own` and `send_destination` to `user="root"` | `[VERIFIED-LIVE-VM]` |
| `AppSetup` | `/app/bin/AppSetup` | `App::setup` | `com.lge.hkmc.avn.appfunc.AppSetup` | Qt5/QML setup & USM application; owns `AppSetting_USMHandle`, SocketCAN `CQCANController_CANTxRx`, `setup_database.db`, and PCL storage | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |

### D-Bus Services, Objects, Methods & Signals

| Bus | Service | Object Path | Interface | Key Methods & Signals | Confidence |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `system` | `com.lge.car.micom` | `/Can` | `com.lge.car.micom.can` | TX: `SetCANMicomRecv(ay)`, `SetCANFixedMicomRecv(ay,i,i,i)`, `SetExtMMCanTxReq(ay)`, `AskExtMMCanReq(ay)`, `AskCANMMCANMicomReq(ay)`, `SetUSMInitialRequest()`, `SetDATCInitialRequest()`, `SetCARSETInitialRequest()`, `SetGreenCarInitialRequest(ay)`; RX signals: `NotifyBCANEachMsg(ay)`, `NotifyICANEachMsg(ay)`, `NotifyMCANEachMsg(ay)`, `NotifyExtMMCanRxEvent(ay)`, `NotifyICANRxExtMsg(ay)`, `NotifyKeyFrontPannelEvent(ay)`, `NotifyKeySWRCEvent(ay)` | `[VERIFIED-LIVE-VM]` |
| `system` | `com.lge.car.micom` | `/Ihu` | `com.lge.car.micom.ihu` | `AskUSMSetting(ay)->(ay)`, `AskUSMMessageTimeout(ay)->(ay)`, `SetETCUSMMode(ay)`, `SetCustomSetting(ay)`, `AskCustomSetting(ay)->(ay)`, `AskVariantCoding()->(ay)`, `AskVehicleTypeAndEnergySource()->(ay)`, `SetETCCPUAliveMsg(ay)`; signals: `NotifyETCCarIFStatusEvent(ay)`, `NotifySYSVariantOptionSetEvent(ay)`, `NotifyCANNodeStatusEvent(ay)` | `[VERIFIED-LIVE-VM]` |
| `system` | `com.lge.car.micom` | `/Eng`, `/Hdr`, `/Radio`, `/Tmc`, `/Tmu`, `/com/lge/car/micom` | `com.lge.car.micom.{eng,hdr,radio,tmc,tmu,audio}` | Diagnostics, HD Radio, AM/FM/TPEG, RDS/TMC/DAB, Telematics VRM/VCRM, and audio DSP/volume (see [dbus-interfaces.yaml](../catalogs/dbus-interfaces.yaml)) | `[VERIFIED-LIVE-VM]` |
| `session` | `com.lge.hkmc.avn.appfunc.AppSetup` | — | — | `AppSetup` service (`introspected_root: false`) | `[VERIFIED-LIVE-VM]` |

### Micom UART / CAN / USM Signal & Command Index

| Layer / ID | Symbol / Opcode | Payload Structure / Bitfields | `AppSetup` / UI Mapping | Confidence |
| :--- | :--- | :--- | :--- | :--- |
| UART Framing | `0xAA` SOF (`N+5` B) | `[0xAA][op_hi][op_lo][len][payload[0..N-1]][xor_0..N+3]` | `sendToMicom` (`0xde00`), `checkValidCheckSum` (`0xd370`) | `[VERIFIED-DISASM]` |
| UART CAN TX/RX | `0x0400`, `0x0403`, `0x0480`, `0x0482`, `0x0289` | `0x0400`: `11B` `[id_hi,id_lo,0x08,b0..b7]`; `0x0480`: `13B`; `0x0482`: `11B` | `AppSetting_USMHandle` -> `/Can` `SetCANMicomRecv` / `SetExtMMCanTxReq` / `AskExtMMCanReq` | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| UART Init / Ping | `0x0180`, `0x0185`, `0x0188`, `0x018e`, `0x019a` | `0x0185` (`SetUSMInitialRequest`), `0x019a` (`1B` `0x00`), RX `0x839a` (`16B`), `0x8393` (`3B`) | Initial ECU sync & watchdog heartbeat | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| CAN `0x05F` (`0x5f`) | Mood Color / ISLA | `s0:B0@0:10`, `s1:B1@2:10`, `s2:B2@4:10`, `s3:B4@0:2`, `s4:B3@6:2`, `s5` (`0x547cac`) | `setUsmLightsCustomColorBottom` (`s5`), `setUsmSpeedLimitISLA2` (`s4`) | `[VERIFIED-DISASM]` `[INFERRED-NEEDS-CAR-TEST]` |
| CAN `0x4AD` (`0x6a`) | Mood / Cluster / ISLA2 | Defaults `b1=0x02, b2=0x08, b3=0x20`; table `0x9f3080` (`s0..s13`) | `setUsmLightIndoorMoodBrightness` (`s3`), `setUsmLightsCustomColorUpper` (`s4`), `setUsmCluster3DCluster` (`s13`) | `[VERIFIED-DISASM]` `[INFERRED-NEEDS-CAR-TEST]` |
| CAN `0x4AE` (`0x6b`) | SoundMoodLamp / Speed | `s0:B0@0:10`, `s1:B1@2:10`, `s2:B3@6:2`, `s3:B2@4:10`, `s4:B4@4:4`, `s5:B4@2:2`, `s6:B4@0:2`, `s7:B5@3:5`, `s8:B5@1:2`, `s9:B6@1:2`, `s10:B7@6:2`, `s11:B7@3:3`, `s12:B7@0:3` | `Appsetting_ModelSoundMoodLamp::setMlGlowOnlyColorIdx` / `setMoodLamp*` / `setDisableSoundMood`, `setUsmSpeedLimit*` | `[VERIFIED-DISASM]` `[INFERRED-NEEDS-CAR-TEST]` |
| CAN `0x4A8`..`0x4AB` (`0x65`..`0x68`) | ADAS, Doors, HUD, Cluster | `0x4A8` (`27` sigs, `0x9f3300`), `0x4A9` (`29` sigs, `0x9f3460`), `0x4AA` (`20` sigs, `0x9f35e0`), `0x4AB` (`17` sigs, `0x9f36e0`) | `setUsmDAVolumePDW`, `setUsmDALaneSafety`, `setUsmDoorTrunk*`, `setUsmHUD*`, `setUsmDispCtrl*`, `setUsmCluster*`, `setUsmCLWelSound` | `[VERIFIED-DISASM]` `[INFERRED-NEEDS-CAR-TEST]` |
| CAN `0x4AC` (`0x69`), `0x43C` (`0xdc`), `0x4FF` (`0x221`) | Seats, Regen, EV, Theme | Multi-signal handlers (`26`, `17`, `18` sigs) in `mmusSetUSMCANMicomRecv3DHigh` | `setUsmCLHeater*`, `setUsmSeatSTRSeatErgoMotion*`, `setUsmLightAmbientLightCheckbox`, `setUsmEcoSmartRegeneration*`, `setUsmEcoChargingVoiceNotice`, `setUsmClusterThemeSelection` | `[VERIFIED-DISASM]` `[INFERRED-NEEDS-CAR-TEST]` |
| CAN `0x0C8`, `0x4C2`, `0x2A3`, `0x658`, `0x4C4`, `0x4C7` | DADS, ArHUD, e-ASD | Multi-signal bitfields (`0x96`, `0xdb`, `0x228`, `0x658`, `0xe7`, `0xe9`) | `setUsmDADS*`, `setUsmDriveModeTowMode`, `setUsmDoorTrunkOpeningHeight*`, `setUsmArHUD*`, `setUsmEASD*`, `setUsmDrivingModeCustom`, `setUsmSpeedDispNumberColor` | `[VERIFIED-DISASM]` `[INFERRED-NEEDS-CAR-TEST]` |
| CAN `0x02E`, `0x0C2`, `0x0C7`, `0x1EB`, `0x1EC`, `0x41D`, `0x49F`, `0x4A0`, `0x4A2`, `0x4D9`, `0x630` | Climate / Seat / ISLA / ANC | Dedicated small-signal CAN IDs (`1..5` signals each) | `setUsmPaddleShiftMode` (`0x02E`), `setUsmDMChangeClimateControl` (`0x0C7`), `setUsmLinkToVoiceRecognition` (`0x1EB`), `setUsmCliTouchscreenHaptic` (`0x41D`), `setUsmDriverSeatControl` (`0x4A2`), `setUsmASDActiveNoiseControl` (`0x630`) | `[VERIFIED-DISASM]` `[INFERRED-NEEDS-CAR-TEST]` |

### QML Hooks & Models

| Component | Target Rootfs Path / Symbol | Exposed Context Properties & Key Hook Slots | Confidence |
| :--- | :--- | :--- | :--- |
| `AppSetup` USM QML | `/app/share/AppSetup/qml_eco3.0/usm/...` | `25` `QObject*` properties (`modelUsm`, `modelSML`, `modelGeneral`, `modelCustom`, `AppSettingModel`, `AppSettingEngine`, `SetupThemeHelper`, `AppSettingSoundModel`, `modelProfile`, `modelTheme`, `modelSound`, `QMLController`, `StringModel`, `defineModel`, `ConstantModel`, `listMyEngineSoundModel`, `ListSearchingMenuModel`, `Listwifi`, `AWComponent`, `STComponent`, `QML_Handler`, `screenNext`) + `DEVICE_WIDTH`, `DEVICE_HEIGHT` | `[VERIFIED-DISASM]` |
| C++ Models & Slots | `/app/bin/AppSetup` (`modelUsm`, `modelSML`) | `Q_INVOKABLE` setters (`setUsm*`, `setMlGlowOnlyColorIdx`, `setMoodLamp*`, `setDisableSoundMood`) and passive CAN feedback slots (`slot_SML_*`, `slot_DATC_*`, `slotC_*SeatHeat*`, `slotClu_Usm_WelcomeSound`, `slotH3rd_*`) | `[VERIFIED-DISASM]` |
| SoundMoodLamp & Variant QML | `/app/share/AppSetup/qml_eco3.0/usm/light/soundmoodlamp/...`, `/app/share/AppEngineerMode/qml/Variant/...` | `10` SoundMoodLamp QML modules; `141` Variant QML files (`AppEngineerMode_Variant_Country.qml`, `AppEngineerMode_Variant_Vehicle_ce_ev.qml`, `AppEngineerMode_VariantLeftList.qml`, `Variant_Rhd_lhd_View.qml`, `Variant_LCD.qml`) | `[VERIFIED-DISASM]` |
