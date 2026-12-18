# ALSA & Audio Nodes Catalog (`CE_E.EUR.S5W_L.001.001.260128`)

> **Target:** `CE_E.EUR.S5W_L.001.001.260128` (EU IONIQ 6, Gen5W_L x86_64, Atom x5-A3930, `glibc 2.25`)
> **Tags:** `[VERIFIED-LIVE-VM]` (QEMU bench; Dummy/Loopback only) | `[VERIFIED-DISASM]` (rootfs config/XML/ELF) | `[INFERRED-NEEDS-CAR-TEST]` (real-car baseline/unmeasured)

## 1. Golden Rules for Custom Audio Mods

1. **Never open `hw:0,*` directly.** Daemons/`dmix` hold hardware PCMs open at `48000 Hz, 2ch` (`S16_LE`, idle dither ~`0.004` RMS) `[INFERRED-NEEDS-CAR-TEST]`; direct opens fail (`EBUSY`) or break DSP/mic routing.
2. **Route playback via `plug:*_mixer` (`dmix`).** Use `plug:tts_mixer` or `plug:noti_mixer` for alerts/TTS and `plug:main_mixer` for media `[VERIFIED-DISASM]` `[INFERRED-NEEDS-CAR-TEST]`.
3. **Never inject blind Micom `ay` payloads.** `com.lge.car.micom.audio` wire formats are opaque `[VERIFIED-DISASM]`.
4. **Never fake ducking via volume drops.** Let routed TTS/noti streams connect/close cleanly; restore gain needs car testing `[INFERRED-NEEDS-CAR-TEST]`.
5. **Respect Smack & Atom ABI.** Label overlays/binaries `_` (`chsmack -a "_"`) and build with `-march=silvermont -mno-avx -mno-avx2 -mno-fma -mno-bmi -mno-bmi2` (`glibc <= 2.25`); see [`../AGENTS.md`](../AGENTS.md).

## 2. Hardware ALSA Cards & Kernel PCM Devices (`/proc/asound`)

### 2.1 Vehicle Card 0 (`hw:0,*`) & USB Audio

From `/etc/asound.conf`, `/bin/alsa-conf.sh` (`alsa-dev.service`), `/etc/modprobe.d/alsa.conf`, `/etc/udev/rules.d/55-audio-perms.rules` (`root:root 0644`) `[VERIFIED-DISASM]`, and car baselines `[INFERRED-NEEDS-CAR-TEST]`.

| PCM | Dir | Rate / Fmt | `/etc/asound.conf` Role | Idle / Contention Notes | Tag |
|---|---|---|---|---|---|
| `hw:0,0` | P | Native | `bt_pcm` playback | BT HFP/SCO downlink; do not open | `[VERIFIED-DISASM]` |
| `hw:0,1` | C | Native | `bt_pcm` capture | BT HFP/SCO uplink; do not open | `[VERIFIED-DISASM]` |
| `hw:0,2` | P | `48k S16_LE 2ch` | `main_48k` `dmix` (`P:10ms B:120ms`) | Idle ~`0.004` RMS; use `plug:main_mixer` | `[VERIFIED-DISASM]` `[INFERRED-NEEDS-CAR-TEST]` |
| `hw:0,3` | C | `16k S16_LE 2ch` | `mic_16k_*`, `mic_hw`, `plughw:0,3` | Idle ~`-60.9 dBFS`; use `mic_16k_mono_l` | `[VERIFIED-DISASM]` `[INFERRED-NEEDS-CAR-TEST]` |
| `hw:0,4` | P | `8k S16_LE` | `modem_mixer` `dmix` (`P:16ms B:64ms`) | Modem downlink (`modem_pcm`) | `[VERIFIED-DISASM]` |
| `hw:0,5` | C | `8k S16_LE` | `modem_mic` `dsnoop` (`P:16ms B:64ms`) | Modem uplink (`modem_pcm`) | `[VERIFIED-DISASM]` |
| `hw:0,6` | P | `48k S16_LE` | `tts_mixer` `dmix` (`P:2ms B:64ms`) | TTS/VR; use `plug:tts_mixer` | `[VERIFIED-DISASM]` |
| `hw:0,7` | P | `48k S16_LE` | `noti_mixer` `dmix` (`P:20ms`) | Navi/noti; use `plug:noti_mixer` | `[VERIFIED-DISASM]` |
| `hw:0,8` | P | `48k S16_LE` | `noti_mixer_low` (`P:10ms B:40ms`) | Low-latency noti (`ipc_key_add_uid yes`) | `[VERIFIED-DISASM]` |
| `card 2,3` | P/C | Dynamic | `alsa.conf`: `snd_usb_audio index=2,3` | Reserved for `snd-usb-audio.ko` | `[VERIFIED-DISASM]` |

*Boot SSP Init:* `alsa-dev.service` runs `/bin/alsa-conf.sh` (guarded by `/tmp/alsa-config-finish`), enabling `SSP0/1/3/4/5/52` switches; `alsa-state.service` runs only if `/etc/alsa/state-daemon.conf` exists `[VERIFIED-DISASM]`.

### 2.2 Live VM Emulated Devices (`/proc/asound`)

| Card / Dev | `/proc/asound/pcm` | Subdevices | Caveat | Tag |
|---|---|---|---|---|
| `card 0` (`hw:0,0`) | `Dummy PCM` | 8 P / 8 C | `snd-dummy` only; no SSP/DSP hardware | `[VERIFIED-LIVE-VM]` |
| `card 1` (`hw:1,0..1`) | `Loopback PCM` | 8 P / 8 C each | `snd-aloop` only | `[VERIFIED-LIVE-VM]` |

## 3. ALSA Virtual / Plugin Nodes (`/etc/asound.conf`)

Custom `alsa-lib 1.2.1.2` plugins: `lge_sv` (`pcm_lge_sv.c` in `libasound.so.2.0.0`, `S16_LE`/`S24_3LE`/`S32_LE`), `libasound_module_rate_lgsrc.so`, `libasound_module_rate_lgsrc2.so` (`libMultiChannelSRC.so`) `[VERIFIED-DISASM]`.

### 3.1 Playback Nodes

| Node | Type | Slave | IPC (`uid`) | Params / Control | Consumer & Mod Use | Tag |
|---|---|---|---|---|---|---|
| `!default` | `plug` | `main_mixer` | — | Auto | Fallback; mods use `plug:tts_mixer` / `plug:noti_mixer` | `[VERIFIED-DISASM]` |
| `main_mixer` | `plug` | `main_rate` | — | Auto -> `48k` | `factory-mic-test.sh`; media via `plug:main_mixer` | `[VERIFIED-DISASM]` |
| `main_rate` | `rate` | `main_48k` | — | `48k`, `lgsrc` | LG SRC converter | `[VERIFIED-DISASM]` |
| `main_48k` | `dmix` | `hw:0,2` | `5678293` (`0`) | `48k S16_LE` `P:10ms B:120ms` | Shared `dmix` (via `plug:main_mixer`) | `[VERIFIED-DISASM]` |
| `media_mixer` | `plug` | `pre_mixer` | — | Auto | `playerengine.conf` (`device=media_mixer`) | `[VERIFIED-DISASM]` |
| `pre_mixer` | `lge_sv` | `main_mixer` | — | `lge_sv_volume` (c0) | LG media softvol | `[VERIFIED-DISASM]` |
| `aa_mixer` | `lge_sv` | `main_mixer` | — | `aa_sv_volume` (c0) | `libAAPMediaFramework.so` (`plug:aa_mixer`) | `[VERIFIED-DISASM]` |
| `bt_mixer` | `lge_sv` | `main_mixer` | — | `bt_sv_volume` (c0) | BT A2DP softvol | `[VERIFIED-DISASM]` |
| `tts_mixer` | `dmix` | `hw:0,6` | `5778294` (`0`) | `48k S16_LE` `P:2ms B:64ms` | `AppSDS`, AA (`plug:tts_mixer`); **best for TTS** | `[VERIFIED-DISASM]` |
| `voice_mixer` | `lge_sv` | `tts_mixer` | — | `voice_sv_volume` (c0) | Voice softvol over `tts_mixer` | `[VERIFIED-DISASM]` |
| `btsco_mixer` | `lge_sv` | `tts_mixer` | — | `btsco_sv_volume` (c0) | BT SCO softvol over `tts_mixer` | `[VERIFIED-DISASM]` |
| `noti_mixer` | `dmix` | `hw:0,7` | `5878295` (`0`) | `48k S16_LE` `P:20ms` | `AppSDS`, AA (`plug:noti_mixer`); **best for chimes** | `[VERIFIED-DISASM]` |
| `navi_mixer` | `softvol` | `navi_rate` | — | `navi_volume` (c0) | `AppSDS` (`plug:navi_mixer`) | `[VERIFIED-DISASM]` |
| `navi_rate` | `rate` | `noti_mixer` | — | `48k`, `lgsrc2` | LG SRC2 converter | `[VERIFIED-DISASM]` |
| `noti_mixer_low` | `dmix` | `hw:0,8` | `5978296` (`yes`) | `48k S16_LE` `P:10ms B:40ms` | Low-latency noti (per-UID; run as `root`) | `[VERIFIED-DISASM]` |
| `modem_mixer` | `dmix` | `hw:0,4` | `6078298` (`0`) | `8k S16_LE` `P:16ms B:64ms` | `AppSDS` (`plug:modem_mixer`) | `[VERIFIED-DISASM]` |

### 3.2 Capture, Asymmetric & Factory Nodes

| Node | Type | Slave | IPC | Format / Binding | Consumer & Mod Notes | Tag |
|---|---|---|---|---|---|---|
| `mic_16k_mono_l` | `dsnoop` | `hw:0,3` | `20492` | `16k` 2ch, `bindings.0 0` (L) | `AppSDS`; **safe capture** (~`-60.9 dBFS`) | `[VERIFIED-DISASM]` `[INFERRED-NEEDS-CAR-TEST]` |
| `mic_16k_mono_r` | `dsnoop` | `hw:0,3` | `20496` | `16k` 2ch, `bindings.0 1` (R) | Right-channel `dsnoop` | `[VERIFIED-DISASM]` |
| `mic_16k_stereo` | `dsnoop` | `hw:0,3` | `20500` | `16k` 2ch | `AppSDS` stereo capture | `[VERIFIED-DISASM]` |
| `modem_mic` | `dsnoop` | `hw:0,5` | `5978302` | `8k S16_LE` `P:16ms B:64ms` | Modem uplink capture | `[VERIFIED-DISASM]` |
| `bt_pcm` | `asym` | P:`hw:0,0` C:`hw:0,1` | — | Native | BT HFP/SCO asym wrapper | `[VERIFIED-DISASM]` |
| `modem_pcm` | `asym` | P:`modem_mixer` C:`modem_mic` | — | `8k S16_LE` | Modem asym wrapper | `[VERIFIED-DISASM]` |
| `mic_hw` | `hw` | `card 0, dev 3` | — | 2ch raw | Exclusive raw mic; **never open** | `[VERIFIED-DISASM]` |
| `mic_fac`/`_1`/`_2` | `route` | `mic_hw` | — | 2ch / ch0 / ch1 | `/bin/factory-mic-test.sh` only | `[VERIFIED-DISASM]` |

## 4. Audio Daemons, GENIVI AudioManager & Routing

### 4.1 Daemons & `pas-daemon` Role

| Binary / Unit | Smack | Role & Key Libs | Tag |
|---|---|---|---|
| `/usr/bin/AudioManager` (`AudioManager.service`) | `_` | System-bus AudioManager (`org.genivi.audiomanager`); command/control/routing plugins | `[VERIFIED-DISASM]` `[VERIFIED-LIVE-VM]` |
| `/app/bin/micommanager_userspace` | `App::micommanager` | `/dev/ttyS1` Micom audio/mute/beep/AMP -> `com.lge.car.micom` | `[VERIFIED-DISASM]` `[VERIFIED-LIVE-VM]` |
| `/app/bin/ApplicationManager` | `App::manager` | HMI AV-mode broker (`audiotransition`, `ask_mix_channel_open_list`) | `[VERIFIED-DISASM]` `[VERIFIED-LIVE-VM]` |
| `/app/bin/AppVH`, `/app/bin/AppSDS` | `App::vh` | Voice HMI/TTS (`AppVR`) + Speech DSP (`libSmartVui.so`, `libtse.so`); `AppVH` claims session `org.genivi.audiomanager` | `[VERIFIED-DISASM]` `[VERIFIED-LIVE-VM]` |
| `/app/bin/AppProjection`, `iAP2Service-2.0` | `App::projection` | CarPlay (`libCarPlayMediaFramework.so`) & AA (`libAAPMediaFramework.so`) | `[VERIFIED-DISASM]` `[VERIFIED-LIVE-VM]` |
| `/app/bin/playerengine`, `BluetoothHMI` | `App::mediaplayer` / `App::bluetooth` | Media (`media_mixer`, `rate=48000`) & BT A2DP/SCO | `[VERIFIED-DISASM]` |
| `/usr/bin/pers_admin_svc` (`pas-daemon.service`) | `_` | **Persistence Admin (`org.genivi.persistence.admin`), not audio**; stores sound/last-memory for `AppVH`/`BluetoothHMI` | `[VERIFIED-DISASM]` `[VERIFIED-LIVE-VM]` |

### 4.2 AudioManager Channels, Sinks & Focus

`libPluginControlInterface.so` holds **48 main** and **58 mixing** channels; `libPluginRoutingInterfaceDbus.so` holds **16 sinks** `[VERIFIED-DISASM]`. Live VM `GetListMainConnections` shows `(mainConnectionID=1, sourceID=1 -> sinkID=1, delay=-1, state=1)` `[VERIFIED-LIVE-VM]`.

- **Source Classes (`GetListSourceClasses`):** `1="media"`, `2="navi"`, `3="ta"`, `4="tts"`, `5="tts"`, `6="radio"`, `7="earlyaudio"`, `8="dummy"`, `9="none"` `[VERIFIED-LIVE-VM]`.
- **Main Sources (`hyundai2.1/audioSourceChannel.h`):** `AV_OFF=0x01`, `AV_UNAVAILABLE=0x02`, `FM1=0x10`, `FM2=0x11`, `AM=0x12`, `DECK_AUDIO_I2S=0x20`, `USB1_AUDIO_I2S=0x30`, `IPOD1_I2S=0x40`, `CAR_PLAY_AUDIO=0x4C`, `ANDROID_AUTO=0x4D`, `MY_MUSIC_AUDIO_I2S=0x60`, `BT_AUDIO=0x70`, `AUX1_AUDIO=0x80`, `DAB1..3=0xC0..0xC2`, `TTS=0xD4`, `RDS_TA=0xE0`, `DAB_TA=0xE3`, `NOISE_GENERATION=0xEA`, `SINE_GENERATION=0xEB`, `AV_MUTE=0xF0`, `POWER_OFF_MUTE=0xFE` `[VERIFIED-FOSS-SRC]`.
- **Mixing Sources (`hyundai2.1/audioSourceChannel.h` & plugin handles):** Micom IDs `Navi=0x100`, `VR=0x101`, `BT_Phone..SMS=0x110..0x113`, `TEM_Bell..SOS=0x121..0x125` (`P0`), `CarPlay_Alternative=0x131`, `CarPlay_Phone=0x132`, `CarPlay_Bell=0x133`, `CarPlay_Siri=0x134`, `CarPlay_Navi=0x135`, `Android_Auto_Media_Mixing=0x139`, `Android_Auto_Navi=0x140`, `Android_Auto_VR=0x141`, `Sample_Sound=0x146..0x14F`, `CarPlay_DUMMY=0x200` (mapped to GENIVI runtime IDs `0x30ab..0x30c0`) `[VERIFIED-FOSS-SRC]` `[VERIFIED-DISASM]`.
- **Volume Keys & All 16 Sinks (`hyundai2.1/audioSinkChannel.h`):** `Volume_MAIN=0x180`, `Volume_Aux=0x181`, `Volume_BT Streaming=0x182`, `Volume_RDS TA/News/Alarm=0x183..0x185`, `Volume_TTS=0x186`, `Volume_DAB_TA=0x187`; sinks `DSP_Primary_channel=0x00`, `DSP_Secondary_channel=0x01`, `DSP_Navi_channel=0x02`, `DSP_Phone_channel=0x03`, `DSP_All_channel=0x04`, `DSP_Mutesix_{Front,Rear}_{Left,Right}_Speaker=0x05..0x08`, `Main_Request_Mute=0x10` (`16`), `INT_AMP=0x11` (`17`), `EXT_AMP=0x12` (`18`), `SPDIF_Mute=0x13` (`19`), `BT_Bell_Mute=0x14` (`20`), `BT_Inband_Bell_Mute=0x15` (`21`), `Steering_Wheel_Key_Mute=0x20` (`32`) `[VERIFIED-FOSS-SRC]`.
- **Ducking:** `comparePriority` calls `compareSourceMixingGroup` before `getSourcePriority` `[VERIFIED-DISASM]`; duck dB and restore require car testing `[INFERRED-NEEDS-CAR-TEST]`.

### 4.3 Projection, Voice, Chimes & e-ASD / AMP

- **CarPlay (`libCarPlayMediaFramework.so`):** `DeviceALSA` profiles `mainMedia{44k,48k}`, `mainTelephony{8k,16k,24k}`, `mainSiri24k`, `mainDefault{16k,24k}`, `mainAlert48k`, `alt48k`; `AppProjection` tracks `screen`, `mainAudio`, `call`, `TBT`, `speech` `[VERIFIED-DISASM]`.
- **Android Auto (`libAAPMediaFramework.so`):** GStreamer `alsasink` -> `plug:aa_mixer`, `plug:tts_mixer`, `plug:noti_mixer` (`setUseNotiMixerForTransient`), `snd_mixer_*` softvol, `plughw:0,3` `[VERIFIED-DISASM]`.
- **Voice (`AppSDS`):** `mic_16k_mono_l`/`stereo` -> ECNR (`libTseECNR.so`, `LGTSE_FilterMicMute`) + `SmartVui` VAD -> `plug:tts_mixer`/`noti_mixer`/`navi_mixer` `[VERIFIED-DISASM]`.
- **Chimes, e-ASD & AMP:** `com.lge.car.micom.audio` `SetBeepPlay(ay)`; `AppSetup` warning volume (`High/Med/Low/Off`), `usmDMActiveSoundDesign` (`Strong/Normal/Soft/Off`), `usmASDActiveNoiseControl`, `usmEASDAdvanced`, `usmEASDMasterVolume`, `usmEASDAccelerationPedal` (`Slow/Normal/Fast`), `usmEASDSelectSound`, `usmEcoVessSound` `[VERIFIED-DISASM]`. CAN-TP updaters `CParserAMP_HU_P_01`, `CParserAMP_HU_PE_07`, `CParserADP_HU_PE_02`, `CParserVESS_PE_00` exist; biquad DSP and e-ASD/VESS/PDC CAN IDs unverified `[VERIFIED-DISASM]` `[INFERRED-NEEDS-CAR-TEST]`.

## 5. D-Bus Audio & Amplifier Control Endpoints

Sources: [`dbus-interfaces.yaml`](dbus-interfaces.yaml), `/etc/dbus-1/system.d/org.genivi.audiomanager.conf`, `/usr/share/audiomanager/CommandInterface.xml`.

| Bus | Service / Path / Interface | Key Methods & Signals | Caveats | Tag |
|---|---|---|---|---|
| **Sys** | `org.genivi.audiomanager` `/org/genivi/audiomanager/commandinterface` | `GetListMainConnections()`, `GetListMainSinks()`, `GetListMainSources()`, `GetListSourceClasses()`, `GetListSinkClasses()`, `GetSinkMuteState(q)`, `Connect(q,q)`, `ManualConnect(q,q,n)`, `Disconnect(q)`, `SetVolume(q,n)`, `SetSinkMuteState(q,n)`, `SetSoundEffect(q,n)`; `NewMainConnection`, `VolumeChanged`, `SinkMuteStateChanged` | `root`/`at_console` only; `GetList*` safe | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| **Sys** | `com.lge.car.micom` `/com/lge/car/micom` `com.lge.car.micom.audio` | `SetAudioMainCHChange(ay)`, `SetAudioMixingCHChange(ay)`, `SetAudioVolume(ay)`, `SetAudioSetup(ay)`, `SetBeepPlay(ay)`, `SetAudioMute(ay)`, `SetCurrentModeVolume(ay)`, `SetAudioSpeakerCtrl(ay)`, `AskVolumeInfo()`, `AskAudioMuteInfo()`, `AskAMPSupportInfo()`, `AskSoundSetupInfo()`; `NotifyAudioVolumeStep`, `NotifySoundMICStatus`, `NotifySetAudioVolume` | `/Audio` invalid; `Ask*` timed out on VM; `ay` opaque | `[VERIFIED-LIVE-VM]` `[VERIFIED-DISASM]` |
| **Sys** | `com.lge.car.micom` `/Ihu`, `/Can`, `/Eng`, `/Radio` | `SetHWMicControl(ay)`, `AskExternalSPDIFAMPVersion()`, `SetSysDspTypeReset(ay)`, `SetVolumeTuneKeySwapCtrl(ay)`, `SetCANAMP_HU_P_01Request()`, `SetAMPUpgrade(ay)`, `SetSoundSrcScaleCtrl(ay)`, `SetRadioMute(ay)` | Private `ay` payloads; observe only | `[VERIFIED-DISASM]` |
| **Sess** | `com.lge.hyundai.avn.appmanager` `/Information`, `/audiotransition` | `ask_appmanager_audio()`, `ask_last_audio()`, `ask_mix_channel_open_list()`, `request_audio_play(i,i)`, `audiomode(i,i)`, `Connect(q,q)`, `Disconnect(q)`; signals `appmanager_audio_source(i)`, `appmanager_mix_audio_source(i)`, `mute_2s_press()` | HMI AV/mix focus observer | `[VERIFIED-LIVE-VM]` |
| **Sess** | `com.lge.hkmc.avn.AppVR` `/broadcast` | `RequestTtsPlay(i,i,s)`, `RequestTtsStop(i,i)`, `ResponseTtsPlayStatus(i,i)`; also claims session `org.genivi.audiomanager` | Session `audiomanager` is `AppVH`-local | `[VERIFIED-LIVE-VM]` |
| **Sess** | `com.lge.PlayerEngine`, `org.genivi.mediamanager.Player.v1_0_*`, `com.lge.hkmc.avn.appprojection` | `SetAudioMute`, `SetAudioVolume`, `setMuteAttribute`, `setVolumeAttribute`, `audio_play_request(i,i,i)`, `registeraudiomode(av)` | Media & projection audio hooks | `[VERIFIED-LIVE-VM]` |

## 6. Verified CLI & Code Snippets for Safe Playback & Capture

```sh
aplay -D plug:tts_mixer /rw_data/custom_alert.wav      # 48 kHz TTS dmix (plug: auto-resamples)
aplay -D plug:noti_mixer /rw_data/custom_chime.wav     # 48 kHz notification dmix
arecord -D mic_16k_mono_l -f S16_LE -r 16000 -c 1 -d 5 /tmp/mic_sample.wav  # Shared dsnoop mic
dbus-send --system --print-reply --dest=org.genivi.audiomanager \
  /org/genivi/audiomanager/commandinterface org.genivi.audiomanager.commandinterface.GetListMainConnections
```

```c
/* Build: -march=silvermont -mno-avx -mno-avx2 -mno-fma -mno-bmi -mno-bmi2 -lasound; chsmack -a "_" <bin> */
#include <alsa/asoundlib.h>
snd_pcm_t *open_pcm(const char *dev, snd_pcm_stream_t dir, unsigned int rate, unsigned int ch) {
    snd_pcm_t *pcm = NULL;
    if (snd_pcm_open(&pcm, dev, dir, 0) < 0) return NULL;
    if (snd_pcm_set_params(pcm, SND_PCM_FORMAT_S16_LE, SND_PCM_ACCESS_RW_INTERLEAVED,
                           ch, rate, (dir == SND_PCM_STREAM_PLAYBACK), 64000) < 0) {
        snd_pcm_close(pcm); return NULL;
    }
    return pcm;
}
/* Playback: open_pcm("plug:tts_mixer", SND_PCM_STREAM_PLAYBACK, 48000, 2); */
/* Capture:  open_pcm("mic_16k_mono_l", SND_PCM_STREAM_CAPTURE,  16000, 1); */
```

## 7. Cross-References

- [`../subsystems/07-audio-dsp-easd.md`](../subsystems/07-audio-dsp-easd.md) — AudioManager, Micom IPC, DSP/EQ, chimes, e-ASD/VESS
- [`../subsystems/05-projection-carplay-aa.md`](../subsystems/05-projection-carplay-aa.md) — CarPlay & Android Auto audio/focus
- [`../subsystems/06-hwkeys-voice-shaders.md`](../subsystems/06-hwkeys-voice-shaders.md) — `AppVH`, `AppSDS`, `mic_16k_mono_l`, PTT/Siri
- [`../subsystems/08-themes-standby-camera.md`](../subsystems/08-themes-standby-camera.md) — GStreamer 1.8.3 & boot media
- [`dbus-interfaces.yaml`](dbus-interfaces.yaml) — System & session D-Bus schemas
- [`../AGENTS.md`](../AGENTS.md) — Atom ABI, Smack rules, atlas index
