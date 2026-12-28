#!/usr/bin/env bash
# Records the Family Menu greetings with Piper (Ryan voice). Run on the PBX as root.
# Overwrites family-*.wav and .sln16; edit the wording below, then re-run. No FreePBX reload needed.
set -euo pipefail
OUT=/var/lib/asterisk/sounds/en/custom
mkdir -p "$OUT"
T=$(mktemp -d)
say() { # name, text
  printf '%s' "$2" | /opt/piper/bin/piper -m /opt/piper/voices/en_US-ryan-medium.onnx -f $T/$1.wav --length_scale 1.2 --sentence_silence 0.35 >/dev/null 2>&1
  sox -v 0.7 $T/$1.wav -r 8000 -c 1 -b 16 $OUT/$1.wav pad 0.2 0.3 norm -3
  sox -v 0.7 $T/$1.wav -t raw -e signed -b 16 -r 16000 -c 1 $OUT/$1.sln16 pad 0.2 0.3 norm -3
  chown asterisk:asterisk $OUT/$1.*
  echo "$1 $(soxi -D $OUT/$1.wav)s"
}
say family-menu "Hi! This is the family hotline! Press one to call someone. Press two for the weather. Press three for the joke of the day. Press four for today in history. Press five for the moon report. Press six for math games. Press seven for the sound board. Press eight for the talking clock. Or press nine for the conference call."
say family-math "It's math time! Press one for the adding game. Press two for the times tables game. Press three for the times table helper. Press four for the calculator. Or press zero to go back to the family menu."
say family-sounds "Welcome to the sound board! Press one for the duck. Press two for the toilet flush. Press three for the owl. Press four to hear your own echo. Or press zero to go back to the family menu."
# EDIT: say your own names here, in the same order as your "Call Someone" IVR keys.
say family-call "Who would you like to call? Press one for name one. Press two for name two. Press three for parent one's office. Press four for parent two's office. Press five for parent one's cell. Press six for house two. Press seven for house three. Or press zero to go back to the family menu."
rm -rf $T
