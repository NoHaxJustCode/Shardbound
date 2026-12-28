#!/usr/bin/env python3
"""Build the game and run the engine smoke tests at several render and physics rates. Stdlib only.

Set GODOT to the Godot 4.8 .NET executable. A display is required (use xvfb-run on headless Linux).
Set SMOKE_NO_DRAW=1 on a machine without a graphics card to skip drawing, which is many times faster.
Exits nonzero if the build, the import or any run fails, hangs, prints an engine error or does not report
exactly the expected checks. The full output of every step is kept in build/engine-smoke/.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# (rendered frames per second, physics ticks per second)
RATES = [(30, 60), (60, 60), (144, 60), (60, 30), (60, 120)]
# Script name and its number of checks. Update the number together with the script, so that a skipped or
# lost check fails the run. One per line, so that branches adding suites do not collide.
SUITES = [
    ("movement_smoke", 34),
    ("combat_smoke", 12),
    ("ability_smoke", 13),
    ("arena_smoke", 22),
    ("party_smoke", 24),
    ("gear_smoke", 23),
    ("world_smoke", 20),
    ("story_smoke", 34),
    ("tales_smoke", 36),
    ("realm_smoke", 15),
    ("slice_smoke", 18),
    ("hud_smoke", 10),
    ("flow_smoke", 16),
    ("pack_smoke", 19),
    ("place_smoke", 23),
    ("errand_smoke", 17),
    ("title_smoke", 16),
    ("audio_smoke", 30),
]
LOGS = ROOT / "build" / "engine-smoke"
ERROR_LINE = re.compile(r"^\s*(SCRIPT ERROR|USER SCRIPT ERROR|USER ERROR|ERROR|Parse Error|handle_crash)\b")


def engine_errors(output: str) -> list[str]:
    return [line for line in output.splitlines() if ERROR_LINE.match(line)]


def evaluate(returncode: int, output: str, expected: int) -> list[str]:
    """Return why a smoke run is not acceptable. An empty list means it passed."""
    problems = []
    if returncode != 0:
        problems.append(f"exit code {returncode}")

    checks = re.findall(r"^CHECK (PASS|FAIL) (.+?)  ", output, flags=re.MULTILINE)
    names = [name for _, name in checks]
    if expected <= 0 or len(checks) != expected:
        problems.append(f"expected {expected} checks, saw {len(checks)}")
    if len(set(names)) != len(names):
        problems.append("duplicate check names")
    problems += [f"failed: {name}" for status, name in checks if status == "FAIL"]

    summaries = re.findall(r"^RESULT checks=(\d+) fails=(\d+)\s*$", output, flags=re.MULTILINE)
    if summaries != [(str(expected), "0")]:
        problems.append(f"result line missing or wrong: {summaries}")
    problems += [f"engine error: {line.strip()}" for line in engine_errors(output)]
    return problems


def run(name: str, command: list[str], timeout: int = 600) -> tuple[int, str]:
    """Run a step and keep its complete output, including when it times out."""
    log = LOGS / f"{name}.log"
    with log.open("w", encoding="utf-8") as sink:
        try:
            code = subprocess.run(command, cwd=ROOT, stdout=sink, stderr=subprocess.STDOUT,
                                  timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            sink.write("\nTIMEOUT\n")
            code = 124
    return code, log.read_text(encoding="utf-8", errors="replace")


def main() -> int:
    godot = os.environ.get("GODOT") or shutil.which("godot")
    if not godot:
        print("NOT_RUN: set GODOT to the Godot .NET executable", file=sys.stderr)
        return 2
    LOGS.mkdir(parents=True, exist_ok=True)

    steps = (("build", ["dotnet", "build", "Shardbound.sln"]),
             ("import", [godot, "--headless", "--path", "game", "--import"]))
    for name, command in steps:
        code, output = run(name, command)
        if code or (name == "import" and engine_errors(output)):
            print(f"FAIL {name}: exit {code}\n{output}", file=sys.stderr)
            return 1

    failed = 0
    for suite, expected in SUITES:
        script = ROOT / "tests" / "engine" / f"{suite}.gd"
        for fps, ticks in RATES:
            label = f"{suite}: render {fps} fps, physics {ticks} Hz"
            command = [godot, "--path", "game", "--rendering-driver", "opengl3", "--audio-driver", "Dummy",
                       "--fixed-fps", str(fps), "--script", str(script), "--", str(ticks)]
            if os.environ.get("SMOKE_NO_DRAW"):
                command.append("nodraw")
            code, output = run(f"{suite}-{fps}-{ticks}", command, timeout=300)
            problems = evaluate(code, output, expected)
            if problems:
                failed += 1
                print(f"FAIL {label}: " + "; ".join(problems))
                print(f"--- full output ---\n{output}--- end ---")
            else:
                print(f"PASS {label}: exit 0, {expected}/{expected} checks")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
