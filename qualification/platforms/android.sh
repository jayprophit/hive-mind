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
sdkmanager --install 'platform-tools' 'emulator' 'platforms;android-35' 'build-tools;35.0.0' "$image" </dev/null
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
jar="$sdk/platforms/android-35/android.jar"
javac --release 8 -cp "$jar" -d "$tmp" qualification/platforms/HiveProbe.java
"$sdk/build-tools/35.0.0/d8" --lib "$jar" --min-api 35 --output "$tmp/probe.jar" "$tmp/HiveProbe.class"
"${device[@]}" push "$tmp/probe.jar" /data/local/tmp/hive-probe.jar
"${device[@]}" shell chmod 444 /data/local/tmp/hive-probe.jar
"${device[@]}" shell 'CLASSPATH=/data/local/tmp/hive-probe.jar app_process /system/bin HiveProbe' | tee "$tmp/result"
grep -q HIVE_ANDROID_PASS "$tmp/result"
