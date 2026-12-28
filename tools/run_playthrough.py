#!/usr/bin/env python3
"""Plays the real game from a first launch to after the boss, with clicks and keys only.

Set GODOT to the Godot .NET executable, and build and import the project first (tools/run_engine_smoke.py does both).
Each game starts from nothing, and each of its stages is a separate launch that continues from the save the one before
it left. Saves go to a fresh folder under build/playthrough, never to the player's own. Pass --shots to keep screenshots there too.
Drops are random, as they are for a player, so a rare failure is a finding to look at, not noise to rerun away.
An automated pass says nothing about how the game feels to play.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_engine_smoke import ROOT, evaluate  # noqa: E402

# One list of stages per game, each with its number of checks. Update the number together with the script.
GAMES = [
    [("first_launch", 8), ("story", 7), ("chapter_two", 6), ("wilderness", 7), ("guild", 6), ("trail", 3), ("warden", 5), ("after", 6)],
    [("alone", 5)],
]
OUT = ROOT / "build" / "playthrough"


def play(godot: str, stages: list[tuple[str, int]], shots: bool) -> bool:
    """Play one game in its own data folder. Stops at the first stage that fails, as later ones need it."""
    run = Path(tempfile.mkdtemp(prefix="run-", dir=OUT))
    data = run / "data"
    data.mkdir()
    # Where Godot keeps user:// on Linux and on Windows.
    env = dict(os.environ, XDG_DATA_HOME=str(data), APPDATA=str(data))
    script = ROOT / "tests" / "engine" / "playthrough.gd"
    for stage, expected in stages:
        command = [godot, "--path", "game", "--rendering-driver", "opengl3", "--audio-driver", "Dummy",
                   "--fixed-fps", "60", "--script", str(script), "--", "60", stage]
        if shots:
            command.append(str(run))
        log = run / f"{stage}.log"
        with log.open("w", encoding="utf-8") as sink:
            try:
                code = subprocess.run(command, cwd=ROOT, env=env, stdout=sink, stderr=subprocess.STDOUT,
                                      timeout=300).returncode
            except subprocess.TimeoutExpired:
                sink.write("\nTIMEOUT\n")
                code = 124
        problems = evaluate(code, log.read_text(encoding="utf-8", errors="replace"), expected)
        if problems:
            print(f"FAIL {stage}: " + "; ".join(problems) + f"\nLog: {log}. Later stages of this game did not run.")
            return False
        print(f"PASS {stage}: {expected}/{expected} checks")
    return True


def main() -> int:
    godot = os.environ.get("GODOT") or shutil.which("godot")
    if not godot:
        print("NOT_RUN: set GODOT to the Godot .NET executable", file=sys.stderr)
        return 2

    OUT.mkdir(parents=True, exist_ok=True)
    passed = [play(godot, stages, "--shots" in sys.argv[1:]) for stages in GAMES]
    return 0 if all(passed) else 1


if __name__ == "__main__":
    raise SystemExit(main())
