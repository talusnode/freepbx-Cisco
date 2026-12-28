#!/usr/bin/env python3
"""Weather-by-phone for FreePBX (*61).
Every 15 min (cron) fetch the free National Weather Service forecast for each
house in CITIES (US only) and render it to /var/lib/asterisk/sounds/custom/weather.wav
with Piper (Ryan voice; flite as fallback) + sox. Dialling *61 just plays that file, so it answers instantly.
If the fetch fails, the previous recording is kept.
"""
import json, os, re, subprocess, sys, tempfile, urllib.request

# EDIT THIS. House code -> (lat, lon, spoken name). "" is the main house -> custom/weather.wav.
# Other houses -> custom/weather-<code>.wav. Which one a caller hears is set in the
# *61 dialplan in extensions_custom.conf: 2xx = house2, 3xx = house3, others = main house.
# The values below are city-center examples, not anyone's home.
CITIES = {
    "": (41.8781, -87.6298, "Chicago"),
    "house2": (47.6062, -122.3321, "Seattle"),
    "house3": (40.7128, -74.0060, "New York"),
}
SND = "/var/lib/asterisk/sounds/custom"
PIPER = "/opt/piper/bin/piper"
VOICE = "/opt/piper/voices/en_US-ryan-medium.onnx"
UA = {"User-Agent": "home-pbx-weather/1.0", "Accept": "application/geo+json"}

def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)

def say_friendly(t):
    t = t.replace("%", " percent").replace("mph", "miles per hour")
    t = re.sub(r"\b(\d+) to (\d+)\b", r"\1 to \2", t)
    return t

def tip(temp, words):
    w = words.lower()
    if "snow" in w:
        extra = " Snow is in the forecast. Maybe it's a snowman day!"
    elif "rain" in w or "shower" in w or "storm" in w:
        extra = " It might rain, so grab a raincoat."
    else:
        extra = ""
    if temp <= 32:
        base = "Brr, it's freezing! Wear a big coat, a hat and gloves."
    elif temp < 50:
        base = "It's chilly. Wear a warm jacket."
    elif temp < 68:
        base = "A sweatshirt or light jacket should be good."
    else:
        base = "It's warm. T-shirt weather!"
    return base + extra

def main(code, LAT, LON, PLACE):
    name = "weather" + ("-" + code if code else "")
    OUT = f"{SND}/{name}.wav"
    TXT = f"{SND}/{name}.txt"
    pts = get(f"https://api.weather.gov/points/{LAT},{LON}")["properties"]
    hourly = get(pts["forecastHourly"])["properties"]["periods"][0]
    periods = get(pts["forecast"])["properties"]["periods"][:2]
    now_t = int(hourly["temperature"])
    now_w = hourly["shortForecast"]
    parts = [f"Here's the weather for {PLACE}.",
             f"Right now it's {now_t} degrees and {now_w.lower()}."]
    for p in periods:
        parts.append(f"{p['name']}: {p['detailedForecast']}")
    parts.append(tip(now_t, now_w + " " + periods[0]["shortForecast"]))
    text = say_friendly(" ".join(parts))

    d = os.path.dirname(OUT)
    with tempfile.TemporaryDirectory() as tmp:
        raw = os.path.join(tmp, "raw.wav")
        fin = os.path.join(d, f".{name}.tmp.wav")
        try:
            subprocess.run([PIPER, "-m", VOICE, "-f", raw], input=text.encode(),
                           check=True, capture_output=True, timeout=180)
        except Exception as e:
            print(f"piper failed ({e}), falling back to flite", file=sys.stderr)
            subprocess.run(["flite", "-voice", "slt", "-t", text, "-o", raw], check=True)
        subprocess.run(["sox", raw, "-r", "8000", "-c", "1", "-b", "16", fin], check=True)
        os.chmod(fin, 0o644)
        os.replace(fin, OUT)  # atomic swap, never a half-written file
    with open(TXT, "w") as f:
        f.write(text + "\n")
    try:
        import pwd
        a = pwd.getpwnam("asterisk")
        os.chown(OUT, a.pw_uid, a.pw_gid); os.chown(TXT, a.pw_uid, a.pw_gid)
    except Exception:
        pass
    print(text)

if __name__ == "__main__":
    rc = 0
    for code, (lat, lon, place) in CITIES.items():
        try:
            main(code, lat, lon, place)
        except Exception as e:
            print(f"weather update for {place} failed, keeping old recording: {e}", file=sys.stderr)
            rc = 1
    sys.exit(rc)
