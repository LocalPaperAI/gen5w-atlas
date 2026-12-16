# Recipe: Custom Right-1/3 Split-Screen Widgets (`AssistantWindow` / `AppHomeScreen`)

> **Goal:** Render a custom passive, read-only QtQuick 2.x card in Gen5W_L's 640-pixel right-1/3 split-screen pane using a reversible, Smack-safe volatile bind-mount overlay with a boot-loop self-heal watchdog.

---

## 1. Architecture & Verified Geometry

On the 1920×720 wide display (`CE_E.EUR.S5W_L.001.001.260128`), `AppHomeScreen` (`Smack` label `App::home`) owns both the Home Screen dashboard and the `com.lge.hkmc.avn.appfunc.AssistantWindow` split-screen side pane (`[VERIFIED-LIVE-VM]`, `[VERIFIED-DISASM]`).

**Do not confuse the two widget host trees:**

| Target | QML Entry & Loader | Verified Geometry & Coordinates | Evidence |
|---|---|---|---|
| **Right-1/3 Split-Screen Pane (`AssistantWindow`)** | `/app/share/AssistantWindow/qml/main.qml` → `Screen_AppAW.qml` (or `Screen_AppAW4G.qml` when `AWModel.memCarSize` selects it) → `QHMI_RingList` | Local `x=0`, **`width=640`**; `y=0, height=720` in full mode, or **`y=90, height=630`** in non-full mode (leaving 90px for the status bar). Maps to the right 640px (`x=1280..1919`) alongside a 1280×720 main app/projection viewport. | `[VERIFIED-LIVE-VM]` local bounds; `[INFERRED-NEEDS-CAR-TEST]` global split session |
| **Home Screen Grid Tiles (`AppHomeScreen`)** | `/app/share/AppHomeScreen/qml_eco3.0/HomeScreen/Screen_HomeScreen_Widget.qml` → `QWidgetItem.qml` `Loader` | `naviWidget[0]` at `(12, 102)` `618×603`; `listWidget[0]` at `(642, 102)` `627×405`; `listWidget[1]` at `(1281, 102)` `627×405` (wide-screen tile). | `[VERIFIED-LIVE-VM]` |

### Key Verified Integration Details
- **Projection Coexistence:** `AppProjection` embeds both `(0, 0, 1920, 720)` and `(0, 0, 1280, 720)` CarPlay GStreamer sink configurations, and its QML places the split-screen side region at `x=1280`, width `640` (shared by Android Auto's side panel) (`[VERIFIED-DISASM]`).
- **AssistantWindow Context & Models:** Observed QML singletons/context objects include `AWModel` (`isSSShow`, `fullMode`, `showOSD`, `memCarSize`, transparency state), `AWDefinesModel`, `CARD_HMIEVENTS_AW`, `CARD_ENUMS_AW`, and `AWQML_Controller` (`[VERIFIED-LIVE-VM]`).
- **Home Screen & EV Context Models:** Observed QML references include `AppHomeModel`, `AppPHEVModel` (`batLevel`, `display_DTE`, `batteryConditionMode`, `pwrInstantHeat`, `supportV2L`, etc.), `ElectricityUseWidgetModelAW` (`batCarePercent`, `batteryPwrInstant`, `climatePercent`, `drivingPercent`, `electricPercent`, `heatPwrInstant`), and `QML_Handler` (`[VERIFIED-LIVE-VM]`). Their exact C++ `Q_PROPERTY` / `NOTIFY` contracts and singleton vs. context-property bindings remain `[INFERRED-NEEDS-CAR-TEST]`.
- **Qt Runtime Baseline:** Shipped QML targets Qt 5.4 / `QtQuick 2.x` (`[VERIFIED-LIVE-VM]`). Built-in widget plugins (such as `/app/plugins/RadioWidget`, model label `RadioPlugin`) are loaded through the model rather than direct overlay processes (`[VERIFIED-LIVE-VM]`).
- **Verification Scope:** The `Screen_AppAW.qml` file path, `QHMI_RingList` host, and 640×630/720 geometry are static-QML/VM verified (`[VERIFIED-LIVE-VM]`); end-to-end live custom widget rendering inside an active split-pane CarPlay session remains to be tested in the car (`[INFERRED-NEEDS-CAR-TEST]`).

---

## 2. Clean-Room Custom QML Widget Skeleton

Write a 100% original QtQuick 2.x component using only stock `QtQuick` primitives (zero verbatim OEM QML, zero OEM image/font paths). Size the root `Item` dynamically (`anchors.fill: parent` or `width: 640; height: 630` fallback) so it fits both `640×630` (`y=90`) and `640×720` (`y=0`) split-pane modes cleanly.

Save as `/rw_data/custom_widget/qml/CustomSplitCard.qml`:

```qml
import QtQuick 2.0

// Clean-room passive read-only status card for the 640px right-1/3 split pane.
// Reads a local tmpfs JSON feed updated asynchronously by an external daemon.
Item {
    id: root
    width: parent ? parent.width : 640
    height: parent ? parent.height : 630

    property string feedUrl: "file:///tmp/custom_widget/state.json"
    property string cardTitle: "CUSTOM TELEMETRY"
    property string primaryValue: "--"
    property string secondaryValue: "Waiting for feed"
    property string updatedAt: "--:--:--"

    function pollFeed() {
        var xhr = new XMLHttpRequest();
        xhr.onreadystatechange = function() {
            if (xhr.readyState !== XMLHttpRequest.DONE)
                return;
            if (xhr.status === 200 || xhr.status === 0) {
                try {
                    if (!xhr.responseText || xhr.responseText.length === 0)
                        return;
                    var data = JSON.parse(xhr.responseText);
                    if (data.title !== undefined) cardTitle = String(data.title);
                    if (data.primary !== undefined) primaryValue = String(data.primary);
                    if (data.secondary !== undefined) secondaryValue = String(data.secondary);
                    if (data.ts !== undefined) updatedAt = String(data.ts);
                } catch (e) {
                    // Ignore partial or malformed reads without breaking the QML tree
                }
            }
        };
        xhr.open("GET", feedUrl);
        xhr.send();
    }

    Timer {
        interval: 1000
        running: root.visible
        repeat: true
        triggeredOnStart: true
        onTriggered: root.pollFeed()
    }

    Rectangle {
        anchors.fill: parent
        anchors.margins: 16
        radius: 12
        color: "#CC11161D"
        border.color: "#334C637A"
        border.width: 1

        Column {
            anchors.fill: parent
            anchors.margins: 24
            spacing: 14

            Text {
                text: root.cardTitle
                color: "#8CA3B8"
                font.pixelSize: 22
                font.bold: true
                elide: Text.ElideRight
                width: parent.width
            }

            Rectangle {
                width: parent.width
                height: 1
                color: "#22FFFFFF"
            }

            Text {
                text: root.primaryValue
                color: "#F2F6FA"
                font.pixelSize: 54
                font.bold: true
                elide: Text.ElideRight
                width: parent.width
            }

            Text {
                text: root.secondaryValue
                color: "#B8C7D6"
                font.pixelSize: 26
                wrapMode: Text.WordWrap
                width: parent.width
            }

            Item { width: 1; height: 12 }

            Text {
                text: "Updated: " + root.updatedAt
                color: "#6E8296"
                font.pixelSize: 18
            }
        }
    }
}
```

### Integrating into `Screen_AppAW.qml` (Non-Destructive Hook Pattern)

Instead of replacing OEM QML files wholesale, inject a lightweight `Loader` overlay inside `/app/share/AssistantWindow/qml/Screen_AppAW.qml` (or `Screen_AppAW4G.qml` if `AWModel.memCarSize` selects it on your vehicle variant) (`[VERIFIED-LIVE-VM]`):

1. Inspect the stock `/app/share/AssistantWindow/qml/Screen_AppAW.qml` on your target at runtime to locate its root container closing brace (`}`).
2. Insert a guarded `Loader` at the bottom of the root container pointing to `/tmp/overlays/custom_widget/CustomSplitCard.qml`, keeping its `visible` property bound to a safe runtime flag (or a small corner toggle) so the stock `QHMI_RingList` remains intact underneath (`[INFERRED-NEEDS-CAR-TEST]`):
   ```qml
   // === BEGIN custom_widget ===
   Loader {
       id: customSplitWidgetLoader
       anchors.fill: parent
       z: 50
       active: typeof AWModel !== "undefined" ? AWModel.isSSShow : true
       visible: active
       source: active ? "file:///tmp/overlays/custom_widget/CustomSplitCard.qml" : ""
   }
   // === END custom_widget ===
   ```
3. Ensure `CustomSplitCard.qml` is staged in `/tmp/overlays/custom_widget/` with `chmod 0644` and `/sbin/chsmack -a "_"` so `AppHomeScreen` (`App::home`) can read it via `file://` without `EACCES` (`[VERIFIED-LIVE-VM]`, `[VERIFIED-DISASM]`).

---

## 3. Non-Destructive Bind-Mount & Self-Heal Deployment

Following [`recipes/safe-qml-overlay.md`](safe-qml-overlay.md) and [`subsystems/01-boot-and-runtime.md`](../subsystems/01-boot-and-runtime.md):

- **Never remount `/` read-write.** Keep persistent mod files under `/rw_data/custom_widget/` and stage active overlays in tmpfs (`/tmp/overlays/custom_widget/`).
- **Coexist with prior mods:** Check `/proc/mounts` first. Read from the currently visible target file (which may already include another mod's overlay such as `ioniqapp` or `luce`), apply an idempotent marker-guarded patch (`=== BEGIN custom_widget ===`), and never stack duplicate mounts from the same mod (`[VERIFIED-LIVE-VM]`).
- **Mandatory Smack floor label (`_`):** Every staged QML file and any readable data file (`state.json`) MUST carry `/sbin/chsmack -a "_"`; otherwise `AppHomeScreen` (`App::home`) fails `open()` with `EACCES` (`lsm=SMACK action=denied`) (`[VERIFIED-LIVE-VM]`, `[VERIFIED-DISASM]`).
- **Boot-attempt self-heal watchdog:** Increment `/rw_data/custom_widget/boot_attempts` before applying the bind mount. Clear it to `0` once `AppHomeScreen` stays alive for >30 seconds. If `boot_attempts >= 2`, skip mounting so a QML typo never causes a UI boot loop.

Save as `/rw_data/custom_widget/bin/mount-split-widget.sh`:

```sh
#!/bin/sh
# Idempotent, Smack-clean, self-healing split-screen QML overlay for Gen5W_L
set -eu

MOD_NAME="custom_widget"
PERSIST_DIR="/rw_data/${MOD_NAME}"
STAGE_DIR="/tmp/overlays/${MOD_NAME}"
TARGET="/app/share/AssistantWindow/qml/Screen_AppAW.qml"
STAGED_TARGET="${STAGE_DIR}/Screen_AppAW.qml"
CARD_SRC="${PERSIST_DIR}/qml/CustomSplitCard.qml"
CARD_STAGE="${STAGE_DIR}/CustomSplitCard.qml"
ATTEMPT_FILE="${PERSIST_DIR}/boot_attempts"
MARKER="=== BEGIN ${MOD_NAME} ==="

mkdir -p "$PERSIST_DIR" "$STAGE_DIR"

# 1. Self-heal watchdog check
ATTEMPTS=0
if [ -r "$ATTEMPT_FILE" ]; then
  ATTEMPTS="$(cat "$ATTEMPT_FILE" 2>/dev/null || echo 0)"
fi
if [ "$ATTEMPTS" -ge 2 ]; then
  echo "WARN: ${MOD_NAME} disabled by self-heal (boot_attempts=${ATTEMPTS})" >&2
  exit 0
fi
printf '%s\n' "$((ATTEMPTS + 1))" > "$ATTEMPT_FILE"

# 2. Validate prerequisites
if [ ! -f "$TARGET" ] || [ ! -f "$CARD_SRC" ]; then
  echo "ERROR: missing target ($TARGET) or card ($CARD_SRC)" >&2
  exit 1
fi

# 3. Clean up any prior mount from this mod only (never stack duplicates)
if grep -q " ${TARGET} " /proc/mounts 2>/dev/null; then
  if [ -e "$STAGED_TARGET" ]; then
    umount "$TARGET" 2>/dev/null || true
  fi
fi

# 4. Stage CustomSplitCard.qml with Smack floor '_'
cp -f "$CARD_SRC" "$CARD_STAGE"
chmod 0644 "$CARD_STAGE"
/sbin/chsmack -a "_" "$CARD_STAGE"

# 5. Copy currently visible Screen_AppAW.qml (preserves other mods) and patch idempotently
cp -f "$TARGET" "$STAGED_TARGET"
if ! grep -q "$MARKER" "$STAGED_TARGET"; then
  # Insert Loader block right before the final closing '}' of the root QML item
  awk '
    { lines[NR] = $0 }
    END {
      last_brace = 0
      for (i = NR; i >= 1; i--) {
        if (lines[i] ~ /^[[:space:]]*}[[:space:]]*$/) {
          last_brace = i
          break
        }
      }
      if (last_brace == 0) exit 1
      for (i = 1; i < last_brace; i++) print lines[i]
      print "    // === BEGIN custom_widget ==="
      print "    Loader {"
      print "        id: customSplitWidgetLoader"
      print "        anchors.fill: parent"
      print "        z: 50"
      print "        active: typeof AWModel !== \"undefined\" ? AWModel.isSSShow : true"
      print "        visible: active"
      print "        source: active ? \"file:///tmp/overlays/custom_widget/CustomSplitCard.qml\" : \"\""
      print "    }"
      print "    // === END custom_widget ==="
      for (i = last_brace; i <= NR; i++) print lines[i]
    }
  ' "$STAGED_TARGET" > "${STAGED_TARGET}.new"
  mv -f "${STAGED_TARGET}.new" "$STAGED_TARGET"
fi

chmod 0644 "$STAGED_TARGET"
/sbin/chsmack -a "_" "$STAGED_TARGET"

# 6. Bind-mount read-only onto target
mount --bind "$STAGED_TARGET" "$TARGET"
mount -o remount,ro,bind "$TARGET" 2>/dev/null || true

echo "OK: mounted $STAGED_TARGET -> $TARGET (smack=$(/sbin/chsmack "$TARGET" 2>/dev/null || echo unknown))"

# 7. Background health reset after AppHomeScreen stays healthy for 30s
(
  sleep 35
  if pidof AppHomeScreen >/dev/null 2>&1; then
    printf '0\n' > "$ATTEMPT_FILE"
  fi
) &
```

> **Timing Note:** Best practice is to run `mount-split-widget.sh` **before** `ApplicationLauncher.service` starts `AppLauncher 3` and spawns `AppHomeScreen`, so no app restart is required (`[VERIFIED-DISASM]`). During VM development, if `AppHomeScreen` is already running, apply the bind mount and cleanly restart `AppHomeScreen` via `AppLauncher` (or let `AppLauncher` respawn it with its stock `-cv:... -vv:... -gui:3 ...` flags) (`[VERIFIED-LIVE-VM]`).

---

## 4. Safe Live Data Feed Patterns (Passive & Non-Blocking)

1. **Recommended — Decoupled Producer Daemon + Atomic Tmpfs JSON (`state.json`):**
   - Run a small native helper (cross-compiled per [`recipes/cross-compile-atom.md`](cross-compile-atom.md) and labeled `/sbin/chsmack -a "_"`) that passively subscribes to session-bus TMS `/Can` signals (`NotifyICANEachMsg(ay)`, `NotifyBCANEachMsg(ay)`) (`[VERIFIED-LIVE-VM]`) or a read-only `can0` socket (`[INFERRED-NEEDS-CAR-TEST]`).
   - Write validated values atomically into `/tmp/custom_widget/state.json` (`write .tmp` → `/sbin/chsmack -a "_"` → `chmod 0644` → `mv -f` to `state.json`) so QML never reads a half-written file and `App::home` always has read access.
   - Keeping IPC/CAN decoding outside `AppHomeScreen` ensures zero blocking on the Qt Quick render thread.
2. **Optional In-Process QML Bindings (`[INFERRED-NEEDS-CAR-TEST]`):**
   - If you read stock QML identifiers referenced in `AppHomeScreen` (such as `AppPHEVModel.batLevel`, `AppPHEVModel.display_DTE`, or `ElectricityUseWidgetModelAW.batteryPwrInstant` documented in [`subsystems/03-ev-telemetry-tms.md`](../subsystems/03-ev-telemetry-tms.md) `[VERIFIED-LIVE-VM]`), always guard them with `typeof ... !== "undefined"` checks in QML. Their C++ `Q_PROPERTY` / `NOTIFY` contracts and availability inside `AssistantWindow`'s exact QML context were not verified across every runtime state (`[INFERRED-NEEDS-CAR-TEST]`).
3. **Strict Passive Boundaries:**
   - **Never** invoke writable D-Bus methods such as `setUsageData` on `com.lge.hkmc.tms.vcrmapp` (`[VERIFIED-LIVE-VM]`).
   - **Never** transmit CAN frames or alter `can0` link/bitrate configuration (`[INFERRED-NEEDS-CAR-TEST]`).
   - **Never** add blocking synchronous `dbus-send` calls inside QML JavaScript handlers.

---

## See Also

- [`subsystems/04-compositor-widgets-osd.md`](../subsystems/04-compositor-widgets-osd.md) — `AssistantWindow` (`Screen_AppAW.qml`), `AppHomeScreen` (`QWidgetItem.qml`), and split-pane geometry.
- [`subsystems/03-ev-telemetry-tms.md`](../subsystems/03-ev-telemetry-tms.md) — Passive TMS `/Can` D-Bus signals and `AppPHEVModel` / `ElectricityUseWidgetModelAW` identifiers.
- [`subsystems/05-projection-carplay-aa.md`](../subsystems/05-projection-carplay-aa.md) — `AppProjection` `1280×720` split viewport and `x=1280` right-side region.
- [`subsystems/01-boot-and-runtime.md`](../subsystems/01-boot-and-runtime.md) — Boot unit ordering, Smack floor rules, and mod overlay coexistence.
- [`recipes/safe-qml-overlay.md`](safe-qml-overlay.md) — Core volatile bind-mount overlay template.
- [`recipes/native-osd-toast.md`](native-osd-toast.md) — Triggering non-blocking global OSD banners over split-screen or projection.
- [`recipes/cross-compile-atom.md`](cross-compile-atom.md) — Atom x5-A3930 ISA/ABI rules for any native data-feed daemon.
