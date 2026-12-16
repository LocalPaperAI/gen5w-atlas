# Recipe: Cross-Compiling Native Binaries for Gen5W_L (Intel Atom x5-A3930 / glibc 2.25)

> **Why this matters:** The QEMU/KVM lab host typically runs a modern desktop/server CPU exposing `AVX`, `AVX2`, `FMA`, and `BMI1/BMI2` (`[VERIFIED-LIVE-VM]` host flags include `avx avx2 fma bmi1 bmi2`). The real EU IONIQ 6 head unit runs an **Intel Atom x5-A3930 (Silvermont)** with **SSE4.2 + AES-NI only** and **Yocto `glibc 2.25`** (`[VERIFIED-LIVE-VM]` `/lib/libc-2.25.so`). A binary that runs cleanly in QEMU will crash immediately with `SIGILL` on the real car if it contains a single `AVX`/`BMI`/`FMA` instruction, or fail dynamic loading if it references `GLIBC_2.26+`.

---

## 1. Compiler Flags (Required Baseline)

### Option A — Static `musl` (Recommended for standalone daemons/CLI tools)
Zero `glibc` symbol version risk; self-contained single ELF executable.

Using **Zig** (`zig cc` / `zig c++`) on macOS or Linux:
```bash
zig cc -target x86_64-linux-musl -mcpu=silvermont \
  -mno-avx -mno-avx2 -mno-fma -mno-bmi -mno-bmi2 \
  -O2 -static -s \
  -o mytool mytool.c
```

Using **x86_64-linux-musl-gcc** (or Alpine container):
```bash
x86_64-linux-musl-gcc \
  -march=silvermont -mtune=silvermont \
  -mno-avx -mno-avx2 -mno-fma -mno-bmi -mno-bmi2 \
  -O2 -static -s \
  -o mytool mytool.c
```

### Option B — Dynamic `glibc <= 2.25` (Required for `LD_PRELOAD` shims, Qt5/ALSA/Wayland plugins)
Using **Zig** targeting exact `glibc 2.25`:
```bash
zig cc -target x86_64-linux-gnu.2.25 -mcpu=silvermont \
  -mno-avx -mno-avx2 -mno-fma -mno-bmi -mno-bmi2 \
  -O2 -fPIC -shared \
  -o libmyshim.so myshim.c
```

Or with **GCC/Clang** against a Gen5W sysroot:
```bash
clang --target=x86_64-unknown-linux-gnu --sysroot=/path/to/gen5w-sysroot \
  -march=silvermont -mno-avx -mno-avx2 -mno-fma -mno-bmi -mno-bmi2 \
  -O2 -o mytool mytool.c
```

### Option C — Rust (`cargo` / `rustc`)
```bash
RUSTFLAGS="-C target-cpu=silvermont -C target-feature=-avx,-avx2,-fma,-bmi1,-bmi2" \
  cargo build --release --target x86_64-unknown-linux-musl
```

### Option D — Go
Go `GOAMD64=v1` restricts codegen to baseline x86-64 SSE2 (strictly safe on Silvermont; `v3` uses AVX2/BMI2 and WILL crash with `SIGILL`):
```bash
GOOS=linux GOARCH=amd64 GOAMD64=v1 CGO_ENABLED=0 \
  go build -ldflags="-s -w" -o mytool .
```

---

## 2. Mandatory Pre-Deploy ISA & ABI Gate Script

Run this check on every compiled binary or `.so` **before** copying to `/rw_data` or a car USB stick:

```bash
#!/usr/bin/env bash
set -euo pipefail
BIN="${1:?Usage: check-atom-abi.sh <elf-binary>}"

echo "=== 1. ELF Arch ==="
file "$BIN"
readelf -h "$BIN" | grep -E 'Machine:|Class:|Type:'

echo "=== 2. GLIBC Symbol Ceiling (must be <= 2.25) ==="
BAD_GLIBC=$(readelf --version-info -W "$BIN" 2>/dev/null \
  | grep -oE 'GLIBC_2\.[0-9]+(\.[0-9]+)?' \
  | sort -uV \
  | awk -F'[._]' '$2 == 2 && $3 > 25 { print }' || true)
if [ -n "$BAD_GLIBC" ]; then
  echo "FAIL: Forbidden GLIBC > 2.25 symbols found:"
  echo "$BAD_GLIBC"
  exit 1
fi
echo "OK: No GLIBC > 2.25 requirements."

echo "=== 3. Forbidden ISA Scan (AVX / AVX2 / FMA / BMI1 / BMI2 / F16C / ADX) ==="
# Disassemble and reject VEX/EVEX (ymm/zmm/v* ops) and BMI1/BMI2/FMA mnemonics
OBJDUMP="${OBJDUMP:-objdump}"
BAD_INSNS=$("$OBJDUMP" -d -M intel "$BIN" \
  | grep -E '\b(ymm[0-9]+|zmm[0-9]+|v[a-z0-9]+pd|v[a-z0-9]+ps|v[a-z0-9]+sd|v[a-z0-9]+ss|vmov|vpxor|vpadd|vpbroadcast|vzeroupper|vfmadd|vfmsub|vfnmadd|andn|bextr|blsi|blsmsk|blsr|tzcnt|bzhi|mulx|pdep|pext|rorx|sarx|shlx|shrx|adcx|adox)\b' \
  | head -n 20 || true)
if [ -n "$BAD_INSNS" ]; then
  echo "FAIL: Forbidden instructions for Atom x5-A3930 detected:"
  echo "$BAD_INSNS"
  exit 1
fi
echo "OK: Clean Silvermont ISA."
```

---

## 3. Storage & Execution Placement Notes

- Keep small native binaries in `/rw_data/<mod>/bin/` (persistent RW `ext4`, ~278 MB free on a cleaned real car).
- `/media/usb/...` is mounted `noexec` — use USB storage for read-only assets, offline maps, or ML weights, not directly executed binaries.
- For shared libraries or files read by Smack-confined apps (`App::home`, `App::setup`, etc.), apply the floor label `/sbin/chsmack -a "_" <file>` (`[VERIFIED-LIVE-VM]`).
