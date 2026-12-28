#!/usr/bin/env python3
"""Fill in a Cisco phone template and write SEP<MAC>.cnf.xml.

  PHONE_SECRET=abc123def456 ./make_phone_config.py --model 7945 --mac 00:11:22:33:44:55 \\
      --ext 101 --name Name1 --pbx-ip 192.168.1.10 --speed-dial "Name2=102" --kid

Without PHONE_SECRET you are asked for it. Copy the result to /tftpboot on the PBX,
owned by asterisk. The file holds the phone's SIP password: never commit it to Git.
"""
import argparse, getpass, os, re, sys
import xml.dom.minidom
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUTTONS = {"7945": 2, "7965": 6, "7961": 6}          # line 1 + speed dials
LOADS = {"7945": "SIP45.9-3-1SR4-1S", "7965": "SIP45.9-3-1SR4-1S", "7961": "SIP41.9-3-1SR4-1S"}

def label(s):
    # The 7961 rejects the whole file ("Error Verifying Config Info") over an apostrophe or &, so keep names plain.
    if re.search(r"['\"&<>]", s):
        sys.exit(f"No quotes, apostrophes, & or < > in names: {s!r}")
    return s

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--model", required=True, choices=BUTTONS, help="7941 owners: try 7961")
    p.add_argument("--mac", required=True)
    p.add_argument("--ext", required=True)
    p.add_argument("--name", required=True, help="caller ID name")
    p.add_argument("--label", help="title at the top of the screen (default: name)")
    p.add_argument("--line-label", help="text next to button 1 (default: name + extension)")
    p.add_argument("--pbx-ip", required=True, help="LAN IP, or the PBX's Tailscale IP for a remote phone")
    p.add_argument("--ntp-ip", default="192.168.1.1", help="time server IP, not a hostname (default: %(default)s)")
    p.add_argument("--nat-address", default="", help="remote phones only: Tailscale IP of the Pi router")
    p.add_argument("--timezone", default="Central Standard/Daylight Time", help="Cisco zone name (default: %(default)s)")
    p.add_argument("--speed-dial", action="append", default=[], metavar="LABEL=NUMBER")
    p.add_argument("--kid", action="store_true", help="lock the network and admin settings menus")
    p.add_argument("--screen", metavar="ON,HOURS,IDLE",
                   help="screen on at ON for HOURS, off after IDLE when unused, e.g. 07:00,13:00,00:10")
    p.add_argument("--load", help="firmware load name, without .loads")
    p.add_argument("--out", default=".", help="output folder")
    a = p.parse_args()

    mac = re.sub(r"[^0-9A-Fa-f]", "", a.mac).upper()
    if len(mac) != 12:
        sys.exit("MAC must be 12 hex digits")
    if len(a.speed_dial) > BUTTONS[a.model] - 1:
        sys.exit(f"The {a.model} has room for {BUTTONS[a.model] - 1} speed dial(s)")
    secret = os.environ.get("PHONE_SECRET") or getpass.getpass("SIP secret: ")
    if not re.fullmatch(r"[A-Za-z0-9]{1,12}", secret):
        sys.exit("Secret must be letters and digits, 12 characters at most (longer ones fail to register)")

    dials = ""
    for button, item in enumerate(a.speed_dial, 2):
        text, sep, number = item.rpartition("=")
        if not sep or not re.fullmatch(r"[0-9*#]+", number):
            sys.exit(f"Speed dials look like LABEL=NUMBER: {item!r}")
        dials += (f'      <line button="{button}">\n        <featureID>21</featureID>\n'
                  f"        <featureLabel>{label(text)}</featureLabel>\n"
                  f"        <speedDialNumber>{number}</speedDialNumber>\n      </line>\n")
    screen = ""
    if a.screen:
        times = a.screen.split(",")
        if len(times) != 3 or not all(re.fullmatch(r"\d\d:\d\d", t) for t in times):
            sys.exit("--screen looks like 07:00,13:00,00:10")
        screen = ("    <daysDisplayNotActive></daysDisplayNotActive>\n"
                  "    <displayOnTime>{}</displayOnTime>\n    <displayOnDuration>{}</displayOnDuration>\n"
                  "    <displayIdleTimeout>{}</displayIdleTimeout>\n"
                  "    <displayOnWhenIncomingCall>1</displayOnWhenIncomingCall>\n").format(*times)

    values = {
        "PBX_IP": a.pbx_ip, "NTP_IP": a.ntp_ip, "TIMEZONE": a.timezone, "EXT": a.ext, "SECRET": secret,
        "NAME": label(a.name), "LABEL": label(a.label or a.name),
        "LINE_LABEL": label(a.line_label or f"{a.name} {a.ext}"),
        "NAT_ENABLED": "true" if a.nat_address else "false", "NAT_ADDRESS": a.nat_address,
        "LOAD": a.load or LOADS[a.model], "SETTINGS_ACCESS": "2" if a.kid else "1",
        "SPEEDDIALS": dials, "SCREEN": screen,
    }
    text = (HERE / "templates" / f"SEP-{a.model}.cnf.xml.template").read_text()
    text = re.sub(r"__([A-Z_]+?)__", lambda m: values[m.group(1)], text)
    xml.dom.minidom.parseString(text.encode())      # fails loudly on bad XML
    out = Path(a.out) / f"SEP{mac}.cnf.xml"
    out.write_text(text)
    print(f"Wrote {out}")

if __name__ == "__main__":
    main()
