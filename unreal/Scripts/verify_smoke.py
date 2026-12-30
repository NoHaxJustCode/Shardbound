"""Fail-closed verification of the full UE 5.9 Shardbound smoke log."""
import argparse
from collections import Counter
from pathlib import Path
import re
import sys

# Keep these names in sync with ShardboundSmokeTest.cpp. Optional asset checks
# are mandatory for a full playtest gate, even if the engine skips their branches.
GROUPS = {
    "core input": (
        "MoveForward", "MoveRight", "MoveBack", "MoveLeft",
        "moving the mouse turns the view", "moving the mouse up looks up",
        "hero faces the way the camera looks", "dodge goes forward",
        "same-frame back and dodge travels backward",
        *(f"ability {n} fired" for n in range(1, 5)),
    ),
    "town": ("walks in through the house door", "the house wall blocks",
             "sunlit in the open", "shaded behind the house"),
    "Mira animation": ("stands idle", "runs when moving", "thrusts on attack",
                       "Mira has a blink"),
    "guardian": (
        "the guardian notices and walks up", "the slam marks where the hero stands",
        "the fight music takes over", "the slam shakes the view",
        "standing in the mark hurts", "dodging out of the mark avoids the slam",
        "the thrust hurts the guardian", "the guardian can be beaten",
        "the hero can lose", "both start again after a loss",
    ),
    "Cael": ("Tab offers the choice of hero", "2 chooses Cael",
             "Cael has a blink and a serious face", "Cael runs", "Cael cuts the guardian"),
    "abilities": (
        *(f"Mira ability {n} hurts the guardian" for n in range(1, 5)),
        *(f"Cael ability {n} hurts the guardian" for n in (1, 3, 4)),
        "Guard gives a shield",
    ),
    "settings": ("Escape shows the settings", "settings pauses world", "5 switches screen shake",
                 "settings freezes combat", "no shake when it is off", "Escape resumes gameplay"),
    "audio": tuple(f"sound {cue} played" for cue in (
        "lance_hit", "sword_hit", "hero_hurt", "lance_cast", "cleave_cast",
        "rush", "guard", "mark_cast", "big_mark", "blast", "big_blast",
        "dodge", "circle_warning", "slam", "enemy_down", "victory",
        "defeat", "footstep_concrete",
    )),
}
REQUIRED = frozenset(name for names in GROUPS.values() for name in names)
CHECK = re.compile(r"LogSmoke: Display: SMOKE (PASS|FAIL): (.+)$")
DONE = re.compile(r"LogSmoke: Display: SMOKE DONE: (\d+) failures$")
ENGINE = re.compile(r"LogInit: Engine Version: 5\.9\.\d+(?:[-+\s]|$)")

def verify(lines):
    """Return (passed names, problems). No successful subset counts as full coverage."""
    passed = Counter()
    failures = []
    done = []
    engines = []
    problems = []
    for raw in lines:
        line = raw.strip()
        if "LogInit: Engine Version:" in line:
            if passed or failures or done:
                problems.append("Engine version marker after smoke checks")
            engines.append(bool(ENGINE.search(line)))
        check = CHECK.search(line)
        completion = DONE.search(line)
        if check:
            if done:
                problems.append("Check after completion: " + check[2])
            if check[1] == "PASS":
                passed[check[2]] += 1
            else:
                failures.append(check[2])
        elif completion:
            done.append(int(completion[1]))
        elif "LogSmoke: Display: SMOKE " in line:
            problems.append("Unrecognized smoke marker: " + line)
        if "LogWindows: Error: Fatal error:" in line or "Critical error:" in line:
            problems.append("Fatal runtime error: " + line)
    if engines != [True]:
        problems.append("Expected exactly one Unreal Engine 5.9 version marker")
    if done != [0]:
        problems.append(f"Expected exactly one zero-failure completion; found {done}")
    problems.extend("Failed check: " + name for name in failures)
    problems.extend("Missing required check: " + name for name in sorted(REQUIRED - passed.keys()))
    problems.extend("Duplicate check: " + name for name, count in sorted(passed.items()) if count > 1)
    return set(passed), problems

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path, help="Fresh log from a single full smoke run")
    args = parser.parse_args(argv)
    try:
        with args.log.open(encoding="utf-8-sig", errors="replace") as log:
            passed, problems = verify(log)
    except OSError as exc:
        print(f"Cannot read smoke log: {exc}", file=sys.stderr)
        return 1
    for group, names in GROUPS.items():
        covered = sum(name in passed for name in names)
        print(f"{group}: {covered}/{len(names)}")
    print(f"Required coverage: {len(REQUIRED & passed)}/{len(REQUIRED)}")
    for problem in problems:
        print(f"FAIL: {problem}", file=sys.stderr)
    print("FULL SMOKE GATE FAILED" if problems else "FULL SMOKE GATE PASSED")
    return int(bool(problems))

if __name__ == "__main__":
    sys.exit(main())
