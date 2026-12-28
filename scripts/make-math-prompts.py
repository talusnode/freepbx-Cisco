#!/usr/bin/env python3
"""Math games (123 adding, 124 times quiz, 125 times helper, 126 calculator) prompt builder.
Renders every sentence the math game says with the same Piper "Ryan" voice
the weather line uses (flite fallback), as 8 kHz mono wav files in
/var/lib/asterisk/sounds/custom/math/. Run once, or again after editing PHRASES.
"""
import os, subprocess, sys, tempfile, pwd

OUT = "/var/lib/asterisk/sounds/custom/math"
PIPER = "/opt/piper/bin/piper"
VOICE = "/opt/piper/voices/en_US-ryan-medium.onnx"
SPEED = "1.35"   # Piper length_scale: bigger = slower. 1.0 is Piper's normal pace.

PHRASES = {
    "welcome": "Hi! It's math time! I'll ask you an adding problem. "
               "Just press the number buttons to answer. I'll check it right away. "
               "Ready? Let's go!",
    "welcome-times": "Hi! It's times table time! I'll ask you a multiplying problem. "
                     "Just press the number buttons to answer. I'll check it right away. "
                     "Ready? Let's go!",
    "what-is": "What is",
    "times": "times",
    "plus": "plus",
    "equals": "equals",
    "right1": "Correct! Great job!",
    "right2": "You got it!",
    "right3": "That's right! Awesome!",
    "right4": "Yes! You're a math star!",
    "try-again": "Hmm, not quite. Try again!",
    "good-try": "Good try! Here's the answer.",
    "thats": "That's",
    "in-a-row": "in a row! You're on fire!",
    "still-there": "Are you still there? Just press the number buttons to answer.",
    "next": "Here's the next one.",
    "you-got": "You got",
    "right-today": "right. Thanks for playing! Bye bye!",
    "is": "is",
    "minus": "minus",
    "divided-by": "divided by",
    "negative": "negative",
    "hundred": "hundred",
    "thousand": "thousand",
    "million": "million",
    "remainder": "remainder",
    "tt-welcome": "This is the times table helper! Type a number, then another number, "
                  "and I'll multiply them for you. For ten, press one, then zero. "
                  "Press star when you're all done.",
    "tt-first": "Type the first number.",
    "tt-second": "Now type the second number.",
    "calc-welcome": "This is the calculator! Press star any time to hang up.",
    "calc-number": "Type a number, then press the pound key.",
    "calc-op": "Press one to add. Two to take away. Three to multiply. Or four to divide.",
    "calc-next": "Now type the next number, then press pound.",
    "calc-oops": "Oops, that's not one of the choices.",
    "divide-zero": "Uh oh! Nobody can divide by zero. Let's try a different one.",
    "bye-short": "Bye bye!",
}
WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight",
         "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen",
         "sixteen", "seventeen", "eighteen", "nineteen"]
TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy",
        "eighty", "ninety"]

def words(n):
    if n < 20:
        return WORDS[n]
    if n == 100:
        return "one hundred"
    t, o = divmod(n, 10)
    return TENS[t] + ("" if o == 0 else " " + WORDS[o])

# Single numbers (used by the 126 calculator). Lowercase with no full stop: Piper
# clips one-word sentences like "Eight." badly; the checker below retries any that clip.
for n in range(0, 101):
    PHRASES[f"n{n}"] = words(n)

# Whole sentences, so numbers are never stitched from short clips (short clips
# lose their endings). q/ = question, a/ = reveal, tt/ = times helper (125),
# score/ = goodbye with score, streak/ = cheer every 5 in a row.
def C(n):
    return words(n).capitalize()
for a in range(0, 11):
    for b in range(0, 11):
        PHRASES[f"q/plus-{a}-{b}"] = f"What is {words(a)} plus {words(b)}?"
        PHRASES[f"a/plus-{a}-{b}"] = f"{C(a)} plus {words(b)} equals {words(a + b)}."
        PHRASES[f"q/times-{a}-{b}"] = f"What is {words(a)} times {words(b)}?"
        PHRASES[f"a/times-{a}-{b}"] = f"{C(a)} times {words(b)} equals {words(a * b)}."
        PHRASES[f"tt/{a}-{b}"] = f"{C(a)} times {words(b)} is {words(a * b)}."
for n in range(0, 101):
    PHRASES[f"score/{n}"] = f"You got {words(n)} right. Thanks for playing! Bye bye!"
for n in range(5, 101, 5):
    PHRASES[f"streak/{n}"] = f"That's {words(n)} in a row! You're on fire!"

TAIL_OK_DB = -30.0   # last 50 ms of Piper's audio must be quieter than this (= speech finished)

def piper(text, raw):
    subprocess.run([PIPER, "-m", VOICE, "-f", raw,
                    "--length_scale", SPEED, "--sentence_silence", "0.2"],
                   input=text.encode(), check=True, capture_output=True, timeout=120)

def tail_db(raw):
    """RMS level of the last 50 ms. Loud = the word was cut off mid-sound."""
    r = subprocess.run(["sox", raw, "-n", "reverse", "trim", "0", "0.05", "stats"],
                       capture_output=True, text=True)
    for line in r.stderr.splitlines():
        if line.startswith("RMS lev dB"):
            v = line.split()[-1]
            return -120.0 if v == "-inf" else float(v)
    return 0.0

def candidates(text):
    bare = text.rstrip(".!?")
    out = [text, bare, bare + "...", bare + ", "]
    return list(dict.fromkeys(out))

def render(name, text, dest):
    """Try wordings until Piper's audio ends cleanly; keep the cleanest. Returns a report line."""
    best = None
    with tempfile.TemporaryDirectory() as tmp:
        for i, t in enumerate(candidates(text)):
            raw = os.path.join(tmp, f"raw{i}.wav")
            try:
                piper(t, raw)
            except Exception as e:
                print(f"{name}: piper failed ({e}), using flite", file=sys.stderr)
                subprocess.run(["flite", "-voice", "slt", "-t", text, "-o", raw], check=True)
            db = tail_db(raw)
            if best is None or db < best[0]:
                best = (db, t, raw)
            if db <= TAIL_OK_DB:
                break
        db, used, raw = best
        # No silence trimming at all (it was eating soft endings). Turn Piper's
        # full-scale output down before resampling so it can't clip, add a short
        # pause each side, even out loudness.
        subprocess.run(["sox", "-v", "0.7", raw, "-r", "8000", "-c", "1", "-b", "16", dest,
                        "pad", "0.1", "0.25", "norm", "-3"], check=True)
    dur = float(subprocess.run(["soxi", "-D", dest], capture_output=True, text=True).stdout)
    flag = "CLIPPED" if db > TAIL_OK_DB else ("retried" if used != text else "ok")
    return f"{flag}\t{name}\t{dur:.2f}s\ttail {db:.1f} dB\t{used!r}"

def main():
    from concurrent.futures import ThreadPoolExecutor
    os.makedirs(OUT, exist_ok=True)
    a = pwd.getpwnam("asterisk")
    only = sys.argv[1:]   # optional: only names starting with these prefixes
    jobs = {n: t for n, t in PHRASES.items() if not only or n.startswith(tuple(only))}
    def one(item):
        name, text = item
        dest = os.path.join(OUT, name + ".wav")
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        line = render(name, text, dest)
        os.chmod(dest, 0o644)
        os.chown(dest, a.pw_uid, a.pw_gid)
        return line
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as pool:
        lines = list(pool.map(one, jobs.items()))
    for root, dirs, files in os.walk(OUT):
        os.chown(root, a.pw_uid, a.pw_gid)
    with open("/var/log/math-prompts.txt", "w") as f:
        f.write("\n".join(lines) + "\n")
    bad = [l for l in lines if not l.startswith("ok")]
    print(f"wrote {len(lines)} prompts to {OUT}; {len(bad)} needed a retry or still clip "
          f"(full list: /var/log/math-prompts.txt)")
    for l in bad:
        print(l)

if __name__ == "__main__":
    main()
