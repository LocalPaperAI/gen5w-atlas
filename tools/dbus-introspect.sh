#!/bin/sh
# Safe on-target D-Bus recursive introspector for Gen5W_L (BusyBox / POSIX sh compatible)
# Usage:
#   ./dbus-introspect.sh system [service_name]
#   ./dbus-introspect.sh session [service_name]
#
# Automatically loads DBUS_SESSION_BUS_ADDRESS from /tmp/session_appmgr when querying the session bus.

set -u

BUS="${1:-session}"
TARGET_SVC="${2:-}"

case "$BUS" in
  system)
    FLAG="--system"
    ;;
  session)
    FLAG="--session"
    if [ -z "${DBUS_SESSION_BUS_ADDRESS:-}" ]; then
      if [ -r /tmp/session_appmgr ]; then
        DBUS_SESSION_BUS_ADDRESS="$(cat /tmp/session_appmgr)"
        export DBUS_SESSION_BUS_ADDRESS
      elif [ -r /tmp/session_appmgr.env ]; then
        # shellcheck disable=SC1091
        . /tmp/session_appmgr.env
        export DBUS_SESSION_BUS_ADDRESS
      fi
    fi
    if [ -z "${DBUS_SESSION_BUS_ADDRESS:-}" ]; then
      echo "ERROR: DBUS_SESSION_BUS_ADDRESS not set and /tmp/session_appmgr unreadable" >&2
      exit 1
    fi
    ;;
  *)
    echo "Usage: $0 {system|session} [service_name]" >&2
    exit 2
    ;;
esac

if [ -n "$TARGET_SVC" ]; then
  SERVICES="$TARGET_SVC"
else
  SERVICES=$(dbus-send "$FLAG" --print-reply \
    --dest=org.freedesktop.DBus /org/freedesktop/DBus \
    org.freedesktop.DBus.ListNames 2>/dev/null \
    | grep 'string "' \
    | sed -E 's/.*string "([^"]+)".*/\1/' \
    | grep -v '^:' \
    | grep -v '^org.freedesktop.DBus$' \
    | grep -v '^org.freedesktop.systemd1$' \
    | sort -u)
fi

echo "=== BUS:$BUS ==="
for SVC in $SERVICES; do
  echo ">>> SVC:$SVC"
  QUEUE="/"
  VISITED=""
  DEPTH=0
  while [ -n "$QUEUE" ] && [ "$DEPTH" -lt 5 ]; do
    NEXT=""
    for OBJ in $QUEUE; do
      case " $VISITED " in
        *" $OBJ "*) continue ;;
      esac
      VISITED="$VISITED $OBJ"
      XML=$(dbus-send "$FLAG" --print-reply=literal --reply-timeout=1000 \
        --dest="$SVC" "$OBJ" \
        org.freedesktop.DBus.Introspectable.Introspect 2>/dev/null || true)
      if [ -n "$XML" ]; then
        echo "--- OBJ:$OBJ ---"
        printf '%s\n' "$XML"
        CHILDREN=$(printf '%s\n' "$XML" \
          | grep -oE '<node name="[^"]+"' \
          | sed -E 's/<node name="([^"]+)"/\1/')
        for C in $CHILDREN; do
          if [ "$OBJ" = "/" ]; then
            NEXT="$NEXT /$C"
          else
            NEXT="$NEXT $OBJ/$C"
          fi
        done
      fi
    done
    QUEUE="$NEXT"
    DEPTH=$((DEPTH + 1))
  done
done
