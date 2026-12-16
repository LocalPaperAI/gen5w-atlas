# Recipe: Triggering Native Translucent OSD Toasts (`AppOSDManager`)

> **Goal:** Display non-blocking, translucent top-banner OSD notifications via `AppOSDManager` over active HMI applications (Home Screen, Media/Radio, and potentially active CarPlay/Android Auto projection) without stealing touch focus or spawning modal popups.

---

## 1. Architecture & Confidence Summary

Gen5W_L (`CE_E.EUR.S5W_L.001.001.260128`, 1920×720 HDMI1) separates main application rendering from global overlays at the Weston IVI compositor level:

- **IVI OSD Routing:** Weston loads `ivi-shell.so` with `ias-backend.so`, `ivi-window-manager.so`, and `ivi-controller.so` (`[VERIFIED-LIVE-VM]`). `ivi-window-manager.so` maintains distinct layout paths for status-bar-OSD, notification, volume-OSD, and popup surfaces (`set_osd_surface_layout()` resolves the layer from the surface's layer field) (`[VERIFIED-DISASM]`).
- **Dedicated OSD Process:** `AppOSDManager` (`Smack` label `_`) is a standalone process distinct from `NotificationManager` (IVI surface `1030`) and `SystemPopup` (`/app/share/SystemPopup/qml_eco3.0/`) (`[VERIFIED-LIVE-VM]`, `[VERIFIED-DISASM]`). Its QML presentation lives under `/app/share/AppOSDManager/qml_eco3.0/mainOSD.qml`, driven by predefined definitions in `/app/share/AppOSDManager/systemOSD/systemOSD.xml` (`[VERIFIED-LIVE-VM]`).
- **Live Home Screen Overlay:** Invoking `NotifySystemOSDRequest(0, 300, 0, 1)` on the `AppOSDManager` session-bus endpoint rendered a translucent gray full-width top banner (*"This feature is not available while recording."*, key `STR_VM_OSD_FEATUREUNAVAILABLE`, configured `timeout=50`) over the 1920×720 Home Screen, which auto-dismissed ~5–6 seconds later (`[VERIFIED-LIVE-VM]`).
- **Projection (`AppProjection`) Behavior:** `AppProjection` renders on IVI surface `2110` (with CarPlay H.264 video on `ivi-surface-id=4010`) (`[VERIFIED-DISASM]`). Because `ivi-window-manager.so` routes OSD surfaces separately from application surfaces, `AppOSDManager` banners are expected to composite above active CarPlay/Android Auto sessions, though an active connected-phone projection capture was not exercised on the VM (`[INFERRED-NEEDS-CAR-TEST]`).

---

## 2. Verified D-Bus Endpoint & Signatures

`AppOSDManager` listens on the **application session bus**, NOT the system bus (`/run/dbus/system_bus_socket`) (`[VERIFIED-LIVE-VM]`, `[VERIFIED-DISASM]`).

| Parameter | Verified Value | Evidence |
|---|---|---|
| **Bus** | Session bus (`DBUS_SESSION_BUS_ADDRESS` via `/tmp/session_appmgr.env` or `/tmp/session_appmgr`) | `[VERIFIED-DISASM]` |
| **Service** | `com.lge.hkmc.avn.appfunc.AppOSDManager` | `[VERIFIED-LIVE-VM]` |
| **Object Path** | `/com/lge/hkmc/avn/appfunc/AppOSDManager` | `[VERIFIED-LIVE-VM]` |
| **Interface** | `com.lge.hkmc.avn.appfunc.appInterface` | `[VERIFIED-LIVE-VM]` |
| **System OSD Method** | `NotifySystemOSDRequest(i appId, i index, i plane, i show)` (overload adds `i priority`) | `[VERIFIED-LIVE-VM]` |
| **Generic OSD Methods** | `NotifyOSDRequest(ay)`, `NotifyOSDRequest(ay, i)`, `NotifyOSDRequestHide(ay)` | `[VERIFIED-LIVE-VM]` |

> **Important Payload Caveats:**
> - **`NotifySystemOSDRequest` uses integer IDs, not strings:** The `index` argument indexes `/app/share/AppOSDManager/systemOSD/systemOSD.xml` (e.g. `300` -> `STR_VM_OSD_FEATUREUNAVAILABLE`) (`[VERIFIED-LIVE-VM]`).
> - **Do NOT send invented `@OSD:` text to `NotifyOSDRequest(ay)`:** The generic method takes a raw D-Bus byte array (`ay`), not a string, and `AppOSDManager`'s string inventory contains no `@OSD:` token (`[VERIFIED-LIVE-VM]`, `[VERIFIED-DISASM]`). The exact binary struct layout expected by `NotifyOSDRequest(ay)` remains unresolved (`[INFERRED-NEEDS-CAR-TEST]`).
> - **Root object introspection note:** Introspecting `/` on `com.lge.hkmc.avn.appfunc.AppOSDManager` returns empty (`introspected_root: false` in `catalogs/dbus-interfaces.yaml`) (`[VERIFIED-LIVE-VM]`). Always target `/com/lge/hkmc/avn/appfunc/AppOSDManager` directly.
> - **Custom arbitrary text options:** Either inspect `/app/share/AppOSDManager/systemOSD/systemOSD.xml` for an appropriate stock index (`[VERIFIED-LIVE-VM]`), or pair a custom QML overlay on `/app/share/AppOSDManager/qml_eco3.0/mainOSD.qml` (via [`recipes/safe-qml-overlay.md`](safe-qml-overlay.md)) with an existing trigger index (`[INFERRED-NEEDS-CAR-TEST]`).

---

## 3. Environment & Smack Prerequisites

1. **Session Bus Address Discovery:**
   `Dbuslaunch.sh` writes the live session bus address to `/tmp/session_appmgr` and exports `DBUS_SESSION_BUS_ADDRESS` in `/tmp/session_appmgr.env` (`[VERIFIED-DISASM]`). As a fallback in root debug shells, you can read `DBUS_SESSION_BUS_ADDRESS` from `/proc/<AppOSDManager_PID>/environ` (`[VERIFIED-LIVE-VM]`).
2. **Smack MAC Context:**
   - `AppOSDManager` runs with the Smack floor label `_` (`[VERIFIED-LIVE-VM]`).
   - An unconfined root shell or a custom daemon/script labeled `_` (using `/sbin/chsmack -a "_"`) can talk to the session bus without relaxing Smack policy (`[VERIFIED-LIVE-VM]`).
   - Do NOT edit `/etc/smack/accesses.d/` or relabel OEM binaries. If you compile a native C/C++ or QtDBus caller instead of calling `dbus-send`, follow [`recipes/cross-compile-atom.md`](cross-compile-atom.md) (`-march=silvermont -mno-avx -mno-avx2 -mno-fma -mno-bmi -mno-bmi2`, `glibc <= 2.25` or static `musl`) so the binary does not `SIGILL` on the real Atom x5-A3930 head unit.

---

## 4. Copy-Pasteable Shell Helper (`send-osd-toast.sh`)

Save this POSIX `sh` / BusyBox-compatible helper on the target under `/rw_data/custom_osd/bin/send-osd-toast.sh` (`chmod 0755`, `/sbin/chsmack -a "_"`):

```sh
#!/bin/sh
# Send a rate-limited system OSD banner via AppOSDManager on Gen5W_L
# Usage:
#   send-osd-toast.sh --test
#   send-osd-toast.sh <index> [appId=0] [plane=0] [show=1] [priority]
set -eu

COOLDOWN_SEC=4
STAMP_FILE="/tmp/custom_osd_last.ts"

# 1. Load session bus address (required; AppOSDManager is NOT on --system)
if [ -z "${DBUS_SESSION_BUS_ADDRESS:-}" ]; then
  if [ -r /tmp/session_appmgr.env ]; then
    # shellcheck disable=SC1091
    . /tmp/session_appmgr.env
    export DBUS_SESSION_BUS_ADDRESS
  elif [ -r /tmp/session_appmgr ]; then
    DBUS_SESSION_BUS_ADDRESS="$(cat /tmp/session_appmgr)"
    export DBUS_SESSION_BUS_ADDRESS
  else
    OSD_PID="$(pidof AppOSDManager 2>/dev/null | awk '{print $1}' || true)"
    if [ -n "$OSD_PID" ] && [ -r "/proc/${OSD_PID}/environ" ]; then
      DBUS_SESSION_BUS_ADDRESS="$(tr '\0' '\n' < "/proc/${OSD_PID}/environ" \
        | sed -n 's/^DBUS_SESSION_BUS_ADDRESS=//p' | head -n 1)"
      export DBUS_SESSION_BUS_ADDRESS
    fi
  fi
fi

if [ -z "${DBUS_SESSION_BUS_ADDRESS:-}" ]; then
  echo "ERROR: DBUS_SESSION_BUS_ADDRESS unavailable (/tmp/session_appmgr* missing)" >&2
  exit 1
fi

# 2. Parse arguments (default --test uses the verified benign index 300)
if [ "${1:-}" = "--test" ] || [ $# -eq 0 ]; then
  INDEX=300
  APP_ID=0
  PLANE=0
  SHOW=1
  PRIORITY=""
else
  INDEX="${1:?Usage: send-osd-toast.sh <index> [appId] [plane] [show] [priority]}"
  APP_ID="${2:-0}"
  PLANE="${3:-0}"
  SHOW="${4:-1}"
  PRIORITY="${5:-}"
fi

# 3. Rate-limit guard (prevent OSD flooding / UI starvation)
NOW="$(date +%s 2>/dev/null || echo 0)"
if [ -r "$STAMP_FILE" ] && [ "$NOW" -gt 0 ]; then
  LAST="$(cat "$STAMP_FILE" 2>/dev/null || echo 0)"
  DIFF=$((NOW - LAST))
  if [ "$DIFF" -ge 0 ] && [ "$DIFF" -lt "$COOLDOWN_SEC" ]; then
    echo "SKIP: OSD cooldown active (${DIFF}s < ${COOLDOWN_SEC}s)" >&2
    exit 0
  fi
fi
printf '%s\n' "$NOW" > "$STAMP_FILE"

# 4. Dispatch NotifySystemOSDRequest (4-arg or 5-arg overload)
if [ -n "$PRIORITY" ]; then
  dbus-send --session --print-reply --reply-timeout=2000 \
    --dest=com.lge.hkmc.avn.appfunc.AppOSDManager \
    /com/lge/hkmc/avn/appfunc/AppOSDManager \
    com.lge.hkmc.avn.appfunc.appInterface.NotifySystemOSDRequest \
    "int32:${APP_ID}" "int32:${INDEX}" "int32:${PLANE}" "int32:${SHOW}" "int32:${PRIORITY}"
else
  dbus-send --session --print-reply --reply-timeout=2000 \
    --dest=com.lge.hkmc.avn.appfunc.AppOSDManager \
    /com/lge/hkmc/avn/appfunc/AppOSDManager \
    com.lge.hkmc.avn.appfunc.appInterface.NotifySystemOSDRequest \
    "int32:${APP_ID}" "int32:${INDEX}" "int32:${PLANE}" "int32:${SHOW}"
fi
```

### Verification Checklist

1. **Verify `AppOSDManager` is running and session bus is reachable:**
   ```sh
   pidof AppOSDManager
   . /tmp/session_appmgr.env && echo "$DBUS_SESSION_BUS_ADDRESS"
   ```
2. **Run the verified benign test over Home Screen (`[VERIFIED-LIVE-VM]`):**
   ```sh
   sh /rw_data/custom_osd/bin/send-osd-toast.sh --test
   ```
   - Expected D-Bus output: `method return sender=:...` (`NotifySystemOSDRequest` is void; the return only confirms IPC delivery, NOT screen rendering) (`[VERIFIED-LIVE-VM]`).
   - Expected visual output: translucent gray top banner appears across the 1920px width and clears automatically after ~5–6 seconds (`[VERIFIED-LIVE-VM]`).
3. **Validate over active CarPlay / Android Auto (`[INFERRED-NEEDS-CAR-TEST]`):**
   - Connect a phone in a parked vehicle, launch CarPlay or Android Auto full-screen, re-run `--test`, and confirm the banner composites cleanly above `AppProjection` (surface `2110` / `4010`) and returns touch focus cleanly afterward.

---

## 5. Best Practices & Troubleshooting

### Focus-Safety & Driver-Safety Rules
- **Never steal focus:** `AppOSDManager` banners are passive overlays (`[VERIFIED-LIVE-VM]`). Do NOT substitute `SystemPopup` (`NotifySystemPopupRequest` / `NotifyIndexSystemPopupRequest`) for routine status toasts, as modal popups intercept touch input and require dismissal.
- **Enforce rate limiting:** Keep at least a 3–5 second cooldown between toasts (built into `send-osd-toast.sh` above) so background telemetry events never queue back-to-back banners.
- **Respect camera/reverse priority:** Avoid firing custom OSD notifications while reverse gear or Surround View Monitor (`AppCamera`, hardware video surface `4100`) is active.
- **Keep custom triggers brief:** Prefer short, infrequent alerts so driver distraction is minimized.

### Common Failure Modes

| Symptom | Likely Cause | Fix |
|---|---|---|
| `org.freedesktop.DBus.Error.ServiceUnknown` | Sent to `--system` instead of `--session`, or `DBUS_SESSION_BUS_ADDRESS` is empty | Source `/tmp/session_appmgr.env` or read `/tmp/session_appmgr` before calling `dbus-send` (`[VERIFIED-DISASM]`). |
| Empty introspection on `/` | `AppOSDManager` does not expose `Introspectable` on `/` (`introspected_root: false`) | Target `/com/lge/hkmc/avn/appfunc/AppOSDManager` explicitly (`[VERIFIED-LIVE-VM]`). |
| `method return` received, no banner shown | Invalid `index` (not in `/app/share/AppOSDManager/systemOSD/systemOSD.xml`), `show` not `1`, or priority suppressed | Verify `index` exists in `systemOSD.xml` and test first with verified index `300` (`0 300 0 1`) (`[VERIFIED-LIVE-VM]`). |
| `AccessDenied` / `EACCES` from a custom service | Caller running under a restrictive Smack domain or wrong binary label | Label helper scripts/daemons with `/sbin/chsmack -a "_"` (`[VERIFIED-LIVE-VM]`, `[VERIFIED-DISASM]`). |

---

## See Also

- [`subsystems/04-compositor-widgets-osd.md`](../subsystems/04-compositor-widgets-osd.md) — Weston IVI layers, `AppOSDManager` live test evidence, and QML paths.
- [`subsystems/05-projection-carplay-aa.md`](../subsystems/05-projection-carplay-aa.md) — `AppProjection` surfaces (`2110`, `4010`) and CarPlay/Android Auto layout.
- [`subsystems/01-boot-and-runtime.md`](../subsystems/01-boot-and-runtime.md) — `Dbuslaunch.service`, `/tmp/session_appmgr.env`, and Smack floor label rules.
- [`catalogs/dbus-interfaces.yaml`](../catalogs/dbus-interfaces.yaml) — Full D-Bus service, object, and `appInterface` method inventory.
- [`recipes/safe-qml-overlay.md`](safe-qml-overlay.md) — Safe bind-mount pattern if customizing `mainOSD.qml`.
- [`recipes/cross-compile-atom.md`](cross-compile-atom.md) — Compiler flags and ABI check for native Atom x5-A3930 callers.
