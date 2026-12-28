# freepbx-Cisco

A home phone system for kids, built from used Cisco desk phones and a free phone server.

Kids get a real phone in their room. They pick it up, press one button, and talk to a sibling, a parent or a grandparent. There is no app, no browser and no strangers. A parent decides who is on the system and when it goes quiet for the night.

> [!WARNING]
> **These phones cannot call 911.** As set up here, the system has no connection to the public phone network. Dialing 911 on a kids phone plays a recording that says to get a grown-up. Teach your kids another way to reach help, and keep a phone in the house that can call 911.

## An alternative to Tin Can, if you like to tinker

[Tin Can](https://tincan.kids) is a Wi-Fi landline for kids with a parent-approved contact list. It's a good idea, and for most families it's the better choice: plug it in, use the app, done. This project is for the parent who already runs a server at home, or wants to, and would enjoy building the same thing.

| | Tin Can | This project |
|---|---|---|
| Setup | Minutes, with an app | A weekend or more, with a command line |
| Cost | About $100 a phone. Calls between Tin Cans are free; calling regular numbers is $9.99 a month (late 2026, [check current prices](https://tincan.kids/products/tin-can)) | Used phones, plus a server you already have. No monthly fee for calls inside the system |
| Who kids can call | Contacts you approve | Only phones you add. No outside line unless you add one |
| 911 | Supported | **Not supported** |
| Calls to regular numbers | Yes, on the paid plan | No, unless you add a SIP trunk |
| Where it runs | Their service | Your own hardware, so the call records and settings are yours |
| When it breaks | Their support team | You |

What you get for the extra work is a phone system you can shape around your family: your own menus, games, quiet hours, buttons and screen backgrounds.

## What it does

- **Room-to-room calls** in HD audio on the 7945 and 7965, with one-touch speed dials.
- **Quiet hours.** Kids phones stop making calls at night. A parent dials `*280` to lift quiet hours or bring them back.
- **Family at other houses.** A Raspberry Pi at another house links a phone there over [Tailscale](https://tailscale.com), with no ports opened on either router.
- **Fun lines**, rebuilt automatically:

| Dial | What you hear |
|---|---|
| `100` or `411` | Family menu |
| `*60` | Talking clock (built into FreePBX) |
| `*61` | Weather for the caller's house |
| `*62` | Joke of the day |
| `*63` | Today in history, filtered for kids |
| `*64` | Moon report |
| `123`, `124` | Adding and times tables quizzes |
| `125`, `126` | Times table helper, calculator |
| `127` | Sound board |
| `800` | Family conference call |

- **Directory button** on the phone, built live from FreePBX.
- **Locked settings** on kids phones, and screens that turn off at night.

## What's here

| Folder | Contents |
|---|---|
| [`phones/`](phones/) | Config templates for the Cisco 7945, 7965 and 7961, a script that fills them in, and the phone dial plan |
| [`asterisk/`](asterisk/) | Custom dialplan (quiet hours, weather, math games, fun lines, `*280`) and codec settings |
| [`scripts/`](scripts/) | Weather, jokes, history and moon scripts, and the voice prompt builders |
| [`web/`](web/) | The page behind the phone's Directory button |
| [`cron/`](cron/), [`logrotate/`](logrotate/) | Schedules and log cleanup |
| [`pi-router/`](pi-router/) | Raspberry Pi setup for a phone at another house |
| [`docs/`](docs/) | [Setup guide](docs/setup.md), [menus and codes](docs/menus.md), [remote phones](docs/remote-phones.md) |

Start with the [setup guide](docs/setup.md).

Everything personal has been replaced. Names are `name1`, `parent1`, `house2` and so on, and addresses, cities and times are examples. The scrubbed files were compared with the working originals, but have not been installed from scratch as a set, so back up first and test one phone before doing the rest.

## What's not here, and where to get it

**Cisco firmware.** It belongs to Cisco and isn't hosted here. Cisco's own downloads need an account. These are the pages we used:

| Phones | Version | Page |
|---|---|---|
| 7945, 7965 | SIP 9.3(1)SR4 | [Softpedia](https://drivers.softpedia.com/get/VoIP-Voice-over-IP/Cisco-7965G-IP-Phone-SIP-Firmware-931SR41.shtml) |
| 7941, 7961 | SIP 9.3(1)SR4 | [Softpedia](https://drivers.softpedia.com/get/VoIP-Voice-over-IP/Cisco/Cisco-7961G-IP-Phone-SIP-Firmware-931SR41.shtml) |
| 7945, 7965 | SIP 9.2(1) | [firewall.cx](https://www.firewall.cx/downloads/cisco-ip-phones-voip-devices-firmware-software/cisco-7945g-7965g-sccp-sip-firmware-v9-2-1.html) |

**Sound effects.** The duck, toilet flush and owl on the sound board came from free, royalty-free sources. Free to use doesn't always mean free to re-host, so the files aren't included. Look for your own at [Pixabay](https://pixabay.com/sound-effects/) or [ElevenLabs](https://elevenlabs.io/sound-effects).

**Voice recordings.** The scripts make these on your own server, in your own words.

## Credits

This stands on other people's work. Thank you to:

- [bvaic: Cisco 7945G on FreePBX](https://bvaic.com/2024/10/cisco-7945g-freepbx/), the main walkthrough we followed
- [suppaduppax's gist](https://gist.github.com/suppaduppax/6f8ca01f8c9b30027ac8b3f041907f80), a starting point for the phone config file
- [staskobzar/cisco_prov](https://github.com/staskobzar/cisco_prov), Cisco provisioning examples
- [njmill/Cisco-7945-Config](https://github.com/njmill/Cisco-7945-Config), [Gough Lui's 7945 project](https://goughlui.com/2022/12/18/project-connecting-cisco-ip-phone-7945-cp-7945g-with-freepbx/) and the [FreePBX forum's 7945 beginner thread](https://community.freepbx.org/t/setting-up-cisco-7945g-ip-phone-on-freepbx-beginner/72578), more setup notes
- [firewall.cx](https://www.firewall.cx) and [Softpedia](https://drivers.softpedia.com), for keeping old firmware findable
- [community-scripts](https://community-scripts.org/scripts/freepbx), the Proxmox LXC installer for FreePBX ([source](https://github.com/community-scripts/ProxmoxVE))
- [FreePBX](https://www.freepbx.org) and [Asterisk](https://www.asterisk.org), which do the real work
- [Piper](https://github.com/OHF-Voice/piper1-gpl), the text-to-speech engine, with the [Ryan voice](https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/ryan/medium/MODEL_CARD). Its model card lists a non-commercial license (CC BY-NC-SA 4.0), so check it before any business use
- Free data from the [National Weather Service](https://www.weather.gov/documentation/services-web-api), [Wikimedia's On This Day feed](https://api.wikimedia.org/wiki/Feed_API) and the [US Naval Observatory](https://aa.usno.navy.mil/data/api)
- [Tailscale](https://tailscale.com), for linking the houses

## License

[MIT](LICENSE). Use it, change it and share it. The license covers what's in this repo, not the firmware, voices, sounds and other projects it links to.

Not affiliated with Cisco, Sangoma, Tin Can or anyone else named here. Trademarks belong to their owners.
