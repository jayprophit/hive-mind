#!/usr/bin/env bash
# Use an ephemeral emulator only. No physical devices, app installs or live delegation.
set -euo pipefail
sdk=${ANDROID_SDK_ROOT:-${ANDROID_HOME:?Android SDK required}}
export PATH="$sdk/cmdline-tools/latest/bin:$sdk/emulator:$sdk/platform-tools:$PATH"
tmp=$(mktemp -d)
export ANDROID_AVD_HOME="$tmp/avds"
mkdir -p "$ANDROID_AVD_HOME"
cleanup() {
  if [[ -n ${emu:-} ]]; then kill "$emu" 2>/dev/null || :; fi
  if [[ -n ${server:-} ]]; then kill "$server" 2>/dev/null || :; fi
  rm -rf "$tmp"
}
trap cleanup EXIT
if [[ ${GITHUB_ACTIONS:-} == true && ! -w /dev/kvm ]]; then
  sudo setfacl -m "u:$(id -un):rw" /dev/kvm
fi
test -w /dev/kvm
image='system-images;android-35;default;x86_64'
sdkmanager --install 'platform-tools' 'emulator' "$image" </dev/null
echo no | avdmanager create avd -n hive35 -k "$image"
emulator -avd hive35 -port 5580 -no-window -no-audio -no-snapshot -no-boot-anim -gpu swiftshader_indirect >"$tmp/emulator.log" 2>&1 &
emu=$!
device=(adb -s emulator-5580)
for i in {1..180}; do
  kill -0 "$emu" || { tail -40 "$tmp/emulator.log"; exit 1; }
  if [[ $("${device[@]}" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r') == 1 ]]; then break; fi
  sleep 2
done
test "$("${device[@]}" shell getprop sys.boot_completed | tr -d '\r')" = 1
"${device[@]}" shell getprop ro.build.version.sdk
"${device[@]}" shell getprop ro.product.cpu.abi
python3 scripts/hive_server.py --port 18787 &
server=$!
curl --retry 10 --retry-connrefused -fsS http://127.0.0.1:18787/api/health
kill -0 "$server"
"${device[@]}" reverse tcp:18787 tcp:18787
for route in health research; do
  "${device[@]}" exec-out "printf 'GET /api/$route HTTP/1.0\\r\\nHost: localhost\\r\\nConnection: close\\r\\n\\r\\n' | toybox nc -w 15 127.0.0.1 18787" >"$tmp/$route"
done
python3 - "$tmp" <<'PY'
import json, sys
from pathlib import Path
def read(name):
    headers, body = (Path(sys.argv[1])/name).read_bytes().split(b"\r\n\r\n", 1)
    assert headers.split()[1] == b"200", headers[:80]
    return json.loads(body)
assert read("health")["service"] == "hive-mind"
assert read("research")["proposals"]
print("Android guest reached health and research through adb reverse")
PY
