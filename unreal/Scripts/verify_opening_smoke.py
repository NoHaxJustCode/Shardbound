"""Fail-closed check for a fresh UE 5.9 opening smoke log, one hero per run."""
import argparse
from collections import Counter
from pathlib import Path
import re
import sys

REQUIRED = frozenset((
    "prologue starts with no chosen hero",
    "prologue locks selection and movement",
    "prologue reaches explicit choice",
    "chosen hero enters village",
    "movement reaches village marker",
    "context click completes village",
    "practice target available",
    "actual basic hit completes practice",
    "actual ability hit completes practice",
    "timed actual dodge exits harmless warning",
    "trial explicitly starts",
    "trial won through real actions",
    "explicit departure keeps protagonist",
    "physical arrival scene entered",
    "arrival remains navigable",
    "arrival permits learned dodge",
))
ENGINE = re.compile(r"LogInit: Engine Version: 5\.9\.\d+(?:[-+\s]|$)")
MARKER = re.compile(r"LogSmoke: Display: OPENING SMOKE (PASS|FAIL): (.+)$")
HERO = re.compile(r"LogSmoke: Display: OPENING SMOKE HERO: (Mira|Cael)$")
DONE = re.compile(r"LogSmoke: Display: OPENING SMOKE DONE: (\d+) failures$")
MEDIA = re.compile(r"LogTemp: Display: OPENING MEDIA (opening-animatic|hero-mira|hero-cael)\.mp4 (FRAME (\d+)x(\d+)|FINISHED|FALLBACK|STOPPED|MISSING)$")

def verify(lines, hero, require_media=False):
    passed, errors, engines, heroes, done = Counter(), [], [], [], []
    media = {}
    for raw in lines:
        line = raw.strip()
        if "LogInit: Engine Version:" in line:
            engines.append(bool(ENGINE.search(line)))
        mark, chosen, finish = MARKER.search(line), HERO.search(line), DONE.search(line)
        media_event = MEDIA.search(line)
        if require_media and media_event:
            clip, action, width, height = media_event.groups()
            if done:
                errors.append(f"Media event after completion: {clip}")
            events = media.setdefault(clip, [])
            if action.startswith("FRAME"):
                if int(width) < 1920 or int(height) < 1080:
                    errors.append(f"Media texture below 1080p: {clip} {width}x{height}")
                events.append("FRAME")
            else:
                events.append(action)
        if mark:
            if done or heroes != [hero]:
                errors.append("Check outside selected session: " + mark[2])
            if mark[1] == "PASS":
                passed[mark[2]] += 1
            else:
                errors.append("Failed: " + mark[2])
        elif chosen:
            if passed or done:
                errors.append("Unexpected hero marker after checks")
            heroes.append(chosen[1])
        elif finish:
            done.append(int(finish[1]))
        elif "OPENING SMOKE FAIL" in line or "Fatal error:" in line or "Critical error:" in line:
            errors.append("Runtime failure: " + line)
    if engines != [True]:
        errors.append("Expected exactly one Unreal 5.9 session")
    if heroes != [hero]:
        errors.append("Wrong/missing hero marker")
    if done != [0]:
        errors.append("Missing or nonzero completion")
    errors.extend("Missing: " + name for name in sorted(REQUIRED - passed.keys()))
    errors.extend("Duplicate: " + name for name, count in sorted(passed.items()) if count != 1)
    if require_media:
        expected = {"opening-animatic", f"hero-{hero.lower()}"}
        if set(media) != expected:
            errors.append("Unexpected/missing cinematic clip evidence")
        for clip in sorted(expected):
            if media.get(clip) != ["FRAME", "FINISHED"]:
                errors.append(f"{clip}: expected one submitted media texture and one natural finish, got {media.get(clip, [])}")
    return REQUIRED & passed.keys(), errors

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("--hero", required=True, choices=("Mira", "Cael"))
    parser.add_argument("--require-media", action="store_true", help="Require 1080p+ submitted texture and natural finish for prologue and selected hero; run with -OpeningWatch and staged clips.")
    args = parser.parse_args()
    with args.log.open(encoding="utf-8-sig", errors="replace") as lines:
        passed, errors = verify(lines, args.hero, args.require_media)
    print(f"{args.hero}: {len(passed)}/{len(REQUIRED)} required checks")
    for error in errors:
        print("FAIL: " + error, file=sys.stderr)
    return int(bool(errors))

if __name__ == "__main__":
    sys.exit(main())
