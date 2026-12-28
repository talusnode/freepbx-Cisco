# A phone at another house

A Raspberry Pi 3 or 4 at the other house carries the phone's traffic to your PBX over Tailscale. Nothing is opened on either router, and it works even if both houses use the same `192.168.1.x` range.

```text
phone (static IP) → Raspberry Pi → Tailscale → PBX
```

1. **PBX:** install Tailscale on it and note its Tailscale IP, `100.x.y.z`. Leave `accept-routes` **off**. In a Proxmox container, Tailscale needs [access to /dev/net/tun](https://tailscale.com/kb/1130/lxc-unprivileged).
2. **PBX firewall:** trust `100.64.0.0/10`, and add it as a local network in Asterisk SIP Settings.
3. **Pi:** install Raspberry Pi OS Lite (64-bit), with your SSH key set in the imager. Plug in Ethernet, copy the script over and run:

   ```bash
   sudo TS_HOSTNAME=house2-pi bash setup-pi-router.sh
   ```

   Open the login link it prints. In the Tailscale admin console, turn off key expiry for the Pi, then reboot it once. The script turns off SSH password logins, so check your key works first.
4. **Addresses:** the script gives the Pi an extra address, `192.168.1.249`, and expects phones at `.250` to `.254`. Make sure the other router doesn't hand those out. If that house uses another range, set `GW_IP` and `DEVICES` when you run it.
5. **Phone config:** use the Tailscale IPs.

   ```bash
   ./make_phone_config.py --model 7965 --mac 00:11:22:33:44:66 --ext 201 --name House2 \
     --pbx-ip 100.x.y.z --nat-address <the Pi's Tailscale IP> --speed-dial "Name1=101" \
     --speed-dial "Conf Call=800" --speed-dial "Family Menu=100"
   ```
6. **Phone:** turn DHCP off. Set a static IP (`192.168.1.250`), mask `255.255.255.0`, default router `192.168.1.249`, and TFTP Server 1 to the PBX's Tailscale IP.
7. **FreePBX extension:** set Rewrite Contact, Force rport and RTP Symmetric to **Yes**.

Test the whole thing at home before you drive it over. Two Pis with the same `.249` address can't run on one network at the same time.

## Watching the connection

`rtt-remote-log.sh` writes the status and delay of every extension starting with 20 or 30 to `/var/log/asterisk/rtt-remote.log` once a minute. Copy it to `/usr/local/bin/`, `cron/rtt-remote` to `/etc/cron.d/`, and `logrotate/rtt-remote` to `/etc/logrotate.d/`. The log rotates weekly and keeps 8 weeks.
