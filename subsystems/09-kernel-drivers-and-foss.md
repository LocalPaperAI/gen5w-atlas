# 09 — Linux Kernel (`4.1.27-abl`), Custom LGE Drivers, and FOSS Stack (`IAH1483SKDG_260128`)

> Confidence tags: `[VERIFIED-FOSS-SRC]` (proven directly from LG Electronics' official `IAH1483SKDG_260128` GPL/LGPL/MPL source archive matching `CE_E.EUR.S5W_L.001.001.260128`), `[VERIFIED-CAR-TEST]` (confirmed via non-destructive USB probe logs on a physical EU IONIQ 6), `[VERIFIED-DISASM]` (static rootfs/ELF analysis), `[VERIFIED-LIVE-VM]` (QEMU/KVM bench), `[INFERRED-NEEDS-CAR-TEST]` (requires physical car validation).

LG Electronics' official open-source compliance release for model `IAH1483SKDG` build `260128` exposes the complete Intel Apollo Lake (`Broxton-P`) Linux `4.1.27-abl` kernel tree (`kernel-apl`), its production `.config`, all custom LG vehicle hardware drivers under `drivers/lge/`, the Broxton ASoC audio machine driver (`bxt_lgeavn.c`), Intel IPU4 GMSL/CVBS camera board mappings, GENIVI `AudioManager` (`ProjectSpecific/hyundai2.1/`), and `ConnMan 1.29` (`HKMC2_1` / Wireless CarPlay / `tembridge` patches) `[VERIFIED-FOSS-SRC]`.

---

## 1. Production Kernel Configuration & Module Loading Posture (`.config`)

Inspection of `kernel-apl/.config` (`CONFIG_MACH_X86_WIDE=y`, `CONFIG_LGE_BRD=y`) establishes the exact kernel capabilities and security boundaries on `CE_E.EUR.S5W_L.001.001.260128` `[VERIFIED-FOSS-SRC]`:

| Subsystem / Option | `.config` Value | Architectural Consequence |
|---|---|---|
| **Loadable Modules** | `CONFIG_MODULES=y` (`CONFIG_MODULES_USE_ELF_RELA=y`) | `insmod` / `modprobe` enabled; **neither `CONFIG_MODULE_SIG` nor `CONFIG_MODULE_SIG_FORCE` is set** `[VERIFIED-FOSS-SRC]` |
| **Block Integrity** | No `CONFIG_DM_VERITY` | Rootfs (`/dev/mmcblk0p3`) is mounted read-only `ext4` (`CONFIG_LGE_PATCH_EXT4=y`), without `dm-verity` hash tree enforcement `[VERIFIED-FOSS-SRC]` `[VERIFIED-CAR-TEST]` |
| **Introspection & Debug** | `CONFIG_DEBUG_FS=y`, `CONFIG_KALLSYMS=y`, `CONFIG_KALLSYMS_ALL=y`, `CONFIG_DEVMEM=y`, `CONFIG_BPF=y` | Full symbol visibility and `/sys/kernel/debug/` support (including `can_debug` local SocketCAN frame injection) `[VERIFIED-FOSS-SRC]` |
| **SocketCAN Core** | `CONFIG_CAN_RAW=y`, `CONFIG_CAN_BCM=y`, `CONFIG_CAN_GW=y`, `CONFIG_CAN_DEV=y` | Raw, Broadcast Manager, and kernel CAN Gateway (`can-gw`) compiled built-in `[VERIFIED-FOSS-SRC]` |
| **LGE Micom & Multi-CAN** | `CONFIG_LGE_MICOM=y`, `CONFIG_LGE_MICOM_USE_COMMON_DRV=y`, `CONFIG_LGE_MULTIPLE_CAN_INTERFACE=y`, `CONFIG_LGE_EXTENDED_CAN_ID=y` | `spi1.0` (`micom_if`) registers **three** read-only SocketCAN netdevs (`can0`, `can1`, `can2`) with 11-bit and 29-bit extended frame support `[VERIFIED-FOSS-SRC]` `[VERIFIED-CAR-TEST]` |
| **LGE UART Tap (`ttyhook`)** | `CONFIG_LGE_TTY_HOOK=y` | Built-in Netlink (`31`) passive TX/RX sniffer for `ttyS1` (Micom), `ttyS0` (BT), `ttyACM1` (GPS), `ttyACM0` `[VERIFIED-FOSS-SRC]` |
| **Video & IPU4 CSI-2** | `CONFIG_VIDEO_INTEL_IPU4=y`, `CONFIG_INTEL_IPU4_BXT_GP_PDATA=y`, `CONFIG_INTEL_IPU4_MAX9288=y`, `CONFIG_INTEL_IPU4_MAX9288_INCAM=y`, `CONFIG_INTEL_IPU4_ADV7282=y`, `CONFIG_VIDEO_CRLMODULE=y` | Dual GMSL LVDS deserializers (`MAX9288` on `5-a048` & `MAX9288_INCAM` on `6-a048`) + CVBS decoders (`ADV7282`, `tw9912`). **`CONFIG_USB_VIDEO_CLASS` (`uvcvideo`) is unset** in stock `.config` but compilable as an out-of-tree/in-tree `.ko` `[VERIFIED-FOSS-SRC]` |
| **Display Link** | `CONFIG_LGE_LCD=y`, `CONFIG_LGE_LCD_GMSL2_GLSM_BRIDGE=y` | `1920x720` HDMI-A-1 serialized over Maxim `MAX96751` (`3-0040`) -> `MAX96752` (`3-0048`/`3-004a`) GMSL2 bridge `[VERIFIED-FOSS-SRC]` `[VERIFIED-CAR-TEST]` |
| **Audio & Voice DSP** | `CONFIG_SND_SOC_INTEL_SKYLAKE=m`, `CONFIG_SND_SOC_INTEL_BXT_LGEAVN_MACH=m`, `CONFIG_SND_USB_AUDIO=m`, `CONFIG_LGE_REAR_COMM=m` (`"fm8802"`) | Broxton SST DSP (`broxton-lgeavn`) + Fortemedia `FM8802` voice/ICC DSP on I2C `4-0060` `[VERIFIED-FOSS-SRC]` `[VERIFIED-CAR-TEST]` |
| **USB CarPlay & Ethernet** | `CONFIG_LGE_CARPLAY=y`, `CONFIG_LGE_MFD=m`, `CONFIG_USB_F_IAP2=m`, `CONFIG_USB_RTL8152=m`, `CONFIG_USB_NET_AX88179_178A=m`, `CONFIG_USB_NET_CDCETHER=m`, `CONFIG_USB_NET_CDC_NCM=m` | Kernel USB role-switching (`/dev/mfd-iap2`), iAP2 USB gadget function, and standard USB-Ethernet drivers `[VERIFIED-FOSS-SRC]` |

---

## 2. Physical Board I2C, SPI & GPIO Hardware Map

Cross-referencing `arch/x86/platform/bxt/lge-board.c`, `drivers/lge/lcd/lcd_wide.c`, `drivers/media/platform/intel-ipu4/intel-ipu4-bxt-gp-pdata.c`, and live `/sys/bus/{i2c,spi}/devices` enumeration from the physical EU IONIQ 6 (`AI-PROBE.log` / `DIGITAL-KEY-PROBE.log`) yields the complete board bus map `[VERIFIED-FOSS-SRC]` `[VERIFIED-CAR-TEST]`:

| Bus / Address | Kernel Driver / Name | Hardware Component & Role | Confidence |
|---|---|---|---|
| `i2c-0` `0-a042` | `crlmodule` (`ADV7282 CVBS`) | Analog CVBS video decoder -> IPU4 MIPI CSI-2 Port 2 (`130 MHz` link) | `[VERIFIED-FOSS-SRC]` |
| `i2c-3` `3-0029` | `siw_touch` | Silicon Works (`SiW`) touchscreen controller (`1920x720` panel) | `[VERIFIED-FOSS-SRC]` `[VERIFIED-CAR-TEST]` |
| `i2c-3` `3-0040` | `ser` (`lcd_wide.c`) | Maxim `MAX96751` GMSL2 display serializer (`DEV_ID 0x83`) | `[VERIFIED-FOSS-SRC]` `[VERIFIED-CAR-TEST]` |
| `i2c-3` `3-0048` / `3-004a` | `des_new` / `des` (`lcd_wide.c`) | Maxim `MAX96752` GMSL2 display deserializer inside `12.3"` panel (`DEV_ID 0x82`) | `[VERIFIED-FOSS-SRC]` `[VERIFIED-CAR-TEST]` |
| `i2c-4` `4-0060` | `fm8802` (`rear_comm.c`) | Fortemedia `FM8802` echo-cancellation / in-car communication (ICC) voice DSP (`GPIO_FM8802_RESET=458`, `PWD=452`) | `[VERIFIED-FOSS-SRC]` `[VERIFIED-CAR-TEST]` |
| `i2c-5` `5-a048` | `crlmodule` (`MAX9288`) | Maxim `MAX9288` GMSL1 LVDS video deserializer #1 -> IPU4 CSI-2 Port 4 (`391.5 MHz`, `1280x720` / `1920x720` `UYVY` 16-bit primary RVM/360° SVM feed) | `[VERIFIED-FOSS-SRC]` `[VERIFIED-CAR-TEST]` |
| `i2c-6` `6-0045` | `tw9912` (`lge-board.c`) | Techwell/Intersil `TW9912` analog video decoder | `[VERIFIED-FOSS-SRC]` `[VERIFIED-CAR-TEST]` |
| `i2c-6` `6-a048` | `crlmodule` (`MAX9288_INCAM`) | Maxim `MAX9288` GMSL1 LVDS video deserializer #2 -> IPU4 CSI-2 Port 5 (`1280x720` `UYVY` 16-bit auxiliary `LGE-INCAM` / Korean AR/PVM camera input; chip populated on EU IONIQ 6 PCB) | `[VERIFIED-FOSS-SRC]` `[VERIFIED-CAR-TEST]` |
| `i2c-7` `7-0030`, `7-0033` | `max20037_30`, `max20037_33` | Maxim `MAX20037` dual USB automotive buck/charging & VBUS protection PMICs | `[VERIFIED-FOSS-SRC]` `[VERIFIED-CAR-TEST]` |
| `spi1.0` | `spi:micom_if` (`drivers/lge/micom/`) | High-speed interrupt-driven SPI link from Micom MCU (`MICOM_SS_N=419`, `MICOM_INT_8=335`, `MICOM_SLEEP_CONFIRM=449`, `MICOM_SPI_BANDWIDTH=450`) feeding `can0`, `can1`, `can2` + hardware variant straps | `[VERIFIED-FOSS-SRC]` `[VERIFIED-CAR-TEST]` |
| `spi2.0`, `spi3.0` | `spi:spidev` | User/tuner/peripheral SPI endpoints (`tab2` DAB/DMB/HD-Radio SPI datalink) | `[VERIFIED-FOSS-SRC]` `[VERIFIED-CAR-TEST]` |
| `/dev/gpio_ctl` | `gpio-ctl` (`gpio_ctl.c`) | Misc chardev (`0644`) with `GET_GPIO_PIN_VALUE` / `SET_GPIO_PIN_VALUE` ioctls + `ABL_EMMC_WDT_PIN` (`457`) sysfs control | `[VERIFIED-FOSS-SRC]` |

---

## 3. `drivers/lge/micom/` — True 3-Bus SPI SocketCAN Architecture & `can_debug`

### 3.1 Dual Micom Transport Split (SPI RX vs UART TX)

`drivers/lge/micom/micom_if_core.c` and `micom_if_handler.c` resolve why real-vehicle CAN behavior differs fundamentally from single-bus `vcan0` assumptions `[VERIFIED-FOSS-SRC]` `[VERIFIED-CAR-TEST]`:

1. **SPI `spi1.0` (`micom_if`) -> 3 Read-Only SocketCAN Netdevs (`can0`, `can1`, `can2`):**
   - On falling-edge IRQ (`GPIO 335`), `micom_irq_handler()` clocks fixed `MICOM_PACKET_LEN` frames (`0xAA` header + 16-bit big-endian `cmd` + `datalen` + payload + XOR checksum), automatically scaling to **5-packet bursts (`SPI_BW_BURST_SIZE = 5`)** whenever `GPIO 450` (`MICOM_SPI_BANDWIDTH`) asserts `SPI_BW_HIGH (0)` `[VERIFIED-FOSS-SRC]`.
   - With `CONFIG_LGE_MULTIPLE_CAN_INTERFACE=y` and `CONFIG_LGE_EXTENDED_CAN_ID=y`, `micom_spi_probe()` allocates **three** Linux CAN devices and routes incoming Micom opcodes by physical vehicle bus `[VERIFIED-FOSS-SRC]`:

   | Linux Netdev | `micom_drv` Pointer | Micom SPI Opcodes | Vehicle CAN Bus Role | Frame Format (`CONFIG_LGE_EXTENDED_CAN_ID=y`) |
   |---|---|---|---|---|
   | **`can0`** | `priv->net` (`can_netdev`) | `0x8401` (`MICOM_TX_CAN_1_EVENT`), `0x8404` (`MICOM_TX_CAN_2_EVENT`), `0x8289` (`MICOM_M_CAN_RESPONSE`), `0x8481`/`0x8482` (`MICOM_EXT_MM_CAN_*`) | **MM-CAN** (Multimedia CAN) | 11-bit: `id = (d[2]<<8)\|d[3]`, `dlc = d[4]`, `data = d[5..12]`<br/>29-bit (`0x8481`/`0x8482`): `id = ((d[0]\|0x80)<<24)\|(d[1]<<16)\|(d[2]<<8)\|d[3]` (`CAN_EFF_FLAG` set) |
   | **`can1`** | `priv->net_1` (`can1_netdev`) | `0x8801` (`MICOM_TX_C_CAN_EVENT`), `0x828A` (`MICOM_I_CAN_RESPONSE`), `0x8881`/`0x8882` (`MICOM_EXT_C_CAN_*`) | **C-CAN / I-CAN** (Chassis / Powertrain / Gateway CAN — primary high-rate bus on EU IONIQ 6!) | Same 11-bit (`0x8801`/`0x828A`) and 29-bit `CAN_EFF_FLAG` (`0x8881`/`0x8882`) layout |
   | **`can2`** | `priv->net_2` (`can2_netdev`) | `0x8701` (`MICOM_TX_B_CAN_EVENT`) | **B-CAN** (Body CAN) | 11-bit: `id = (d[2]<<8)\|d[3]`, `dlc = d[4]`, `data = d[5..12]` |

2. **Why `ip link show can0` Reports `state DOWN` While Delivering 370–480+ Frames/s:**
   - Stock userspace never runs `ip link set can0 up` (`open_candev()`). Instead, `micom_can_handle_event()` allocates `skb = alloc_can_skb(...)` and calls `netif_receive_skb(skb)` unconditionally from the SPI workqueue `[VERIFIED-FOSS-SRC]`.
   - In `net/can/af_can.c`, `can_receive()` (`lines 675-707`) delivers every incoming `skb` to `can_rx_alldev_list` (`can_ifindex = 0`) and per-device `PF_CAN` raw/BCM filter lists **without checking `IFF_UP`** (only outbound `can_send()` at `line 259` checks `IFF_UP`) `[VERIFIED-FOSS-SRC]`.
   - **Mandatory Agent Rule for CAN Daemons:** Never gate SocketCAN health on `IFF_UP` (`SIOCGIFFLAGS`), and always bind either to **`addr.can_ifindex = 0` (all CAN buses)** or open **`can0` + `can1` + `can2`** concurrently (`can1` carries ~85% of powertrain/cluster/chassis traffic on the physical EU IONIQ 6) `[VERIFIED-CAR-TEST]` `[VERIFIED-FOSS-SRC]`.

3. **SocketCAN TX is a Kernel No-Op (`micom_start_xmit`):**
   - `micom_start_xmit()` (`micom_if_core.c:518-524`) contains only `return NETDEV_TX_OK;` `[VERIFIED-FOSS-SRC]`. Writing to a `PF_CAN` socket on `can0`/`can1`/`can2` can **never** transmit onto the physical vehicle bus; all real outbound CAN requests travel over UART `/dev/ttyS1` via `micommanager_userspace` (`SetCANMicomRecv` / `SetExtMMCanTxReq`).

### 3.2 `/sys/module/micom/parameters/*` Hardware & Variant Straps (`0644`)

During early SPI init, Micom sends `MICOM_HW_VERSION_EVENT` (`0x8399`) and `MICOM_HW_VERSION_EVENT_2` (`0x839A`), populating readable sysfs parameters under `/sys/module/micom/parameters/` `[VERIFIED-FOSS-SRC]`:

- **Vehicle & Market:** `car_type` (`55 = CAR_TYPE_CE` -> IONIQ 6; `38 = NE` -> IONIQ 5; full enum `0..97` in `micom_if_handler.h`), `oem_type` (`0 = HMC`, `1 = KMC`), `country` (`0x00 = KOREA`, `0x01 = USA`, `0x05 = EU`, `0x06 = CANADA`, `0x0C = AU`), `product_id`, `optBodyType` (`1 = Sedan`, `2 = SUV`, `3 = CUV`), `optUNECE` (`0/1`), `optCanDBGen` (`0 = Gen2`, `1 = Gen3_Low`, `2 = Gen3_High`).
- **Powertrain & Performance:** `eco_type` (`0x00 = None`, `0x01 = HEV`, `0x02 = PHEV`, `0x03 = EV`, `0x04 = FCEV`, **`0x05 = N MODE`**), `optNSport` (`0/1`).
- **Audio, Display & Camera:** `lcd_type` (`0 = 10.25"`, `1/2 = 8"`, `3 = 12.3"`), `seperated_lcd`, `camera_type` (`0x00 = RVM-A CVBS`, `0x08 = RVM-B CVBS`, `0x10 = RVM-C CVBS`, **`0x18 = SVM-B LVDS 21:9`**, **`0x20 = SVM-A LVDS 16:9`**, **`0x28 = RVM-C LVDS`**), `cam_view_state` (`0 = OFF`, `1 = ON` updated live on `0x83A2`), `optExtAmp` (`0 = Internal`, `1 = External`), `optAmpMakerID` (`0x01 = Mobis_new`, `0x02 = Beats`, `0x03 = Harman_Becker_new`, `0x04 = BOSE_new`), `optMIC` (`0 = 1-Mic`, `1 = 2-Mic`), `optModem`, `boot_reason` (`0x00..0x27`), `factory_mode`, `secure_console`.

### 3.3 Local Zero-Vehicle-TX CAN Frame Injector (`/sys/kernel/debug/can_debug/`)

`micom_if_debugfs.c` registers `/sys/kernel/debug/can_debug/` (`0644` files: `can_interface`, `can_id`, `can_dlc`, `can_data`, `put`) `[VERIFIED-FOSS-SRC]`. Writing to these files synthesizes an `sk_buff` and injects it straight into `netif_receive_skb()` on `can0` (`0`), `can1` (`1`), or `can2` (`2`) **purely inside the Linux kernel**, allowing safe parked testing of how `AppSetup`, `AppCamera`, `AppHomeScreen`, or custom daemons react to specific CAN frames without transmitting a single bit to Micom or vehicle ECUs:

```sh
# Inject a local-only test 11-bit frame (e.g. 0x408) onto can1 inside Linux only (ZERO vehicle bus TX):
mount -t debugfs none /sys/kernel/debug 2>/dev/null || true
echo 1 > /sys/kernel/debug/can_debug/can_interface
echo 0x00000408 > /sys/kernel/debug/can_debug/can_id
echo 8 > /sys/kernel/debug/can_debug/can_dlc
echo 0x0102030405060708 > /sys/kernel/debug/can_debug/can_data
echo 1 > /sys/kernel/debug/can_debug/put
```

---

## 4. `drivers/lge/ttyhook/` — Non-Intrusive Kernel UART Sniffer (`NETLINK_TTYHOOK_SERVICE = 31`)

Because `CONFIG_LGE_TTY_HOOK=y` is built into the production kernel (`drivers/lge/ttyhook/ttyhook.c`), the Linux TTY/serial/ACM layer includes an official zero-hook Netlink tap `[VERIFIED-FOSS-SRC]`:

- **Sysfs Controls (`/sys/devices/platform/ttyhook/`):**
  - `ttyhook_name` (default `"ttyACM1"`): write `"ttyS1"` (Micom `115200 8N1`), `"ttyS0"` (Bluetooth HCI UART), `"ttyACM1"` (GPS), or `"ttyACM0"` (SXM).
  - `ttyhook_txrx` (default `RX:1, TX:0`): write `"TX:1"` and `"RX:1"` to capture both directions (`ttyhook_netlink_bind_count` stays `0` overhead when no Netlink client is bound!).
- **Netlink Socket Format:** Bind `socket(AF_NETLINK, SOCK_RAW, 31)` to multicast group `1` (`nl_groups = 1`). Each `nlmsg_data(nlh)` begins with a packed 16-byte `struct sttyhook`:
  ```c
  struct sttyhook {
      uint32_t len;      /* 16 + payload_len */
      uint32_t magic;    /* 0x484F4F4B ('HOOK') */
      uint32_t type;     /* 1 = TX (HU -> MCU), 2 = RX (MCU -> HU) */
      uint32_t seq;      /* monotonic sequence counter */
      uint8_t  data[];   /* raw UART bytes (e.g. 0xAA + op_hi + op_lo + len + ... + xor) */
  } __attribute__((packed));
  ```
- **Why this matters:** Eliminates any need to `LD_PRELOAD` `micommanager_userspace` or MITM `/dev/ttyS1` when reverse-engineering undocumented Micom opcodes on a real vehicle `[VERIFIED-FOSS-SRC]`.

---

## 5. USB Role-Switch (`/dev/mfd-iap2`), Broxton Audio (`bxt_lgeavn`) & `ConnMan` Patches

1. **USB Dual-Role & CarPlay Gadget (`drivers/lge/mfd/mfd-iap2.c`, `lge_usb_adapter.c`):**
   - `/dev/mfd-iap2` (`0644`) switches Front USB1 between Host (`USB1_MODE_IS_HOST = 0`) and iAP2 Device (`USB1_MODE_IS_DEVICE = 1`) via `intel_usb_mux` `extcon`, and can pulse VBUS (`F_USB_VBUS_EN_PIN_7TH`, `2000 ms` default `vbus_discon_tmo`) for clean phone re-enumeration `[VERIFIED-FOSS-SRC]`.
2. **Broxton-P ASoC Machine Driver (`sound/soc/intel/boards/bxt_lgeavn.c`):**
   - Registers card `"broxton-lgeavn"` (`lgeavn_machine`) over PCI DSP `0000:00:0e.0` with 9 dynamic Front-End PCMs (`SSP0/1/3/4/5/52 Playback`, `SSP0/2/3 Capture`) routed to 6 Back-End I2S SSP links (`SSP0-Codec`..`SSP5-Codec`, `SSP2-Codec = MIC`) `[VERIFIED-FOSS-SRC]`.
3. **Fortemedia `FM8802` Voice/ICC DSP (`drivers/lge/rear_comm/rear_comm.c`):**
   - Exposes I2C `4-0060` tuning profiles (`RCOMM_MODE_ICC_INTERNAL`, `RCOMM_MODE_BYPASS`, `RCOMM_MODE_ICC_EXTERNAL`, `RCOMM_MODE_FACTORY_2MIC`) for cabin microphone echo cancellation and Driver/Passenger Talk `[VERIFIED-FOSS-SRC]`.
4. **`ConnMan 1.29` LGE/HKMC Customizations (`connman-1.29/include/lgefeatures.h`, `plugins/tembridge.c`):**
   - `CONFIG_CARPLAY_WIRELESS_REQ` (7-day Wireless CarPlay DHCP lease), `HKMC2_1` last-used Wi-Fi autoconnect priority, `CONFIG_SEND_SERVICES_CHANGED_WITHOUT_SORTING` (Gen5W single-AP `AppSetup` UI refresh fix), `bluetooth_vbt.c`, and `tembridge.c` (`com.lge.temil` D-Bus SIM monitor bridging `br0`/`tem0` on `198.18.50.1/16` -> `198.18.50.97` telematics modem) `[VERIFIED-FOSS-SRC]`.

---

## 6. Building Loadable Kernel Modules (`.ko`) Against `4.1.27-abl`

Because `CONFIG_MODULES=y` is active without `CONFIG_MODULE_SIG_FORCE` or `CONFIG_MODVERSIONS`, missing hardware drivers (most notably **`uvcvideo.ko` + `videobuf2-vmalloc.ko`** for 1080p/2K USB UVC front dashcams, **`uinput.ko`** for virtual input injection, or **`tun.ko`** for VPN tunnels) can be compiled directly from the official `IAH1483SKDG_260128` `kernel-apl` tree `[VERIFIED-FOSS-SRC]`:

1. **Match `UTS_RELEASE` (`4.1.27-abl`) & Silvermont ISA:**
   - Ensure `LOCALVERSION` produces `vermagic=4.1.27-abl SMP preempt mod_unload` (verify against `modinfo` of an existing rootfs `.ko` under `/lib/modules/4.1.27-abl/`).
   - Keep `.config` identical to `kernel-apl/.config` for core struct layouts, toggling only the desired module to `=m` (e.g., `CONFIG_MEDIA_USB_SUPPORT=y`, `CONFIG_USB_VIDEO_CLASS=m`, `CONFIG_VIDEOBUF2_VMALLOC=m`), then run `make ARCH=x86_64 CROSS_COMPILE=x86_64-linux-gnu- modules_prepare && make ARCH=x86_64 M=drivers/media/usb/uvc modules`.
2. **Stage in `/rw_data/<mod>/modules/`:**
   - Apply `/sbin/chsmack -a "_"` and load via `insmod` from `/rw_data/` (never modify `/lib/modules` on read-only `/`). Guard loading with a one-shot boot counter so any fault self-heals cleanly on reboot `[INFERRED-NEEDS-CAR-TEST]`.
