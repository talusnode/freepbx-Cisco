#!/usr/bin/env bash
# Records the 911 message and the quiet-hours on/off prompts with Piper. Run on the PBX as root.
# EDIT the 911 wording to match what your kids should really do in an emergency.
set -euo pipefail
OUT=/var/lib/asterisk/sounds/custom
mkdir -p "$OUT"
T=$(mktemp -d)
say() { # name, text
  printf '%s' "$2" | /opt/piper/bin/piper -m /opt/piper/voices/en_US-ryan-medium.onnx -f "$T/$1.wav" --length_scale 1.1 >/dev/null 2>&1
  sox -v 0.7 "$T/$1.wav" -r 8000 -c 1 -b 16 "$OUT/$1.wav" norm -3
  chown asterisk:asterisk "$OUT/$1.wav"
  echo "$1 $(soxi -D "$OUT/$1.wav")s"
}
say kids-911 "This phone cannot call 9 1 1. If this is an emergency, go get a grown-up right now, or use a grown-up's cell phone."
say kids-quiet-off "Kids quiet hours are off. The kids can call now."
say kids-quiet-on "Kids quiet hours are back on."
rm -rf "$T"
