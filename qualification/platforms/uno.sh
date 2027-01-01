#!/usr/bin/env bash
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
arduino-cli version
arduino-cli core update-index
arduino-cli core install arduino:avr@1.8.6
arduino-cli compile --fqbn arduino:avr:uno --output-dir "$tmp" qualification/platforms/HiveStatus
rc=0
timeout 5s simavr -m atmega328p -f 16000000 "$tmp/HiveStatus.ino.elf" >"$tmp/log" 2>&1 || rc=$?
cat "$tmp/log"
[[ $rc == 124 || $rc == 0 ]]
grep -q HIVE_UNO_SELFTEST_PASS "$tmp/log"
