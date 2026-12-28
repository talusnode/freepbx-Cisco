#!/usr/bin/env bash
# setup-pi-router.sh - turn a fresh Raspberry Pi OS Lite (64-bit) Pi 3/4 into a
# one-port Tailscale router for remote Cisco phones.
#
# Run on the Pi as your normal user:   sudo TS_HOSTNAME=house2-pi bash setup-pi-router.sh
# Safe to re-run. Stores no secrets: Tailscale login is a URL you open yourself.
#
# Design (works even if the remote LAN uses the same 192.168.1.x range as home):
#   - Pi keeps its DHCP address from the remote router AND gets a fixed extra
#     address GW_IP. The phone uses GW_IP as its default gateway.
#   - Pi MASQUERADES phone/ATA traffic to its own Tailscale IP, so the PBX
#     needs NO accept-routes. Leave accept-routes off on the PBX: if anything on your
#     tailnet advertises your home subnet, turning it on can cut off the home phones.
#   - Remote admin = plain key SSH over the tailnet (Tailscale SSH OFF).
#   - Make sure your SSH key works first: this script turns password logins off.
set -euo pipefail
# ---- edit these if needed ---------------------------------------------------
TS_HOSTNAME="${TS_HOSTNAME:-house2-pi}"
GW_IP="${GW_IP:-192.168.1.249}"       # extra address on the Pi = phone's gateway
PHONE_IP="${PHONE_IP:-192.168.1.250}" # static IP you set on the Cisco phone
ATA_IP="${ATA_IP:-192.168.1.251}"     # static IP on the Grandstream HT802 ("" = none)
PREFIX="${PREFIX:-24}"
# ----------------------------------------------------------------------------
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo"; exit 1; }
DEVICES="${DEVICES:-192.168.1.250-192.168.1.254}"  # static IPs you give the remote phones/ATAs
echo "== hostname $TS_HOSTNAME, gateway alias $GW_IP, devices $DEVICES"
# 1. Updates + small tools
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get -y full-upgrade
DEBIAN_FRONTEND=noninteractive apt-get -y install curl unattended-upgrades \
  apt-listchanges ethtool tcpdump nftables
# 2. Automatic security updates, reboot at 3:30 AM only if a kernel update needs it
cat >/etc/apt/apt.conf.d/20auto-upgrades <<'EOF'
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
EOF
cat >/etc/apt/apt.conf.d/52pi-router-upgrades <<'EOF'
Unattended-Upgrade::Origins-Pattern {
  "origin=Debian,codename=${distro_codename},label=Debian";
  "origin=Debian,codename=${distro_codename}-security,label=Debian-Security";
  "origin=Raspberry Pi Foundation,codename=${distro_codename}";
  "origin=Tailscale";
};
Unattended-Upgrade::Automatic-Reboot "true";
Unattended-Upgrade::Automatic-Reboot-Time "03:30";
EOF
# 3. Tailscale (official repo; also covered by unattended-upgrades above)
if ! command -v tailscale >/dev/null; then
  curl -fsSL https://tailscale.com/install.sh | sh
fi
systemctl enable --now tailscaled
# 4. Routing: forward packets, don't send ICMP redirects to the phone
cat >/etc/sysctl.d/99-pi-router.conf <<'EOF'
net.ipv4.ip_forward = 1
net.ipv6.conf.all.forwarding = 1
net.ipv4.conf.all.send_redirects = 0
net.ipv4.conf.default.send_redirects = 0
net.ipv4.conf.all.rp_filter = 2
net.ipv4.conf.default.rp_filter = 2
EOF
sysctl --system >/dev/null
# Tailscale's recommended UDP offload tweak (faster forwarding), on every boot
cat >/etc/systemd/system/ts-udp-gro.service <<'EOF'
[Unit]
Description=Tailscale UDP GRO forwarding tweak
After=network-online.target
Wants=network-online.target
[Service]
Type=oneshot
ExecStart=/bin/sh -c 'ethtool -K eth0 rx-udp-gro-forwarding on rx-gro-list off || true'
[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload && systemctl enable --now ts-udp-gro.service
# 4b. NAT the phone/ATA to the Pi's Tailscale IP (PBX then replies over Tailscale)
cat >/etc/pi-router.nft <<NFT
table ip pirouter
delete table ip pirouter
table ip pirouter {
  ct helper tftp-std { type "tftp" protocol udp; }
  chain pre {
    type filter hook prerouting priority filter; policy accept;
    ip saddr { $DEVICES } udp dport 69 ct helper set "tftp-std"
  }
  chain post {
    type nat hook postrouting priority srcnat; policy accept;
    oifname "tailscale0" ip saddr { $DEVICES } masquerade
  }
}
NFT
printf "nf_conntrack_tftp\nnf_nat_tftp\n" >/etc/modules-load.d/pi-router-tftp.conf
modprobe nf_conntrack_tftp; modprobe nf_nat_tftp
cat >/etc/systemd/system/pi-router-nat.service <<'EOF'
[Unit]
Description=Masquerade remote phone/ATA into Tailscale
After=tailscaled.service network-online.target
Wants=network-online.target
[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/sbin/nft -f /etc/pi-router.nft
[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload && systemctl enable pi-router-nat.service
systemctl restart pi-router-nat.service
# 5. Extra fixed address on eth0 (keeps DHCP too). NetworkManager on Pi OS.
CON="$(nmcli -g GENERAL.CONNECTION device show eth0 || true)"
if [ -n "$CON" ]; then
  if ! nmcli -g ipv4.addresses con show "$CON" | grep -q "$GW_IP"; then
    nmcli con mod "$CON" +ipv4.addresses "$GW_IP/$PREFIX"
    nmcli con up "$CON" >/dev/null || true
  fi
else
  echo "!! eth0 has no NetworkManager connection yet. Plug in ethernet and re-run."
fi
# 6. Hardware watchdog: reboot the Pi by itself if it ever hangs
mkdir -p /etc/systemd/system.conf.d
cat >/etc/systemd/system.conf.d/watchdog.conf <<'EOF'
[Manager]
RuntimeWatchdogSec=15
RebootWatchdogSec=2min
EOF
# 7. Save SD card wear: keep logs in RAM (capped)
mkdir -p /etc/systemd/journald.conf.d
cat >/etc/systemd/journald.conf.d/volatile.conf <<'EOF'
[Journal]
Storage=volatile
RuntimeMaxUse=32M
EOF
systemctl restart systemd-journald
# 8. Local OpenSSH: keys only (Imager already put your key in place)
mkdir -p /etc/ssh/sshd_config.d
cat >/etc/ssh/sshd_config.d/10-keys-only.conf <<'EOF'
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
EOF
systemctl reload ssh || true
# 9. Bring Tailscale up (re-running with new routes is fine). First run prints a login URL: open it and sign in.
if tailscale status >/dev/null 2>&1; then
  tailscale set --hostname="$TS_HOSTNAME" --ssh=false --advertise-routes=
else
  tailscale up --hostname="$TS_HOSTNAME" --ssh=false \
    --accept-routes=false
fi
tailscale set --auto-update=true || true
echo
echo "== Done. Next, in https://login.tailscale.com/admin/machines :"
echo "   $TS_HOSTNAME -> Disable key expiry (no routes to approve)"
echo "   PBX: leave accept-routes OFF."
echo "   Tailscale IP: $(tailscale ip -4 2>/dev/null || echo '(after login)')"
echo "   Reboot once so the watchdog setting applies: sudo reboot"
