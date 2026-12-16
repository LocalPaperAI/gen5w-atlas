# Recipe: Safe Non-Destructive QML & Config Overlays (Smack + Bind-Mount)

> **Goal:** Customize QML screens, widgets, or read-only configs on Gen5W_L without ever remounting `/` read-write, without breaking Smack confinement, and without colliding with other installed mods.

---

## 1. Core Principles

1. **Never modify `/` (root `ext4`):** `/` is mounted `ro` (`[VERIFIED-LIVE-VM]`). All customizations live in `/rw_data/<mod_name>/` (persistent) or `/tmp/<mod_name>/` (volatile) and are projected onto target paths with `mount --bind`.
2. **Smack Floor Label (`_`) is Mandatory:** Every file bind-mounted over `/app/share/...` or `/etc/...` MUST carry the Smack floor label `_` so that all confined processes (`App::home`, `App::setup`, `App::standbyclock`, `App::projection`, etc.) can read it (`[VERIFIED-LIVE-VM]` `/sbin/chsmack` is installed at `/sbin/chsmack`).
   - Without `_`, a file created by a `Privileged` or mod process inherits its creator's label and fails `open()` with `EACCES` (visible as `lsm=SMACK action=denied` in audit logs).
3. **Volatile Overlay & Instant Rollback:** Because bind mounts exist only in RAM, rebooting without your startup script restores 100% stock firmware automatically.
4. **Coexistence (Layering) with Other Mods:** Never blindly overwrite an already bind-mounted file. Check `/proc/mounts` first, copy the *currently visible* file (stock or prior mod) into your staging buffer, apply an idempotent patch (marker-guarded), and bind-mount the staged result.

---

## 2. Reusable Shell Template (`apply-qml-overlay.sh`)

```sh
#!/bin/sh
# Safe, idempotent, Smack-clean bind-mount overlay helper for Gen5W_L
set -eu

MOD_NAME="${1:?Usage: apply-qml-overlay.sh <mod_name> <target_path> <patched_file>}"
TARGET="${2:?}"
SRC="${3:?}"

STAGE_DIR="/tmp/overlays/${MOD_NAME}"
mkdir -p "$STAGE_DIR"

# 1. Verify target exists
if [ ! -f "$TARGET" ]; then
  echo "ERROR: target does not exist: $TARGET" >&2
  exit 1
fi

# 2. Avoid stacking duplicate mounts from the SAME mod on restart
STAGE_FILE="${STAGE_DIR}/$(basename "$TARGET")"
if grep -q " ${TARGET} " /proc/mounts 2>/dev/null; then
  # If already mounted from our own stage path, unmount cleanly first
  if [ -e "$STAGE_FILE" ]; then
    umount "$TARGET" 2>/dev/null || true
  fi
fi

# 3. Copy into tmpfs staging, set permissions and Smack floor label '_'
cp -f "$SRC" "$STAGE_FILE"
chmod 0644 "$STAGE_FILE"
/sbin/chsmack -a "_" "$STAGE_FILE"

# 4. Bind-mount read-only onto target
mount --bind "$STAGE_FILE" "$TARGET"
mount -o remount,ro,bind "$TARGET" 2>/dev/null || true

echo "OK: bind-mounted $STAGE_FILE -> $TARGET (smack=$(/sbin/chsmack "$TARGET" 2>/dev/null || echo unknown))"
```

---

## 3. Self-Heal & App Restart Pattern

QML files are parsed when a Qt5 application (`AppHomeScreen`, `AppSetup`, `AppStandbyClock`, `AppOSDManager`) loads its QML engine.

- **Best timing (Zero restart needed):** Apply bind mounts *before* `ApplicationLauncher.service` spawns the target app during boot.
- **Live hot-reload (during development/VM testing):**
  1. Verify your patched QML has valid syntax (no missing braces, valid imports matching Qt 5.4 / `QtQuick 2.x`).
  2. Apply the bind mount.
  3. Restart only the target app cleanly (letting `AppLauncher` respawn it with its exact stock `-cv:... -vv:... -gui:3 ...` flags, OR check `subsystems/01-boot-and-runtime.md` for `AppLauncher` supervision behavior).
- **Self-heal watchdog (recommended for production car mods):**
  - Before applying overlays at boot, check a boot-attempt counter in `/rw_data/<mod>/boot_attempts`.
  - Increment before mounting; clear to `0` once the target app stays alive for >30 seconds after UI ready.
  - If `boot_attempts >= 2`, skip mounting and log a fallback marker so a bad QML syntax edit can never cause a permanent UI crash loop.

---

## 4. See Also

- [`subsystems/01-boot-and-runtime.md`](../subsystems/01-boot-and-runtime.md) — Exact Smack label topology, boot order, and existing mod coexistence (`ioniqapp`, `luce`).
- [`catalogs/qml-injection-points.md`](../catalogs/qml-injection-points.md) — Verified QML entrypoints, singletons, and context properties.
- [`recipes/split-screen-widget.md`](split-screen-widget.md) — Concrete split-screen QML injection pattern.
