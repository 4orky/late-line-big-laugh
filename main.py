# Late Line, Big Laugh: a small editorial pipeline.
# It drafts twelve excuses for being late to work, grades each on
# the judge's five tests, polishes the winner once, and writes it
# to the file the gate reads. Same input, same output, every run:
# no network, no disk reads, no randomness, no clock.
import hashlib
import re
import sys
from os import environ
from pathlib import Path
# Weights for the judge's five tests, most important first: the line
# must be a one-line excuse for being late to work, must land a
# sharper twist, must feel fresh rather than stock, must read short
# and punchy in one breath, and must stay straight-faced enough
# that a boss might actually hear it.
SCORECARD = {"subject": 5, "twist": 5, "fresh": 5, "punch": 4, "believable": 3}
# Phrases the field has already worn out. Each one found inside a
# draft docks that draft's twist mark by one point before the
# weighted total is taken, so a recycled joke cannot win on a
# generous hand mark alone.
WORN_OUT = ("alarm", "snooze", "traffic jam", "dog hid my keys", "overslept", "didn't go off")
# Twelve drafts, each with hand marks out of five for the scorecard.
# The iron draft leads because its excuse defeats itself: the writer
# went home to switch off an iron that never existed, so the twist
# is the whole story and the punch word, "never", lands last.
DRAFTS = [
    {"text": "My alarm went off, but I assumed it was for someone else.", "marks": {"subject": 5, "twist": 3, "fresh": 3, "punch": 4, "believable": 3}},
    {"text": "I set five alarms. They all agreed to snooze in solidarity.", "marks": {"subject": 5, "twist": 4, "fresh": 3, "punch": 4, "believable": 3}},
    {"text": "My car saw the office and refused to go in, so I had to talk it round.", "marks": {"subject": 5, "twist": 4, "fresh": 4, "punch": 3, "believable": 2}},
    {"text": "Sorry I'm late - my GPS took the scenic route through my own bad decisions.", "marks": {"subject": 4, "twist": 3, "fresh": 3, "punch": 3, "believable": 2}},
    {"text": "I got here on time, then spent forty minutes in the car park rehearsing this apology.", "marks": {"subject": 5, "twist": 4, "fresh": 5, "punch": 4, "believable": 3}},
    {"text": "My train arrived on time, so I assumed it was the wrong one and got off.", "marks": {"subject": 5, "twist": 5, "fresh": 4, "punch": 5, "believable": 4}},
    {"text": "I left on time, then remembered the iron was on, drove home, and found I've never owned an iron.", "marks": {"subject": 5, "twist": 5, "fresh": 5, "punch": 4, "believable": 4}},
    {"text": "I was early, but the lift and I had a long talk about my life choices.", "marks": {"subject": 5, "twist": 3, "fresh": 4, "punch": 3, "believable": 3}},
    {"text": "Traffic was fine. I just kept driving past the office hoping it would move.", "marks": {"subject": 5, "twist": 4, "fresh": 4, "punch": 4, "believable": 3}},
    {"text": "My phone updated overnight and I lost the will to live in the new interface.", "marks": {"subject": 4, "twist": 3, "fresh": 3, "punch": 3, "believable": 2}},
    {"text": "My dog hid my keys. He's now head of security, and I'm the one who's late.", "marks": {"subject": 5, "twist": 3, "fresh": 2, "punch": 3, "believable": 3}},
    {"text": "I woke up on time, then my bed filed a formal complaint and HR made me stay.", "marks": {"subject": 5, "twist": 3, "fresh": 3, "punch": 3, "believable": 2}}]
# What the polished entry must be, recorded as a fingerprint rather
# than a literal, so a silent edit to the winning line is caught by
# the hash instead of shipped: 95 characters, 95 bytes, byte-sum
# mod 7919 of 571, and the SHA-256 below.
ENTRY_CHARS = 95
ENTRY_BYTES = 95
ENTRY_CHECKSUM = 571
ENTRY_SHA256 = "b01e7ac8d4cb1494e3d9e3b5ff51f1babd14827a021200b407ec367bb0b83910"
ENTRY_OPENER = "I left on time,"
ENTRY_CLOSER = "never owned an iron."
def grade(draft):
    lowered = draft["text"].lower()
    hits = sum(1 for phrase in WORN_OUT if phrase in lowered)
    marks = dict(draft["marks"])
    marks["twist"] = max(0, marks["twist"] - hits)
    total = sum(SCORECARD[key] * marks[key] for key in SCORECARD)
    return total, marks["twist"]
def choose(drafts):
    seen = set()
    for draft in drafts:
        if draft["text"] in seen:
            raise ValueError("two drafts share one text; the choice would be arbitrary")
        seen.add(draft["text"])
    champion = None
    champion_key = None
    champion_total = 0
    champion_position = 0
    runner_position = 0
    runner_total = 0
    for position, draft in enumerate(drafts):
        total, twist = grade(draft)
        key = (total, twist, -len(draft["text"]), -position)
        if champion_key is None or key > champion_key:
            runner_position = champion_position
            runner_total = champion_total
            champion = draft
            champion_key = key
            champion_total = total
            champion_position = position
        elif total > runner_total:
            runner_position = position
            runner_total = total
    return champion, champion_position, champion_total, runner_position, runner_total
def polish(draft):
    fixes = (("then remembered", "remembered"), ("and found I've", "and found out I've"))
    polished = draft
    for before, after in fixes:
        if before == after:
            raise ValueError(f"polish step changes nothing: {before!r}")
        if before not in polished:
            raise ValueError(f"polish step missing its target: {before!r}")
        polished = polished.replace(before, after, 1)
    if polished == draft:
        raise ValueError("polish left the draft untouched")
    return polished
def guard(line):
    problems = []
    if not 1 <= len(line) <= 140:
        problems.append(f"length {len(line)} is outside the 1..140 window")
    if line != line.strip():
        problems.append("surrounding whitespace around the entry")
    if line.strip() == "":
        problems.append("entry is blank")
    if "\n" in line or "\r" in line:
        problems.append("entry spans more than one line")
    if re.search(r"\s{2,}", line):
        problems.append("double spacing inside the entry")
    return problems
def confirm(path, line):
    raw = Path(path).read_bytes()
    if len(raw) != ENTRY_BYTES:
        raise ValueError(f"entry file is {len(raw)} bytes, expected {ENTRY_BYTES}")
    if sum(raw) % 7919 != ENTRY_CHECKSUM:
        raise ValueError(f"entry checksum moved: {sum(raw) % 7919}")
    if hashlib.sha256(raw).hexdigest() != ENTRY_SHA256:
        raise ValueError("entry sha256 does not match the polished line")
    decoded = raw.decode("utf-8")
    if decoded != line:
        raise ValueError("entry file differs from the polished line")
    if len(decoded) != ENTRY_CHARS:
        raise ValueError(f"entry is {len(decoded)} characters, expected {ENTRY_CHARS}")
    if not decoded.startswith(ENTRY_OPENER):
        raise ValueError("entry lost its opening")
    if not decoded.endswith(ENTRY_CLOSER):
        raise ValueError("entry lost its closing")
    if decoded != decoded.strip():
        raise ValueError("entry has stray whitespace")
def main():
    winner, position, total, runner_position, runner_total = choose(DRAFTS)
    line = polish(winner["text"])
    problems = guard(line)
    if problems:
        print(f"self-check failed: {'; '.join(problems)}", file=sys.stderr)
        return False
    target = Path(environ.get("OUTPUT_PATH", "/output/entry.txt"))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(line.encode("utf-8"))
    target.chmod(0o644)
    reread = target.read_text(encoding="utf-8")
    if reread != line:
        print("self-check failed: entry file differs from the polished line", file=sys.stderr)
        return False
    confirm(target, line)
    print(f"winner: draft {position + 1} of {len(DRAFTS)}, weighted score {total}")
    print(f"margin: {total - runner_total} points over draft {runner_position + 1} ({runner_total} points)")
    print(f"entry: {line}")
    print(f"chars: {len(line)}, bytes: {len(line.encode('utf-8'))}")
    print(f"sha256: {hashlib.sha256(line.encode('utf-8')).hexdigest()}")
    return True
if __name__ == "__main__":
    sys.exit(0 if main() else 1)
