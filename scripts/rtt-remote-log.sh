#!/bin/bash
# Every minute (cron): log status + qualify RTT for every extension starting 20 or 30
LOG=/var/log/asterisk/rtt-remote.log; now=$(date -Is)
for ext in $(/usr/sbin/asterisk -rx "pjsip show aors" 2>/dev/null | awk '$1=="Aor:" && $2 ~ /^(20|30)[0-9]*$/ {print $2}'); do
  line=$(/usr/sbin/asterisk -rx "pjsip show aor $ext" 2>/dev/null | awk -v e="$ext" '$1=="Contact:" && index($2, e"/")==1 {print $2, $4, $5}')
  if [ -z "$line" ]; then echo "$now $ext - Unregistered -"
  else set -- $line; ip=$(echo "$1" | sed -E 's#.*@([^:;]+).*#\1#'); echo "$now $ext $ip $2 ${3}ms"; fi
done >> $LOG
