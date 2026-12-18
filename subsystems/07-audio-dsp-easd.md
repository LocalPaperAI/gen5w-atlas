# Audio, DSP, and e-ASD

## Evidence boundary

This note separates firmware/rootfs and VM observations from real-car-only measurements. Every operational claim is tagged: `[VERIFIED-LIVE-VM]` is an observation from the running Gen5W VM, `[VERIFIED-DISASM]` is static evidence from this firmware's binaries/configuration, and `[INFERRED-NEEDS-CAR-TEST]` is an interpretation or a real-car-dependent recommendation. The VM's ALSA devices are emulated Dummy/Loopback, so VM enumeration is not evidence of physical-car audio hardware. `[VERIFIED-LIVE-VM]`

## ALSA topology and PCM behavior

- `/etc/asound.conf` is the system ALSA configuration; its inspected text defines `pcm.!default` as a plug chain whose slave is `main_mixer`, and names three software mixer endpoints `main_mixer`, `tts_mixer`, and `noti_mixer`. The graph also includes LG `softvol` controls and the `lgsrc` rate converter; this is a configured routing graph, not proof that the VM has physical output. `[VERIFIED-DISASM]`
- `aplay -l`, `arecord -l`, `/proc/asound/cards`, and `/proc/asound/pcm` on the live VM show only card 0 `Dummy` and card 1 `Loopback`; playback/capture subdevices are exposed for those emulated devices. This differs from a vehicle and cannot validate the car's PCM hardware. `[VERIFIED-LIVE-VM]`
- The user-supplied real-car baseline is continuous hardware PCM use at 48 kHz, stereo, idle RMS near 0.004, and capture node `mic_16k_mono_l` idle near −60.9 dBFS. These figures are retained as reported ground truth, not measured by this VM investigation. `[INFERRED-NEEDS-CAR-TEST]`
- `plug:main_mixer`, `plug:tts_mixer`, and `plug:noti_mixer` are the relevant configured playback paths to preserve when integrating a client; use the TTS/notification path rather than opening a hardware PCM directly. A concrete mixing/duck result still requires car-side playback and level measurement. `[VERIFIED-DISASM]` `[INFERRED-NEEDS-CAR-TEST]`
- `/app/bin/playerengine.conf` was inspected and belongs to the DHAVN2.1 custom ALSA control/plugin setup; visible controls include `CD Capture Switch`, `Mic Capture Switch`, `Mic Volume`, and `External I/O Box`, with integer/boolean controls. It is not a generic application-level EQ document. `[VERIFIED-DISASM]`
- The `libasound_module_rate_lgsrc.so` module is installed; its binary metadata identifies it as an ALSA rate plugin. Do not assume its conversion quality/latency without actual stream measurements. `[VERIFIED-DISASM]`

## GENIVI AudioManager, routing, and focus

### Services and observation caveats

- The system-bus `org.genivi.audiomanager` service is owned by `/usr/bin/AudioManager` (PID 957 in the observed VM snapshot), with control and routing plugin processes present. `[VERIFIED-LIVE-VM]`
- Session-bus introspection also exposed an `org.genivi.audiomanager` owner, identified in the process snapshot as the `AppVH` process (PID 7079); its presence is not evidence that it is the system's authoritative routing daemon. `[VERIFIED-LIVE-VM]`
- `GetListSources`, `GetListSourceClasses`, and `GetListMainConnections` were successfully queried on the system bus. The observed live main connection was source ID 1 to sink ID 1. The session-bus view is a separate registration namespace and should not be merged with system-bus source/sink IDs. `[VERIFIED-LIVE-VM]`
- Live introspection/queries to `com.lge.car.micom` show an audio interface at the root object path `/com/lge/car/micom`; `/Audio` is not a valid object path. Some live getter calls stalled/timed out, so no getter return payload is asserted here. `[VERIFIED-LIVE-VM]`

### Channel identities verified from LG `ProjectSpecific/hyundai2.1` FOSS headers

- Official LG `audiomanager-6.1-92/include/ProjectSpecific/hyundai2.1/{audioSourceChannel.h,audioSinkChannel.h,CAmMicomInterface.h}` headers from `IAH1483SKDG_260128` confirm the exact Micom channel hex IDs, priority tiers (`P0..P5`), and mixing groups (`GROUPa..GROUPn`, `SEPARATE_CHANNEL_OFFSET = 0x100`, `POWER_OFF_MUTE = 0xFE`) `[VERIFIED-FOSS-SRC]` `[VERIFIED-DISASM]`:
- **Main sources (`main_channel[]`, `< 0x100`):** `AV_OFF=0x01`, `AV_UNAVAILABLE=0x02`, `FM1=0x10`, `FM2=0x11`, `AM=0x12`, `DECK_AUDIO_I2S=0x20`, `DECK_AUDIO_SPDIF=0x21`, `DECK_VIDEO_I2S=0x22`, `USB1_AUDIO_I2S=0x30`, `USB1_VIDEO_I2S=0x32`, `USB2_AUDIO_I2S=0x34`, `USB2_VIDEO_I2S=0x36`, `IPOD1_I2S=0x40`, `CAR_PLAY_AUDIO=0x4C`, `ANDROID_AUTO=0x4D`, `MIRROR_LINK_AUDIO=0x4E`, `CAR_LIFE_AUDIO=0x4F`, `MY_MUSIC_AUDIO_I2S=0x60`, `VIDEO_GUIDE_I2S=0x64`, `BT_AUDIO=0x70`, `BT_PANDORA=0x71`, `AUX1_AUDIO=0x80`, `DMB1=0x90`, `XM1=0xB0`, `DAB1..3=0xC0..0xC2`, `TTS=0xD4`, `HDR_FM1..AM=0xD5..0xD7`, `RDS_TA/NEWS/ALARM=0xE0..0xE2`, `DAB_TA=0xE3`, `NOISE_GENERATION=0xEA`, `SINE_GENERATION=0xEB`, `AV_MUTE=0xF0`, `POWER_OFF_MUTE=0xFE` `[VERIFIED-FOSS-SRC]`.
- **Mixing sources (`mixing_channel[]`, `>= 0x100`) & Volume classes:** `Navi=0x100` (`P4`), `VR=0x101` (`P2`), `BT_Phone=0x110`, `BT_Bell=0x111`, `BT_Siri=0x112`, `BT_SMS=0x113`, `TEM_Bell..TEM_SOS_ACN_Call=0x121..0x125` (`P0` highest priority), `CarPlay_Alternative=0x131` (`P5`), `CarPlay_Phone=0x132` (`P2`), `CarPlay_Bell=0x133` (`P2`), `CarPlay_Siri=0x134` (`P2`), `CarPlay_Navi=0x135` (`P2`), `Android_Auto_Media_Mixing=0x139`, `Android_Auto_Navi=0x140`, `Android_Auto_VR=0x141`, `Android_Auto_Navi_Only=0x145`, `Sample_Sound/Vol_Control_Mute=0x146..0x14F`, `VoiceMemo_*=0x160..0x162`, `Volume_MAIN=0x180`, `Volume_Aux=0x181`, `Volume_BT Streaming=0x182`, `Volume_RDS TA/News/Alarm=0x183..0x185`, `Volume_TTS=0x186`, `Volume_DAB_TA=0x187`, `Android_Auto_VR_Dummy=0x190`, `CarPlay_DUMMY=0x200` `[VERIFIED-FOSS-SRC]`. (Runtime `libPluginControlInterface.so` maps these Micom channel IDs alongside internal GENIVI `0x30ab..0x30c0` source handles `[VERIFIED-DISASM]`.)
- **Complete 16 Sink IDs (`sink_channel[]`):** `DSP_Primary_channel=0x00`, `DSP_Secondary_channel=0x01`, `DSP_Navi_channel=0x02`, `DSP_Phone_channel=0x03`, `DSP_All_channel=0x04`, `DSP_Mutesix_Front_Left_Speaker=0x05`, `DSP_Mutesix_Front_Right_Speaker=0x06`, `DSP_Mutesix_Rear_Left_Speaker=0x07`, `DSP_Mutesix_Rear_Right_Speaker=0x08`, `Main_Request_Mute=0x10` (`16`), `INT_AMP=0x11` (`17`), `EXT_AMP=0x12` (`18`), `SPDIF_Mute=0x13` (`19`), **`BT_Bell_Mute=0x14` (`20`), `BT_Inband_Bell_Mute=0x15` (`21`), and `Steering_Wheel_Key_Mute=0x20` (`32`)** `[VERIFIED-FOSS-SRC]`.
- **Kernel ASoC & Cabin Voice DSP (`kernel-apl`):** `sound/soc/intel/boards/bxt_lgeavn.c` defines card `broxton-lgeavn` over Intel SST DSP `0000:00:0e.0` (`SSP0..SSP5`, `SSP2 = MIC`), paired with Fortemedia `FM8802` echo-cancellation / ICC DSP on I2C `4-0060` (`drivers/lge/rear_comm/rear_comm.c`) `[VERIFIED-FOSS-SRC]`.

### Focus and ducking limits

- `libPluginControlInterface.so` implements `comparePriority`, `compareSourceMixingGroup`, `getSourcePriority`, `hookUserConnectionRequest`, and connection/disconnection handling; `comparePriority` invokes the mixing-group comparison before the priority fallback. This establishes that AudioManager arbitrates routes and mixing groups, but does not by itself establish every source's live duck gain or restoration behavior. `[VERIFIED-DISASM]`
- The plugin's exported control surface includes connection/disconnection, source/sink volume and sound-property operations, cross-fade, source-state, sound-effect, and Micom-control-command operations. `[VERIFIED-DISASM]`
- No safe exact duck attenuation, TTS preemption order, or “restore music after TTS” guarantee was demonstrated in the VM evidence. Do not emulate ducking by leaving a source volume reduced: connect a routed TTS source through the intended mixer/AudioManager route, then let the route lifecycle end; validate the post-TTS main-source level on the car before shipping. The actual restore semantics remain car-test work. `[INFERRED-NEEDS-CAR-TEST]`

## Micom audio IPC and sound setup

- The rootfs `micommanager_userspace` binary declares `com.lge.car.micom.audio` methods using byte-array payloads (`ay`). Observed methods include `SetAudioMainCHChange`, `SetAudioMixingCHChange`, `SetAudioVolume`, `SetAudioSetup`, `SetBeepPlay`, `SetAudioMute`, `SetCurrentModeVolume`, `SetAudioSpeakerCtrl`, `SetAudioLastMemory`, and `SetAudioClusterAnimationCtrl`; read requests include `AskVolumeInfo`, `AskAudioMuteInfo`, `AskAMPSupportInfo`, `AskSoundSetupInfo`, `AskAudioLastMemory`, and `AskAudioSRCScaleInfo`. `[VERIFIED-DISASM]`
- The interface also declares audio volume-step, mute/setup, main/mixing channel, and related notification signals with byte-array data. These are firmware-private wire payloads; do not invent structure layouts or send writes based only on the introspection signature. `[VERIFIED-DISASM]`
- Live introspection confirmed the service name is `com.lge.car.micom` and rejected `/Audio` with `UnknownObject`; introspection at `/com/lge/car/micom` returned the `com.lge.car.micom.audio` interface. Several live `Ask*` method attempts did not complete successfully, so this note does not claim live values. `[VERIFIED-LIVE-VM]`

## DSP, EQ, chimes, and amplifier boundary

- AppSetup includes stock sound-setting views, including `AppEngineerMode_System_Sound.qml`, `AppEngineerMode_System_SoundGainMode.qml`, and an external-amp settings view. This is evidence for an application-level sound settings surface, not evidence that hidden coefficient editing is exposed. `[VERIFIED-DISASM]`
- The firmware has AMP/ADP/VESS firmware updater programs and AMP parser strings (including `CParserAMP_HU_P_01`, `CParserAMP_HU_PE_07`, `CParserADP_HU_PE_02`, and `CParserVESS_PE_00`). Their logs reference maker IDs and CAN-TP transfer. The updater strings do not establish an audio tuning interface or safe CAN IDs for user control. `[VERIFIED-DISASM]`
- AudioManager exposes logical sink/source sound-property and sound-effect operations, and a distinct `EXT_AMP` sink; this shows an HU routing/control boundary with an external amplifier endpoint. It does not prove which equalization coefficients execute in the HU versus an external amplifier. `[VERIFIED-DISASM]`
- The car-reported hardware baseline and the firmware's external-amp endpoint imply that DSP may be split between HU routing/processing and optional vehicle audio hardware, but exact DSP ownership (including A2B/CAN/MOST transport, amplifier model-specific EQ, QLS, Meridian/Bose/Krell, warning/PDC gain) is not established by the VM evidence. Treat those details as unknown pending car-specific configuration and measurement. `[INFERRED-NEEDS-CAR-TEST]`
- The retrieved evidence does not establish hidden multi-band biquad coefficients beyond the stock UI. It is incorrect to infer biquad availability from a 3-band UI or generic AudioManager sound-property methods. `[VERIFIED-DISASM]`
- AppSetup's visible driver-assistance warning-volume model includes high/medium/low/off choices (some entries are feature-visibility-gated). That establishes a user-facing warning-volume setting, not a PDC chime CAN identifier or independent chime-gain wire control. `[VERIFIED-DISASM]`

## e-ASD, VESS, and vehicle controls

- AppSetup's `qml_genesis/usm/E_ASD/Q_AppSettingUsmEASDAdvancedSettings.qml` exposes advanced choices including futuristic, S-engine, E-motor, and user sound through `modelUsm.usmEASDAdvanced`; the user-sound page exposes `usmEASDMasterVolume`, `usmEASDAccelerationPedal`, and `usmEASDSelectSound`. `[VERIFIED-DISASM]`
- The user-sound page offers pedal-response values corresponding to slow, normal, and fast and includes a default/reset action. The QML shows property assignments and event navigation, but the C++ setter implementation and underlying USM persistence/wire representation were not established in this investigation. `[VERIFIED-DISASM]`
- `Q_AppSettingUsmActiveSoundDesign.qml` exposes `usmDMActiveSoundDesign` modes strong, normal, soft, off, plus a separate ANC toggle through `usmASDActiveNoiseControl`. These are AppSetup model properties, not proven direct D-Bus setters or CAN signal definitions. `[VERIFIED-DISASM]`
- The VESS view `Q_AppSettingUsmEcoVessSound.qml` binds `modelUsm.usmEcoVessSound` to the VESS setting list. A VESS firmware updater and parser are present. No exact VESS/e-ASD CAN ID, USM field offset, Micom command payload, or C++ model setter was verified; do not publish guessed IDs or bit layouts. `[VERIFIED-DISASM]`
- Live VM CAN inventory lists observed frames and a small set of decoded signals (vehicle readiness, climate, range/charge state), but no named e-ASD, VESS, warning-chime, or PDC signal. The VM signal dictionary therefore does not justify mapping an audio control to an ID. `[VERIFIED-LIVE-VM]`
- Implementing or changing vehicle sound modes via CAN/Micom is outside this atlas's safe interoperability scope. Prefer documented AppSetup settings and read-only observation; exact vehicle-side controls require controlled, parked, car-specific validation. `[INFERRED-NEEDS-CAR-TEST]`

## Catalog Extract

### ALSA

| Item | Observed identity | Notes |
|---|---|---|
| Default PCM | `pcm.!default` → plug chain → `main_mixer` | `/etc/asound.conf`; configured graph, not the VM's physical hardware. `[VERIFIED-DISASM]` |
| Playback mixer nodes | `plug:main_mixer`, `plug:tts_mixer`, `plug:noti_mixer` | Configured mixer endpoints. `[VERIFIED-DISASM]` |
| Capture | `mic_16k_mono_l` | Real-car idle baseline −60.9 dBFS is user-reported, not measured on VM. `[INFERRED-NEEDS-CAR-TEST]` |
| VM hardware | Dummy card 0; Loopback card 1, devices 0 and 1 | Playback/capture emulation only. `[VERIFIED-LIVE-VM]` |
| ALSA rate module | `libasound_module_rate_lgsrc.so` | Installed custom rate converter. `[VERIFIED-DISASM]` |

### AudioManager sources, sinks, and control

| Class | ID/name examples | Evidence |
|---|---|---|
| Main sources | `AV_OFF=1`, `AV_UNAVAILABLE=2`, `FM1=16`, `FM2=17`, `AM=18`, `DECK_AUDIO_I2S=32`, `USB1_AUDIO_I2S=48` | `[VERIFIED-DISASM]` |
| Mixing sources | `CarPlay_Phone=0x30ab`, `CarPlay_Vehicle=0x30ae`, `CarPlay_Siri=0x30af`, `CarPlay_Navi=0x30b1`, `Android_Auto_Media_Mixing=0x30b2`, `NAVI_ALERT=0x30c0` | `[VERIFIED-DISASM]` |
| Volume properties | `Volume_MAIN=0x180`, `Volume_Aux=0x181`, `Volume_BT Streaming=0x182`, `Volume_TTS=0x186` | `[VERIFIED-DISASM]` |
| Sink examples | DSP primary 0, secondary 1, navigation 2, phone 3, all 4; `INT_AMP=17`, `EXT_AMP=18` | `[VERIFIED-DISASM]` |
| Live route | source 1 → sink 1 | Current observed system-bus `GetListMainConnections`. `[VERIFIED-LIVE-VM]` |
| Micom audio bus | `com.lge.car.micom`, path `/com/lge/car/micom`, interface `com.lge.car.micom.audio` | Methods use `ay`; see IPC section. `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| AudioManager control concepts | connect/disconnect, cross-fade, source/sink volume, sound properties/effect, state, Micom control | Plugin symbols; exact duck/restore values not established. `[VERIFIED-DISASM]` |

### e-ASD, VESS, and chimes

| UI/control evidence | Exact names | Unresolved details |
|---|---|---|
| e-ASD mode and ANC | `usmDMActiveSoundDesign`; strong/normal/soft/off; `usmASDActiveNoiseControl` | C++ setter, USM encoding, and CAN ID/bit layout not verified. `[VERIFIED-DISASM]` |
| e-ASD personalization | `usmEASDAdvanced`, `usmEASDMasterVolume`, `usmEASDAccelerationPedal`, `usmEASDSelectSound` | Exact range/wire representation not verified. `[VERIFIED-DISASM]` |
| VESS | `usmEcoVessSound`; `CParserVESS_PE_00`; VESS firmware updater | No verified control CAN ID or payload. `[VERIFIED-DISASM]` |
| Warning volume | AppSetup high/medium/low/off choices | No separate PDC/chime gain CAN/Micom endpoint verified. `[VERIFIED-DISASM]` |
| e-ASD/VESS/chime CAN | None safely identified | Do not infer from raw VM CAN ID inventory. `[VERIFIED-LIVE-VM]` |
