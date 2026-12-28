# Setup guide

You need FreePBX 17 on your network, a PoE switch or Cisco Power Cube 3 supplies, and one or more Cisco 7945, 7965 or 7961 phones. The examples use `192.168.1.10` for the PBX and `192.168.1.0/24` for the LAN. Swap in your own.

Do one phone completely before starting the next. Get the server ready **before** you touch the phone.

## 1. FreePBX

We installed it on Proxmox with the [community-scripts FreePBX container](https://community-scripts.org/scripts/freepbx). Give the PBX a fixed IP address, then in the web interface:

1. **TCP transport.** Settings > Asterisk SIP Settings > SIP Settings [chan_pjsip]: turn on **tcp** for 0.0.0.0. Leave UDP on. Submit, Apply Config, then run `fwconsole restart`.
2. **Firewall.** Mark your LAN as Trusted.
3. **Intrusion Detection.** Whitelist your LAN. Otherwise one wrong password gets a phone banned, and it looks dead.
4. **Codecs.** Turn on G.722 and ulaw, with G.722 first.

### One extension per phone

Applications > Extensions > Add, type **chan_pjsip**:

| Setting | Value |
|---|---|
| Secret | **12 letters and digits at most.** FreePBX's long default fails on these phones. `openssl rand -hex 6` makes a good one |
| Transport | `0.0.0.0-tcp` |
| Codecs, 7945 and 7965 | `g722`, `ulaw`, `alaw` |
| Codecs, 7961 | `ulaw`, `alaw` |
| Rewrite Contact, Force rport, RTP Symmetric | **No** worked for us on the LAN. Use **Yes** for a phone at another house |
| Context | `kids-internal` for kids phones, `house3-kids` for a kids phone in another time zone, otherwise leave `from-internal` |

## 2. Firmware

Phones must run Cisco's **SIP** firmware, not SCCP. Get it from the links in the [README](../README.md#whats-not-here-and-where-to-get-it), then:

1. Unpack every `.loads` and `.sbn` file straight into `/tftpboot` on the PBX, with no subfolder.
2. Run `chown -R asterisk:asterisk /tftpboot && chmod -R a+rX /tftpboot`.
3. Check that nothing is missing: every file named by `strings /tftpboot/SIP45.*.loads | grep sbn` must be in `/tftpboot`. Do the same for `SIP41`. Names are case-sensitive.

Newer 7945 and 7965 hardware may refuse older firmware and show "Load Rejected HC". If that happens, use 9.3(1)SR4 or later. A 7961 on firmware older than 8.5(2) may need 8.5(2) first.

## 3. Phone config files

```bash
cd phones
PHONE_SECRET=yoursecret12 ./make_phone_config.py --model 7945 --mac 00:11:22:33:44:55 \
  --ext 101 --name Name1 --pbx-ip 192.168.1.10 \
  --speed-dial "Name2=102" --kid --screen 07:00,13:00,00:10
```

This writes `SEP001122334455.cnf.xml`. Copy it to `/tftpboot` with `dialplan.xml`, and give both to `asterisk`. The file contains the phone's password, so keep it out of Git.

- `--kid` locks the network and admin menus. Ring tones and backgrounds still work.
- `--screen` sets when the screen turns on, for how many hours, and how soon it goes dark when nobody uses it.
- Run `./make_phone_config.py --help` for time zones and remote phones.

Things that cost us time:

- Use IP addresses everywhere, never hostnames.
- An apostrophe or `&` in a name can make the phone reject the whole file ("Error Verifying Config Info").
- Never add `advertiseG722Codec` to a 7941 or 7961 file. That firmware rejects it.

## 4. Point the phone at the PBX

> [!IMPORTANT]
> Set the TFTP address **before** any factory reset. A reset wipes it, and a phone that can't find its firmware gets stuck on "Upgrading" with no menus.

1. Settings > Network Configuration. Press `**#` to unlock.
2. Set **Alternate TFTP** to Yes, and **TFTP Server 1** to the PBX address.
3. If those lines are greyed out on a used phone, go to Settings > Security Configuration > Trust List, erase the CTL and ITL files, and try again.
4. Restart the phone. It shows "Upgrading" for 5 to 10 minutes and may reboot twice. Don't unplug it.

Watch it happen on the PBX with `journalctl -u tftpd-hpa -f`. Then check `asterisk -rx "pjsip show contacts"` and dial `*43` for an echo test.

**If a phone is already stuck,** use [`phones/rescue-dhcp.conf.example`](../phones/rescue-dhcp.conf.example). It answers that one phone only and tells it where the PBX is.

## 5. Quiet hours, games and fun lines

1. Install `sox`, and [Piper](https://github.com/OHF-Voice/piper1-gpl) in a virtual environment at `/opt/piper`. Put `en_US-ryan-medium.onnx` and its `.json` file in `/opt/piper/voices`. The weather and fun lines fall back to `flite` if Piper fails.
2. Copy `scripts/*` to `/usr/local/bin/`. Edit the lines marked `EDIT`: the cities in `kids-weather.py`, the time zone in `kids-funlines.py`, and the names in `make-menu-greetings.sh`.
3. Make the recordings, as root:

   ```bash
   make-safety-prompts.sh
   make-math-prompts.py        # about 860 short recordings, so give it time
   make-menu-greetings.sh
   kids-weather.py && kids-funlines.py all
   ```

4. Add `asterisk/extensions_custom.conf` and `asterisk/pjsip.endpoint_custom_post.conf` to the files of the same name in `/etc/asterisk/`. **Merge them if yours already have content.** Edit the quiet hours and extension numbers, then run `fwconsole reload`.
5. In FreePBX, add Applications > Call Flow Control, index **0**, named "Kids quiet hours". `*280` uses it.
6. Copy `cron/kids-lines` to `/etc/cron.d/`.
7. Copy `web/directory.php` to `/var/www/html/cisco/`. It lists every extension. For extra entries, make two groups in Admin > Contact Manager: "Phone Directory" and "Fun Line".
8. Build the menus: see [menus and codes](menus.md).

**Test 911 from each kids phone** so you know what your kids will hear. Do this only while the system has no outside line.

## 6. Backgrounds

Put PNG files in `/tftpboot/Desktops/`, and list them in `List.xml` there. The 7945 and 7965 use `320x212x16`, and the 7961 uses `320x196x4` in grayscale. Each picture needs a small `-tn.png` thumbnail beside it. On a Mac, `phones/add-backgrounds.sh` does this for the 7945 and 7965.
