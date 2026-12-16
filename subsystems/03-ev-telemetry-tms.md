# EV telemetry and TMS architecture

**Target:** `CE_E.EUR.S5W_L.001.001.260128`, EU IONIQ 6 Gen5W_L. This is a read-only architecture map, not a vehicle signal database. Confidence tags are attached to technical statements and table rows: `[VERIFIED-LIVE-VM]` means observed in the running emulated head unit, `[VERIFIED-DISASM]` means static evidence from this firmware's binaries, and `[INFERRED-NEEDS-CAR-TEST]` means the claim needs validation against a real car/bus capture. No telemetry values below are guaranteed to be present on every vehicle variant.

## Findings and confidence

### Daemons, buses, and ownership

- `[VERIFIED-LIVE-VM]` `/app/bin` contains `TmsFgApp`, `TmsVcrmApp`, `TmsGuiApp`, and `TmsRemoteApp`. `TmsFgApp` owns active session names including `com.lge.hkmc.avn.tms.fgapp`, `.css`, `.gis`, `.gis.fdg`, `.mcs`, and the vehicle/service-facing `com.lge.hkmc.tms.schapp`. `TmsGuiApp` owns `.guiapp`, `.gisgui`, `.gisguiapp`, `.Sports`, `.schgui`, `.userprofile`, and `com.lge.tms.provisionApp`. `TmsVcrmApp` owns system-bus `com.lge.hkmc.tms.vcrmapp` and session-bus `com.lge.hkmc.avn.tms.vcrmapp`.
- `[VERIFIED-LIVE-VM]` The active process snapshot mapped `TmsFgApp` PID 7078, `TmsGuiApp` PID 7082, `TmsVcrmApp` PID 7380 and `AppHomeScreen` PID 10940. The three TMS processes carried Smack label `App::tms`; AppHomeScreen carried `App::home`. PIDs are observations, not stable identifiers.
- `[VERIFIED-DISASM]` TmsVcrmApp contains SocketCAN initialization (`initSocketCAN` at file/VMA offsets around `0x2d79aa`–`0x2d81e0`) and EV list routines `SetGEN3EvFullList` (`0x1929ee`), `SetGEN3EvFullList_Ext` (`0x191c4e`), `SetGEN3EvChargingFullList` (`0x19108e`), `SetGEN3EvChargingFullList_Ext` (`0x18b230`) and `SetEvFullList` (`0x1937ae`). Those names/addresses demonstrate an EV-oriented CAN ingestion/list path but do not alone establish live availability for a particular car.
- `[VERIFIED-DISASM]` TmsVcrmApp strings include `VCU_VcrmReq`, `TPMS_WrngLmpSta`, `LDC_SysFltSta`, and Gen3 VCRM/TPMS fault-check labels. TmsRemoteApp's EV-related strings include BMS 12-V auxiliary battery option and VCU scheduled-charge fields. The binary inventory proves `TmsRemoteApp` exists in this EU image, not that it was running in the observed VM snapshot.
- `[VERIFIED-LIVE-VM]` Session-bus introspection found `com.lge.hkmc.avn.tms.vcrmapp` and `.fgapp` object trees rooted at `/`; `.guiapp` has `/com/lge/hkmc/avn/tms` and child interfaces including Notice, Schedule, Sports, Svr, UVO-home, Weather, GIS, maintenance, phone and provisioning. The live object `/Can` exposes signals `NotifyICANEachMsg` and `NotifyBCANEachMsg`, each with `ay` payload, plus `NotifyCANTPMicomSendException`; this provides an observational IPC surface for permitted listeners.
- `[VERIFIED-LIVE-VM]` The system-bus `com.lge.hkmc.tms.vcrmapp` object `/vcrmInterface` includes interface `com.lge.hkmc.tms.vcrmapp.vcrmInterface`, signal `RequestSyncVcrmData(i service)`, signal `NotifyStdLogStatus(i status)`, and method `setUsageData(i keyid, s data) -> b setstatus`. Introspection also reports standard D-Bus Properties/Introspectable methods. Do not call write methods for passive telemetry.
- `[VERIFIED-LIVE-VM]` Session-bus names `com.lge.hkmc.ccs.infobigdata` and `com.lge.hkmc.avn.appfunc.AppHomeScreen` were visible in the service listing. Session service `com.lge.hkmc.avn.appfunc.appphev` mapped to AppHomeScreen. Do not infer every listed service is TMS-owned: the `.ccs.infobigdata` consumer and AppHomeScreen are adjacent integration surfaces, not TMS daemon identities.
- `[INFERRED-NEEDS-CAR-TEST]` The transcript evidence was incomplete for a complete authoritative enumeration of every system- and session-bus TMS name and every method signature. Discover current ownership using `busctl --system list` and the AppHomeScreen session address (the repository's `tools/dbus-introspect.sh` documents the session-bus setup), then introspect exact services/objects on the target. Avoid implying that an unobserved, non-owning name is absent from firmware.

### AppHomeScreen EV model and QML surface

- `[VERIFIED-LIVE-VM]` EV screens reside under `/app/share/AppHomeScreen/qml_eco3.0/PHEV/ev/`; observed top-level pages include `Screen_EV_Main.qml`, `Screen_EV_EnergyInformation_Main.qml`, `Screen_EV_EnergyInfo_Eco3.qml`, `Screen_EV_Setting_Main.qml`, `Screen_EV_Scheduling_Main.qml`, `Screen_EV_DischargingVtoG_Main.qml`, `Screen_EV_EcoDriving_Eco3.qml`, and solar-roof pages. These are paths and names only; this atlas intentionally does not reproduce OEM QML source.
- `[VERIFIED-LIVE-VM]` Reusable EV QML includes `components/common/ev/QEVBatteryEco3_Progress.qml`, `QEVChargingLimitEco3.qml`, `QEVVehicletoLoadLimitEco3.qml`, `QEVEnergyInfoBarPerEco3.qml`, `QEVEnergyInfoVehicle2BarPerEco3.qml`, `QEVEnergyInfoChargingEco3.qml`, `QEVEco3Item_consumption.qml`, `QEvV2GTargetSoc.qml`, and settings components `components/subcomponent/ev/Setting/QHMI_EV_Setting_BatteryConditionMode.qml`, `..._Wintermode.qml`, `..._Charging_limitEco3.qml`, and `..._Popup_V2G_Setting.qml`. These names map user-visible capability areas; they do not prove a specific property or raw BMS signal is available to a custom QML page.
- `[VERIFIED-LIVE-VM]` `AppHomeScreen` publishes service `com.lge.hkmc.avn.appfunc.appphev`; observed EV UI and registered QML/import trees include the `PHEV` directory namespace even for EV-specific pages. Binary strings include `E_VCRM_EV_WINTERMODE`, `E_VCRM_EV_BATTERY_PRECONDITIONING`, and `E_VCRM_EV_USERPATTERN_ECO30_ELECTRICITY_USE`.
- `[VERIFIED-DISASM]` AppHomeScreen contains EV UI strings such as `EV_Popup_`, charging-delay warning, `STR_EV_SET_OFF_PEAK_TIME`, `STR_EV_START_END_TIME_WARNING`, `STR_EV_NAVI_NOT_AVAILABLE`, `STR_EV_DELETE`, and `AppClimate`; it also includes `new_gui/eco3.0/` resource path evidence. This corroborates pages/settings, not a stable public C++ ABI.
- `[VERIFIED-LIVE-VM]` A static inventory of QML expressions identified model namespaces/classes `AppHomeModel`, `AppPHEVModel`, `AppSettingModel`, `ConstantModel`, `ElectricityUseWidgetModelAW`, and `ElectricityUseWidgetScreenManagerModel`; QML imports include `APPENUMS 1.0`, `AppHome_Enum 1.0`, `ElectricityUseWidgetEnums 1.0`, `HMIEVENTS 1.0`, and `QtQuick`. These are names referenced by shipped QML, not proof every item is a registered singleton in every runtime context.
  - `[VERIFIED-LIVE-VM]` `AppHomeModel` references include `ignStatus`, `vehicleBodyType`, and screen/navigation state. `AppPHEVModel` references include `batLevel`, `display_Batlevel`, `display_DTE`, `DTE`, `rangeUnit`, `batteryConditionMode`, `heatBatteryPercent`, `pwrInstantBattery`, `pwrInstantHeat`, `pwrInstantDrivingKw`, `pwrInstantEclectric`, `consumptionPower`, `supportV2L`, `supportV2G`, `powerInUseV2L`, `dischargingLevel`, `V2LDischargeTime`, `V2GState`, `chargingMode`, `chargingSettingCurrentIndex`, `evSettingChargingCurrentModel`, and `settingTargetSOCCondition`.
  - `[VERIFIED-LIVE-VM]` Electricity-use widget model references include `batCarePercent`, `batteryPwrInstant`, `climatePercent`, `consumptionPwr`, `drivingPercent`, `drivingPwrInstant`, `electricPercent`, `electricPwrInstant`, and `heatPwrInstant`; these provide QML model-level names for consumption categories and instantaneous values. The name inventory does not establish units, source CAN IDs, or data validity.
- `[INFERRED-NEEDS-CAR-TEST]` The retained research did not prove which of these namespaces are QML singletons versus root/context properties, nor recover the C++ `Q_PROPERTY` declarations and NOTIFY signals. The listed identifiers are QML-referenced model/property names only; verify runtime registration and metatypes before consuming them externally. No exact live C++ context-property/singleton registry is asserted as a stable API.
- `[INFERRED-NEEDS-CAR-TEST]` To map the C++ model conclusively, inspect AppHomeScreen runtime QML context registration and the relevant plugin metatypes/properties for this exact build, then correlate emitted values while changing no settings. Labels for energy breakdown, SOC/range, charging thresholds, battery condition/winter-mode and V2L establish UI concepts, not that the HU decodes all underlying measurements itself.

### Telemetry map: what the firmware demonstrates vs what remains unknown

The TMS binary contains signal-name strings and decode/dispatch routines, while the actual VM's synthetic CAN feed is not equivalent to a real E-GMP car. IDs below are CAN arbitration IDs represented in hexadecimal. No byte/bit conversion, scale, signedness, endian order or validity values are claimed unless explicitly stated. In particular, names in strings are not sufficient to reverse a signal's payload layout.

| Signal/feature | Observed CAN/message evidence | HU evidence and interpretation | Confidence |
|---|---|---|---|
| SOC and estimated distance | TmsRemoteApp strings identify `VCU_05_100MS_3_0x2B8` fields `VCU_TgSocDteAcChgVal` and `VCU_TgSocDteDcChgVal`; TmsVcrmApp EV/SOC routines and UI SOC/range affordances are present. | HU has EV UI and references target SOC/range concepts; exact payload layout/scaling was not established here. | `[VERIFIED-DISASM]` names; `[INFERRED-NEEDS-CAR-TEST]` decoding/layout |
| Scheduled charge target / charge power delta | `BMS_05_100MS_3_0x333` includes `CHRG_ScChgTargetSOCSync`; `BMS_05_100MS_4_0x334` includes `CHRG_QcChgTargetSOCSync` and `CHRG_ChgPwrDiffFla`. | Charging UI and VCRM control/list code exist. The target values are not proof of actual limit behavior or payload layout. | `[VERIFIED-DISASM]` |
| Battery heating accumulated energy | `BMS_04_100MS_3_0x25D` label `xEV_BatHeatPwrSum_Wh`; static dispatcher extracts bit slices from a packed input value, but no verified mapping from those slices to the named Wh quantity/scaling. | Identified by TmsRemoteApp strings; not a measured instantaneous kW field. Do not reinterpret accumulated Wh as heater kW. | `[VERIFIED-DISASM]`; raw value/units `[INFERRED-NEEDS-CAR-TEST]` |
| VCMS charging derating / EVSE power limit | Extended 29-bit ID `0x0C030A02` (`VCMS_02_100ms_2_0x30C`, `VCMS_ChgPwrDerating`); companion `0x0C030A04` (`...0x30E`, `VCMS_EvsePwrDis`). | Static decoder references show extraction logic (e.g. low two bits for one field and high bits for another in the respective 64-bit packed key); not enough to assert payload byte positions, endianness or engineering units. | `[VERIFIED-DISASM]` identifiers and partial bit operations |
| SOH / GDS diagnostic value | Extended ID `0x01405502` (`BMS_26_500MS_2`, label `xEV_Bms_GDS_SOH`). | Static label explicitly ties this message to a GDS SOH-named field, but availability, representation, scale and whether ordinary production broadcasts it are unknown. | `[VERIFIED-DISASM]` label; production use `[INFERRED-NEEDS-CAR-TEST]` |
| Battery conditioning status | Message label `Mcan_BMS_04_100MS_3` includes `EV_BatteryConditioning`. | Static naming plus EV battery-condition/preconditioning controls. Message ID and bit layout not resolved in retained evidence; do not infer a CAN arbitration ID from the message mnemonic. | `[VERIFIED-DISASM]` label; ID/layout `[INFERRED-NEEDS-CAR-TEST]` |
| 12-V auxiliary battery option | Remote app labels `Ican_BMS19_0x499` and `Mcan_BAT_01_10MS_1_0x136`, field `BAT_AuxBattOpt` / `CR_Bms_12V_AuxBattOpt`. | A battery-option/status field is evidenced; it is not proof of a quantified auxiliary-battery health/SOH metric. | `[VERIFIED-DISASM]` |
| TPMS warning | TmsVcrmApp has `TPMS_WrngLmpSta`; binary strings also include `GEN3_MilCheck_TPMS_TREADWRNGLMPSTA`. | HU consumes/references a warning state. No wheel pressure/temperature values or per-wheel IDs/layout were established. | `[VERIFIED-DISASM]` |
| Pack min/max temperature, cell voltage min/max/delta | No exact signal IDs or payload layouts verified in the retained HU evidence. | Likely available through vehicle BMS diagnostic/OBD data, but do not assert TMS or HU exposes it as broadcast telemetry. | `[INFERRED-NEEDS-CAR-TEST]` |
| Battery heater/preconditioning instantaneous kW; cold-gate maximum DC charge power | No exact broadcast ID/layout/scale confirmed. Existing accumulated heater-Wh and charging derating/EVSE-power labels are not interchangeable with these metrics. | Requires real vehicle capture, control-state correlation and preferably OEM/diagnostic definition. | `[INFERRED-NEEDS-CAR-TEST]` |
| Detailed energy consumption categories | EV Eco 3.0 energy-information screens and consumption component names exist; no exact CAN IDs or field layout for each category established. | Treat category values as UI/model outputs; may be calculated/aggregated in application rather than raw CAN broadcasts. | `[VERIFIED-LIVE-VM]` UI paths; raw source `[INFERRED-NEEDS-CAR-TEST]` |

**ID format:** `0x2B8`, `0x333`, `0x334`, `0x25D`, `0x499`, and `0x136` are 11-bit identifiers as named by the firmware; `0x0C030A02`, `0x0C030A04`, and `0x01405502` are 29-bit extended identifiers. `[VERIFIED-DISASM]` The name `Ican`/`Mcan` denotes firmware channel nomenclature; do not assume which physical CAN interface or vehicle bus segment is attached without a live topology capture. No payload byte/bit layout for the listed named signals was sufficiently verified for publication.

### Safe passive subscription patterns

- `[VERIFIED-LIVE-VM]` TMS `/Can` publishes `NotifyICANEachMsg(ay)` and `NotifyBCANEachMsg(ay)` signals. A custom listener can subscribe to those signals and decode only documented/experimentally validated fields. Use a separate D-Bus client; do not take over a well-known name or call methods that issue CAN/control requests.
- `[VERIFIED-LIVE-VM]` `can0` is excluded from ConnMan management in the VM's daemon arguments, while `/proc/net/can/rcvlist_all` showed existing raw receive sockets on `can0`. `[INFERRED-NEEDS-CAR-TEST]` On a target with authorized access, a SocketCAN raw socket bound to `can0` can be a passive observer only if the interface is already up and accessible; do not change link state, filters globally, bitrate, or send frames. Prefer a narrowly filtered socket and bounded-rate logging; confirm which physical bus `can0` represents first.
- `[VERIFIED-LIVE-VM]` Micom-mediated CAN IPC is represented by the TMS `/Can` interface and `NotifyCANTPMicomSendException` signal. `[INFERRED-NEEDS-CAR-TEST]` A custom daemon should consume notifications, not invoke Micom send/test operations. Do not transmit or inject CAN frames.
- `[VERIFIED-LIVE-VM]` QML integration is organized as AppHomeScreen EV Eco 3.0 pages and component imports. `[INFERRED-NEEDS-CAR-TEST]` A dashboard should use a read-only C++ model/context object with explicit property-change notifications or a separate read-only D-Bus client. Avoid patching OEM setters or binding UI controls to writable vehicle commands. The repository's sanctioned volatile overlay recipe is the appropriate deployment mechanism when an authorized experiment is needed; no mount or target mutation was performed for this research.
- `[INFERRED-NEEDS-CAR-TEST]` A sound capture validation sequence is: establish bus interface mapping; listen passively with ignition/charging transitions under safe parked conditions; compare raw frames with TMS signal changes and diagnostic-tool values; document variant, sample period, rolling counter/checksum and invalid sentinels before any decoder is treated as authoritative.

## Catalog Extract

### D-Bus services and passive signals

| Bus | Service / object | Interface or member | Evidence |
|---|---|---|---|
| System | `com.lge.hkmc.tms.vcrmapp` `/vcrmInterface` | `com.lge.hkmc.tms.vcrmapp.vcrmInterface`; `RequestSyncVcrmData(i)`, `NotifyStdLogStatus(i)`, `setUsageData(i,s)->b` | `[VERIFIED-LIVE-VM]`; setter is not for passive use |
| Session | `com.lge.hkmc.avn.tms.vcrmapp` `/` | service/object and standard Introspectable methods | `[VERIFIED-LIVE-VM]` |
| Session | `com.lge.hkmc.avn.tms.fgapp` `/` and `/com/lge/hkmc/avn/tms` | FG application interface tree | `[VERIFIED-LIVE-VM]` |
| Session | `com.lge.hkmc.avn.tms.guiapp` `/com/lge/hkmc/avn/tms` | Notice, Schedule, Sportsapp, Svrapp, UVOhome, Weather, GIS, maintenance, phone and provisioning child nodes | `[VERIFIED-LIVE-VM]` |
| Session | TMS `/Can` object | `NotifyICANEachMsg(ay)`, `NotifyBCANEachMsg(ay)`, `NotifyCANTPMicomSendException(ay)` | `[VERIFIED-LIVE-VM]`; use signal subscription only |
| Session | `com.lge.hkmc.avn.appfunc.appphev` | AppHomeScreen-owned EV/PHEV integration service | `[VERIFIED-LIVE-VM]` |

### CAN and telemetry index

| ID | Width | Firmware label/field | Confidence / caveat |
|---|---:|---|---|
| `0x2B8` | 11-bit | `VCU_05_100MS_3`: target SOC for AC/DC charge range (`VCU_TgSocDteAcChgVal`, `VCU_TgSocDteDcChgVal`) | `[VERIFIED-DISASM]`; layout/scale unknown |
| `0x333` | 11-bit | `BMS_05_100MS_3`: `CHRG_ScChgTargetSOCSync` | `[VERIFIED-DISASM]`; layout unknown |
| `0x334` | 11-bit | `BMS_05_100MS_4`: `CHRG_QcChgTargetSOCSync`, `CHRG_ChgPwrDiffFla` | `[VERIFIED-DISASM]`; layout unknown |
| `0x25D` | 11-bit | `BMS_04_100MS_3`: `xEV_BatHeatPwrSum_Wh` | `[VERIFIED-DISASM]`; accumulated-Wh label, not instantaneous kW |
| `0x499` | 11-bit | `Ican_BMS19`: `CR_Bms_12V_AuxBattOpt` | `[VERIFIED-DISASM]`; option/status, not proven health |
| `0x136` | 11-bit | `Mcan_BAT_01_10MS_1`: `BAT_AuxBattOpt` | `[VERIFIED-DISASM]`; layout unknown |
| `0x0C030A02` | 29-bit | `VCMS_02_100ms_2`: `VCMS_ChgPwrDerating` | `[VERIFIED-DISASM]`; payload engineering conversion unknown |
| `0x0C030A04` | 29-bit | `VCMS_02_100ms_4`: `VCMS_EvsePwrDis` | `[VERIFIED-DISASM]`; payload engineering conversion unknown |
| `0x01405502` | 29-bit | `BMS_26_500MS_2`: `xEV_Bms_GDS_SOH` | `[VERIFIED-DISASM]`; availability/scaling unknown |
| unresolved | — | `Mcan_BMS_04_100MS_3`: `EV_BatteryConditioning` | `[VERIFIED-DISASM]` message label; ID/layout unresolved |
| unresolved | — | pack temp extremes, cell voltage extremes/delta, instantaneous heater kW, cold-gate DC limit, quantified 12-V health, TPMS pressure | `[INFERRED-NEEDS-CAR-TEST]`; no verified IDs/layouts |

### QML hooks

| Path/name | Capability indicated | Confidence |
|---|---|---|
| `/app/share/AppHomeScreen/qml_eco3.0/PHEV/ev/Screen_EV_Main.qml` | EV home/main screen | `[VERIFIED-LIVE-VM]` |
| `.../ev/Screen_EV_EnergyInformation_Main.qml`, `.../ev/Screen_EV_EnergyInfo_Eco3.qml` | EV energy information and Eco 3.0 display | `[VERIFIED-LIVE-VM]` |
| `.../ev/Screen_EV_Setting_Main.qml` | EV settings entry point | `[VERIFIED-LIVE-VM]` |
| `.../components/common/ev/QEVBatteryEco3_Progress.qml` | SOC/battery visualization component | `[VERIFIED-LIVE-VM]` path; specific backend property unresolved |
| `.../components/common/ev/QEVChargingLimitEco3.qml` | charging-limit UI component | `[VERIFIED-LIVE-VM]` path; property/units unresolved |
| `.../components/common/ev/QEVVehicletoLoadLimitEco3.qml` | V2L limit UI component | `[VERIFIED-LIVE-VM]` path; property/units unresolved |
| `.../components/common/ev/QEVEnergyInfoBarPerEco3.qml`, `QEVEnergyInfoVehicle2BarPerEco3.qml`, `QEVEco3Item_consumption.qml` | energy-use/consumption display | `[VERIFIED-LIVE-VM]` paths; source/calculation unresolved |
| `.../components/subcomponent/ev/Setting/QHMI_EV_Setting_BatteryConditionMode.qml`, `..._Wintermode.qml` | battery-condition and winter-mode UI | `[VERIFIED-LIVE-VM]` paths |
| `.../components/subcomponent/ev/Setting/QHMI_EV_Setting_Charging_limitEco3.qml` | charge-limit setting UI | `[VERIFIED-LIVE-VM]` path |
| `.../components/subcomponent/ev/Setting/QHMI_EV_Setting_Popup_V2G_Setting.qml` | V2G setting UI | `[VERIFIED-LIVE-VM]` path |
| QML model references | `AppPHEVModel`: `batLevel`, `display_DTE`, `batteryConditionMode`, `heatBatteryPercent`, `pwrInstantHeat`, `supportV2L`, `powerInUseV2L`, `settingTargetSOCCondition`; `ElectricityUseWidgetModelAW`: `batCarePercent`, `batteryPwrInstant`, `climatePercent`, `drivingPercent`, `electricPercent`, `heatPwrInstant` | `[VERIFIED-LIVE-VM]` identifiers referenced in QML; units, singleton/context registration and `Q_PROPERTY`/NOTIFY contract `[INFERRED-NEEDS-CAR-TEST]` |
