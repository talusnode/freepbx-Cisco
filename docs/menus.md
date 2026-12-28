# Menus and codes

The menus are ordinary FreePBX IVRs (Applications > IVR), so there is no file to install. Build them like this. `make-menu-greetings.sh` records matching greetings; add each one under Admin > System Recordings.

```text
100 or 411: Family Menu
├─ 1  Call Someone: 1 name1, 2 name2, 3 parent1 office, 4 parent2 office, 5 parent1 cell,
│     6 house2, 7 house3, 0 back
├─ 2  Weather (*61)
├─ 3  Joke of the Day (*62)
├─ 4  Today in History (*63)
├─ 5  Moon Report (*64)
├─ 6  Math Games: 1 adding (123), 2 times tables (124), 3 helper (125), 4 calculator (126), 0 back
├─ 7  Sound Board (127): 1 duck, 2 toilet flush, 3 owl, 4 echo test (*43), 0 back
├─ 8  Talking Clock (*60)
└─ 9  Conference call (800)
```

- **Dial codes:** use Applications > Misc Applications to give the Family Menu `100` and the Sound Board `127`. The dialplan points `411` at `100`.
- **Menu keys for the custom lines** (`*61` to `*64`, `123` to `126`): make a Misc Destination for each code, and point the key at it.
- **One-button menu:** give a phone a "Family Menu" speed dial to `100`. On the two-button 7945 that puts everyone and everything one press away.
- **Sounds:** upload each one as a System Recording, and play it with an Announcement.
- **Conference:** Applications > Conferences, number `800`.
- Leave **Accept Pound Key** off. With it on, every key press waits 3 seconds.
- Weather, jokes, history, moon and math return to the menu they came from. Dialed directly, they hang up at the end.

## Math games

`*` ends a game. The quizzes wait 15 seconds for an answer and use numbers up to 10. To make them easier for one child, set these on the PBX (here for extension 102):

```bash
asterisk -rx "database put MATH max_102 5"        # adding, numbers 0 to 5
asterisk -rx "database put MATH timesmax_102 5"   # times tables, 1 to 5
asterisk -rx "database put MATH wait_102 25"      # 25 seconds to answer
```

## Quiet hours

Set the times in `extensions_custom.conf`, in `[kids-internal]` for home and `[house3-kids-internal]` for another time zone. During quiet hours the kids can still reach voicemail, the clock, weather and fun lines.

`*280` lifts quiet hours on all kids phones, or turns them back on. Only extension 103 may use it. Quiet hours stop calls **from** the kids phones. They don't stop other phones from ringing them.

## If you add an outside line

- Set up and test real 911 service, including your street address with the provider, and remove the `kids-911` recording.
- In Connectivity > Outbound Routes, use the CallerID field to control which extensions can call out.
- Don't send outside callers to the family menu or the conference. Both can reach every phone, including those at other houses.
