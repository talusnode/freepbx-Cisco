#!/usr/bin/env python3
"""Kids' fun phone lines for FreePBX.

  kids-funlines.py joke     -> custom/joke     (*62, joke of the day, from the list below)
  kids-funlines.py history  -> custom/history  (*63, this day in history, kid-friendly only)
  kids-funlines.py moon     -> custom/moon     (*64, tonight's moon phase)
  kids-funlines.py all

Each run renders text with Piper (Ryan voice; flite fallback) to
/var/lib/asterisk/sounds/custom/<name>.wav (8 kHz, for ulaw phones) and
<name>.sln16 (16 kHz, so the G.722 7945s hear it in HD). The spoken text is
saved to <name>.txt. If anything fails, the previous recording is kept.
Run by root cron (see `crontab -l`).
"""
import datetime as dt, json, math, os, re, subprocess, sys, tempfile, urllib.request
from zoneinfo import ZoneInfo

SOUNDS = "/var/lib/asterisk/sounds/custom"
PIPER = "/opt/piper/bin/piper"
VOICE = "/opt/piper/voices/en_US-ryan-medium.onnx"
TZ = ZoneInfo("America/Chicago")   # EDIT: your time zone
UA = {"User-Agent": "home-pbx-funlines/1.0"}

def now():
    return dt.datetime.now(TZ)

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r:
        return json.load(r)

# ---------- audio ----------

def tts(text, out_wav):
    try:
        subprocess.run([PIPER, "-m", VOICE, "-f", out_wav], input=text.encode(),
                       check=True, capture_output=True, timeout=300)
    except Exception as e:
        print(f"piper failed ({e}), using flite", file=sys.stderr)
        subprocess.run(["flite", "-voice", "slt", "-t", text, "-o", out_wav], check=True)

def render(name, segments, text_for_log):
    """segments: list of strings, or floats (seconds of silence)."""
    with tempfile.TemporaryDirectory() as tmp:
        parts = []
        for i, seg in enumerate(segments):
            p = os.path.join(tmp, f"{i:02d}.wav")
            if isinstance(seg, (int, float)):
                subprocess.run(["sox", "-n", "-r", "22050", "-c", "1", "-b", "16", p,
                                "trim", "0", str(seg)], check=True)
            else:
                raw = os.path.join(tmp, f"{i:02d}raw.wav")
                tts(seg, raw)
                subprocess.run(["sox", raw, "-r", "22050", "-c", "1", "-b", "16", p], check=True)
            parts.append(p)
        joined = os.path.join(tmp, "all.wav")
        subprocess.run(["sox", *parts, joined, "gain", "-n", "-1"], check=True)
        outs = {
            ".wav": ["-r", "8000", "-c", "1", "-b", "16"],
            ".sln16": ["-r", "16000", "-c", "1", "-b", "16", "-e", "signed-integer", "-t", "raw"],
        }
        for ext, args in outs.items():
            tmpout = os.path.join(SOUNDS, f".{name}.tmp{ext}")
            subprocess.run(["sox", joined, *args, tmpout], check=True)
            os.chmod(tmpout, 0o644)
            os.replace(tmpout, os.path.join(SOUNDS, name + ext))
    with open(os.path.join(SOUNDS, name + ".txt"), "w") as f:
        f.write(text_for_log + "\n")
    try:
        import pwd
        a = pwd.getpwnam("asterisk")
        for ext in (".wav", ".sln16", ".txt"):
            os.chown(os.path.join(SOUNDS, name + ext), a.pw_uid, a.pw_gid)
    except Exception:
        pass
    print(text_for_log)

# ---------- joke of the day ----------

JOKES = [
    ("What do you call a dinosaur that is sleeping?", "A dino-snore!"),
    ("Why did the teddy bear say no to dessert?", "Because she was already stuffed!"),
    ("What do you call a bear with no teeth?", "A gummy bear!"),
    ("Why can't a bicycle stand up by itself?", "Because it's two tired!"),
    ("What has ears but cannot hear?", "A corn field!"),
    ("Why did the cookie go to the doctor?", "Because it felt crummy!"),
    ("What do you call a fish with no eyes?", "A fsh!"),
    ("Why are ghosts bad at telling lies?", "Because you can see right through them!"),
    ("What do you call a cow with no legs?", "Ground beef!"),
    ("What did the ocean say to the beach?", "Nothing. It just waved!"),
    ("Why did the math book look so sad?", "Because it had too many problems!"),
    ("What do you call a sleeping bull?", "A bulldozer!"),
    ("How do you make an octopus laugh?", "With ten-tickles!"),
    ("Why did the scarecrow win an award?", "Because he was outstanding in his field!"),
    ("What kind of tree fits in your hand?", "A palm tree!"),
    ("What did one wall say to the other wall?", "I'll meet you at the corner!"),
    ("Why do bees have sticky hair?", "Because they use honeycombs!"),
    ("What do you call a pig that does karate?", "A pork chop!"),
    ("Why was the broom late for school?", "It over-swept!"),
    ("What do elves learn in school?", "The elf-abet!"),
    ("What did the left eye say to the right eye?", "Between you and me, something smells!"),
    ("Why did the student eat his homework?", "Because the teacher said it was a piece of cake!"),
    ("What do you call a dog magician?", "A labracadabrador!"),
    ("What falls in winter but never gets hurt?", "Snow!"),
    ("Why did the banana go to the doctor?", "Because it wasn't peeling well!"),
    ("What is a cat's favorite color?", "Purr-ple!"),
    ("What do you call a train carrying bubble gum?", "A chew-chew train!"),
    ("Why don't eggs tell jokes?", "They'd crack each other up!"),
    ("How does the moon cut his hair?", "Eclipse it!"),
    ("What do you call a snowman with a six pack?", "An abdominal snowman!"),
    ("What room can no one enter?", "A mushroom!"),
    ("Why did the golfer bring two pairs of pants?", "In case he got a hole in one!"),
    ("What is a frog's favorite drink?", "Croak-a-cola!"),
    ("How do you talk to a giant?", "You use big words!"),
    ("What do you call a fly without wings?", "A walk!"),
    ("Why do fish live in salt water?", "Because pepper makes them sneeze!"),
    ("What did the big flower say to the little flower?", "Hi, bud!"),
    ("What has four wheels and flies?", "A garbage truck!"),
    ("Why did the kid bring a ladder to school?", "Because she wanted to go to high school!"),
    ("What did the zero say to the eight?", "Nice belt!"),
    ("What is a ghost's favorite dessert?", "I scream!"),
    ("Why do cows wear bells?", "Because their horns don't work!"),
    ("What do you call an alligator in a vest?", "An investigator!"),
    ("What does a cloud wear under its shorts?", "Thunderwear!"),
    ("How do you catch a squirrel?", "Climb a tree and act like a nut!"),
    ("What do you call a dinosaur with an extensive vocabulary?", "A thesaurus!"),
    ("Why are fish so smart?", "Because they live in schools!"),
    ("What kind of shoes do frogs wear?", "Open toad shoes!"),
    ("What did the stamp say to the envelope?", "Stick with me and we'll go places!"),
    ("What do you call a cold puppy?", "A chili dog!"),
    ("Why did the tomato turn red?", "Because it saw the salad dressing!"),
    ("What did the pirate say on his eightieth birthday?", "Aye matey!"),
    ("What has a bottom at the top?", "Your legs!"),
    ("Where do pencils go on vacation?", "Pencil-vania!"),
    ("Why can't Elsa have a balloon?", "Because she will let it go!"),
    ("What do you call a lazy kangaroo?", "A pouch potato!"),
    ("Why did the computer go to the doctor?", "Because it had a virus!"),
    ("What do you get when you cross a snowman and a vampire?", "Frostbite!"),
    ("What is a tornado's favorite game?", "Twister!"),
    ("Why did the picture go to jail?", "Because it was framed!"),
    ("What do you call a boomerang that won't come back?", "A stick!"),
    ("What gets wetter the more it dries?", "A towel!"),
    ("Why are spiders great at baseball?", "Because they catch flies!"),
    ("What do you call a duck that gets all A's?", "A wise quacker!"),
    ("What do you call two bananas?", "A pair of slippers!"),
    ("What do you call a deer with no eyes?", "No eye deer!"),
    ("How do bees get to school?", "On the school buzz!"),
    ("What do sea monsters eat for lunch?", "Fish and ships!"),
    ("Why did the bicycle fall asleep?", "Because it was wheely tired!"),
    ("What do you call a sheep with no legs?", "A cloud!"),
    ("Why did the owl invite his friends over?", "He didn't want to be owl by himself!"),
    ("What do you call a rabbit that tells jokes?", "A funny bunny!"),
    ("What do you call a pile of cats?", "A meow-tain!"),
    ("What did the paper say to the pencil?", "Write on!"),
    ("Why do birds fly south for the winter?", "Because it's too far to walk!"),
    ("What did the mother corn say to the baby corn?", "Where's pop corn?"),
    ("How does a penguin build its house?", "Igloos it together!"),
    ("Why did the moon skip dinner?", "Because it was full!"),
    ("What do you call a horse that lives next door?", "A neigh-bor!"),
    ("Why don't skeletons fight each other?", "They don't have the guts!"),
    ("What did the triangle say to the circle?", "You're pointless!"),
    ("What kind of music do mummies like?", "Wrap music!"),
    ("Why did the chicken join a band?", "Because it had the drumsticks!"),
    ("What do you call a lion who tells jokes?", "A roar-ing success!"),
    ("What does a nosey pepper do?", "It gets jalapeno business!"),
    ("Why was the baby strawberry crying?", "Because its parents were in a jam!"),
    ("Why do hummingbirds hum?", "Because they forgot the words!"),
    ("What do you call a bear in the rain?", "A drizzly bear!"),
    ("What is the best day to go to the beach?", "Sun-day!"),
    ("What do you call a dinosaur that crashes his car?", "Tyrannosaurus wrecks!"),
    ("What do planets like to read?", "Comet books!"),
    ("Why did the astronaut break up with the moon?", "Because he needed space!"),
    ("What do you call a fake noodle?", "An impasta!"),
    ("Why do cows like being told jokes?", "Because they like being amoosed!"),
    ("What do you call a pony with a cough?", "A little horse!"),
    ("What did the policeman say to his belly button?", "You're under a vest!"),
    ("What is brown, hairy and wears sunglasses?", "A coconut on vacation!"),
    ("Why can't you give Elsa a hug?", "Because she'll give you the cold shoulder!"),
    ("Why did the kid throw the clock out the window?", "Because she wanted to see time fly!"),
]

def joke():
    t = now()
    q, a = JOKES[t.toordinal() % len(JOKES)]
    render("joke", ["Here's today's joke!", 0.6, q, 2.5, a, 1.2,
                    "Call back tomorrow for a brand new joke!"],
           f"{t:%Y-%m-%d} Q: {q} A: {a}")

# ---------- this day in history ----------

BAD = re.compile(r"\b(war\b|wars\b|warfare|kill|dead|death|die[ds]?\b|dying|murder|assassin|attack|bomb|"
                 r"shoot|shot\b|gun|massacre|genocide|terror|battle|invade|invasion|army|military|troops|"
                 r"soldier|weapon|nuclear|missile|crash|disaster|earthquake|tsunami|hurricane|tornado|flood|"
                 r"fire\b|fires\b|burn|explo|sank|sink|wreck|collapse|epidemic|pandemic|disease|virus|"
                 r"execut|hang(ed)?\b|prison|jail|arrest|convict|crime|criminal|trial\b|slave|riot|protest|"
                 r"coup|revolt|rebel|hostage|kidnap|abduct|injur|victim|casualt|famine|poison|suicide|"
                 r"crisis|scandal|resign|impeach|sex|abuse|drug|alcohol|nazi|hitler|holocaust|fascis|"
                 r"communis|dictator|regime|surrender|siege|annex|independence from|declared war|"
                 r"plague|terrorist|police|violen|tragedy|accident|hijack|rape|torture|blood|"
                 r"election|elected|president|prime minister|parliament|party\b|religio|church|pope|"
                 r"north korea|soviet|wine|beer|whisk|liquor|tobacco|cigar|casino|gambl|iran|iraq|afghan|syria|isis|taliban|cartel|mafia|gang|"
                 r"crown|coronat|treaty|united nations|security council|resolution|emperor|empress|"
                 r"king\b|kings\b|queen|throne|reign|duke|prince|law\b|laws\b|legislat|govern|"
                 r"convention\b|mandate|martial|chairman|nationalis|navy|admiral|general\b|cede|"
                 r"secede|colon|empire|ill-fated|fail|lost\b|tumor|surgery|union\b|vote|treat)", re.I)
GOOD = re.compile(r"(first|invent|discover|launch|land(ed|s)?\b|space|moon|orbit|astronaut|"
                  r"open(ed|s)?\b|publish|premiere|record|founded|built|complet|patent|"
                  r"animal|zoo|museum|park|library|book|film|movie|song|music|toy|game|sport|"
                  r"olympic|champion|win|won\b|telescope|satellite|planet|comet|dinosaur|"
                  r"flight|plane|airplane|car\b|train|railway|bridge|tower|ship sailed)", re.I)
GOOD_JOB = re.compile(r"(author|writer|illustrator|cartoonist|animator|inventor|scientist|astronaut|"
                      r"astronomer|physicist|chemist|biologist|engineer|composer|singer|musician|"
                      r"painter|artist|actor|actress|athlete|player|explorer|naturalist|"
                      r"mathematician|director|poet)", re.I)

NOT_KID_JOB = re.compile(r"(lawyer|journalist|politician|business|commentator|activist|columnist|"
                         r"historian|economist|philosopher|critic|banker|judge|diplomat|model\b|"
                         r"television host|talk show|radio host|wrestler|boxer|fighter|theolog|preacher|priest)", re.I)

def easy(s):
    """Skip text full of hard-to-say foreign spellings (the voice mangles them)."""
    return sum(1 for c in s if ord(c) > 127) <= 1

FUN = [(r"moon|mars|space|astronaut|rocket|planet|comet|telescope|satellite|orbit|star\b|nasa", 5),
       (r"dinosaur|fossil|animal|zoo|panda|whale|dog|cat\b|bird", 5),
       (r"invent|discover|first flight|airplane|patent|computer|web browser|robot|radio|telephone|television", 4),
       (r"book|story|cartoon|film|movie|animated|toy|game|disney|music|song|album|comic", 4),
       (r"railway|train|car\b|automobile|bridge|tower|ship|flight|balloon", 3),
       (r"champion|record|olympic|world cup|won\b|win", 2),
       (r"first", 1)]

def fun_score(txt):
    return sum(w for pat, w in FUN if re.search(pat, txt, re.I)) - len(txt) / 200

def clean(s):
    s = re.sub(r"\s*\([^)]*\)", "", s)           # drop (parentheticals)
    s = re.sub(r"^[A-Z][\w .'-]{0,40}: ", "", s)     # drop "Apollo program: " style prefixes
    s = s.replace("–", " to ").replace("—", ", ").replace("&", " and ")
    return re.sub(r"\s+", " ", s).strip().rstrip(".")

def history():
    t = now()
    data = get(f"https://api.wikimedia.org/feed/v1/wikipedia/en/onthisday/all/{t:%m}/{t:%d}")
    seen, events = set(), []
    for item in data.get("selected", []) + data.get("events", []):
        txt = item.get("text", "")
        if not txt or txt in seen or BAD.search(txt) or not GOOD.search(txt) or not easy(clean(txt)):
            continue
        seen.add(txt)
        events.append((item.get("year"), clean(txt)))
    events = [e for e in events if e[0] and len(e[1]) < 220]
    # the most kid-interesting first, one per year (the feed repeats items)
    events.sort(key=lambda e: -fun_score(e[1]))
    picked, years = [], set()
    for floor in (2, 0.5):          # loosen up on quiet days
        for y, txt in events:
            if y not in years and fun_score(txt) >= floor and len(picked) < 3:
                picked.append((y, txt)); years.add(y)
        if len(picked) >= 2:
            break
    events = sorted(picked)
    births = []
    for item in data.get("births", []):
        txt = item.get("text", "")
        if BAD.search(txt) or NOT_KID_JOB.search(txt) or not GOOD_JOB.search(txt) or not item.get("year") or not easy(clean(txt)):
            continue
        births.append((item["year"], clean(txt)))
    rank = ["author", "illustrator", "cartoonist", "animator", "astronaut", "inventor", "scientist",
            "astronomer", "explorer", "naturalist", "composer", "artist", "poet", "singer", "musician",
            "engineer", "mathematician", "physicist", "chemist", "biologist", "painter", "director",
            "actor", "actress", "athlete", "player", "writer"]
    def brank(b):
        low = b[1].lower()
        return min((i for i, r in enumerate(rank) if r in low), default=99)
    births = [b for b in births if b[0] <= t.year - 18]
    births.sort(key=lambda b: (brank(b), b[0]))
    births = births[:1]

    if not events and not births:
        raise RuntimeError("no kid-friendly items found today")
    day = f"{t:%B} {t.day}"
    segs = [f"Today is {t:%A}, {day}. Here's what happened on this day in history!", 0.7]
    log = [day]
    for y, txt in events:
        segs += [f"In {y}, {txt}.", 0.6]
        log.append(f"{y}: {txt}")
    for y, txt in births:
        name, _, who = txt.partition(",")
        segs += [f"And happy birthday to {name.strip()}, {who.strip()}, who was born on this day in {y}.", 0.6]
        log.append(f"born {y}: {txt}")
    segs.append("Call back tomorrow to hear about a new day!")
    render("history", segs, " | ".join(log))

# ---------- moon phase ----------

SYNODIC = 29.530588853
FULL_NAMES = {1: "Wolf Moon", 2: "Snow Moon", 3: "Worm Moon", 4: "Pink Moon", 5: "Flower Moon",
              6: "Strawberry Moon", 7: "Buck Moon", 8: "Sturgeon Moon", 9: "Harvest Moon",
              10: "Hunter's Moon", 11: "Beaver Moon", 12: "Cold Moon"}
MOON_FACTS = [
    "The moon is about two hundred and thirty eight thousand miles away. Driving there in a car would take about six months!",
    "The same side of the moon always faces Earth, so we never see the far side from here.",
    "Twelve astronauts have walked on the moon, and their footprints are still there, because there's no wind to blow them away.",
    "The moon has no air, so it's totally silent up there.",
    "On the moon you would weigh about one sixth as much as on Earth. You could jump super high!",
    "The moon is slowly moving away from Earth, about one and a half inches every year. That's how fast your fingernails grow!",
    "The dark spots on the moon are giant plains of old lava. People long ago thought they were seas.",
    "The moon doesn't make its own light. It shines because sunlight bounces off it.",
    "The moon pulls on Earth's oceans and makes the tides go in and out.",
    "A day on the moon, from one sunrise to the next, lasts about a month!",
]

def phase_name(age):
    for limit, name in [(1.85, "a new moon"), (5.54, "a waxing crescent"), (9.23, "a first quarter moon"),
                        (12.92, "a waxing gibbous moon"), (16.61, "a full moon"),
                        (20.30, "a waning gibbous moon"), (23.99, "a last quarter moon"),
                        (27.68, "a waning crescent")]:
        if age < limit:
            return name
    return "a new moon"

def next_phases_usno(t):
    """Exact next full and new moon from the US Naval Observatory; None on failure."""
    try:
        d = get(f"https://aa.usno.navy.mil/api/moon/phases/date?date={t:%Y-%m-%d}&nump=8")
        out = {}
        for p in d["phasedata"]:
            hh, mm = map(int, p["time"].split(":"))
            when = dt.datetime(p["year"], p["month"], p["day"], hh, mm, tzinfo=dt.timezone.utc).astimezone(TZ)
            if when > t and p["phase"] in ("Full Moon", "New Moon") and p["phase"] not in out:
                out[p["phase"]] = when
        return out if len(out) == 2 else None
    except Exception as e:
        print(f"USNO lookup failed ({e}), using estimate", file=sys.stderr)
        return None

def moon():
    t = now()
    # look at the moon at 8 pm tonight, when kids would see it
    sky = t.replace(hour=20, minute=0, second=0, microsecond=0)
    jd = sky.timestamp() / 86400 + 2440587.5
    age = ((jd - 2451550.1) % SYNODIC + SYNODIC) % SYNODIC
    lit = round((1 - math.cos(2 * math.pi * age / SYNODIC)) / 2 * 100)
    name = phase_name(age)
    nxt = next_phases_usno(t) or {
        "Full Moon": sky + dt.timedelta(days=((SYNODIC / 2 - age) % SYNODIC)),
        "New Moon": sky + dt.timedelta(days=(SYNODIC - age)),
    }

    def when(d):
        days = (d.date() - t.date()).days
        if days == 0: return "today"
        if days == 1: return "tomorrow"
        if days < 7: return f"this {d:%A}"
        return f"{d:%A}, {d:%B} {d.day}"

    segs = [f"Here's the moon report! Tonight the moon is {name}, and it's about {lit} percent lit up.", 0.5]
    if "full" in name:
        segs.append(f"Look for it rising in the east around sunset. December's full moon is called the "
                    f"{FULL_NAMES[t.month]}." if t.month == 12 else
                    f"Look for it rising in the east around sunset. This month's full moon is called the "
                    f"{FULL_NAMES[t.month]}.")
    elif "new" in name:
        segs.append("The moon is hiding near the sun, so it's too hard to see tonight. That makes it a great night to look at the stars!")
    elif "waxing" in name or "first" in name:
        segs.append("The moon is growing bigger each night. Look for it in the evening sky after sunset.")
    else:
        segs.append("The moon is getting smaller each night. It rises late, so it's easiest to spot in the early morning sky.")
    full = nxt["Full Moon"]
    segs += [0.5, f"The next full moon is {when(full)}. It's called the {FULL_NAMES[full.month]}.",
             0.5, "Here's a moon fact! " + MOON_FACTS[t.toordinal() % len(MOON_FACTS)],
             0.6, "Good night, moon!"]
    render("moon", segs, " ".join(s for s in segs if isinstance(s, str)))

if __name__ == "__main__":
    jobs = {"joke": joke, "history": history, "moon": moon}
    which = sys.argv[1:] or ["all"]
    names = list(jobs) if which == ["all"] else which
    rc = 0
    for n in names:
        try:
            jobs[n]()
        except Exception as e:
            print(f"{n} update failed, keeping old recording: {e}", file=sys.stderr)
            rc = 1
    sys.exit(rc)
