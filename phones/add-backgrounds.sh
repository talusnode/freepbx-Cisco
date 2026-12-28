#!/bin/zsh
# Turns every photo in this folder into a Cisco 7945 background and puts it on the PBX (macOS only: uses sips).
# Usage: drop .jpg/.jpeg/.png/.heic files into this folder, then run:  zsh add-backgrounds.sh
# Images are center-cropped to 320x212 (phone screen) plus an 80x53 thumbnail.
set -e
PBX=${PBX:-root@192.168.1.10}   # your PBX
DIR=/tftpboot/Desktops/320x212x16
HERE=${0:A:h}
OUT=$HERE/converted
mkdir -p "$OUT"
setopt nullglob nocaseglob
count=0
for f in "$HERE"/*.(jpg|jpeg|png|heic); do
  base=${${f:t:r}//[^A-Za-z0-9]/}
  base=${base:l}
  [[ -z $base ]] && base=img$RANDOM
  w=$(sips -g pixelWidth "$f" | awk '/pixelWidth/{print $2}')
  h=$(sips -g pixelHeight "$f" | awk '/pixelHeight/{print $2}')
  # scale so the image covers 320x212, then crop the center
  if (( w * 212 > h * 320 )); then
    sips -s format png --resampleHeight 212 "$f" --out "$OUT/$base.png" >/dev/null
  else
    sips -s format png --resampleWidth 320 "$f" --out "$OUT/$base.png" >/dev/null
  fi
  sips -c 212 320 "$OUT/$base.png" >/dev/null
  sips -z 53 80 "$OUT/$base.png" --out "$OUT/$base-tn.png" >/dev/null
  echo "Converted ${f:t} -> $base.png"
  count=$((count+1))
done
(( count == 0 )) && { echo "No photos found in $HERE"; exit 0; }
scp -q "$OUT"/*.png "$PBX:$DIR/"
# rebuild the list of backgrounds the phones show, from every image on the PBX
ssh $PBX "cd $DIR && { echo '<CiscoIPPhoneImageList>'; for p in \$(ls *.png | grep -v -- '-tn.png'); do n=\${p%.png}; echo \"<ImageItem Image=\\\"TFTP:Desktops/320x212x16/\$n-tn.png\\\" URL=\\\"TFTP:Desktops/320x212x16/\$n.png\\\"/>\"; done; echo '</CiscoIPPhoneImageList>'; } > List.xml && chown -R asterisk:asterisk $DIR && chmod -R a+rX $DIR && cat List.xml"
echo "Done. On the phone: Settings > User Preferences > Background Images."
