#!/usr/bin/env python3
"""Build the game and run the engine smoke tests at several render and physics rates. Stdlib only.

Set GODOT to the Godot 4.8 .NET executable. A display is required (use xvfb-run on headless Linux).
Exits nonzero if the build, the import or any run fails, hangs or does not report a clean result.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tests" / "engine" / "movement_smoke.gd"
# (rendered frames per second, physics ticks per second)
RATES = [(30, 60), (60, 60), (144, 60), (60, 30), (60, 120)]


def run(command: list[str], timeout: int = 600) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=ROOT, text=True, capture_output=True, timeout=timeout)


def main() -> int:
    godot = os.environ.get("GODOT") or shutil.which("godot")
    if not godot:
        print("NOT_RUN: set GODOT to the Godot .NET executable", file=sys.stderr)
        return 2

    for command in (["dotnet", "build", "Shardbound.sln"], [godot, "--headless", "--path", "game", "--import"]):
        result = run(command)
        if result.returncode:
            print(result.stdout + result.stderr, file=sys.stderr)
            return 1

    failed = 0
    for fps, ticks in RATES:
        label = f"render {fps} fps, physics {ticks} Hz"
        command = [godot, "--path", "game", "--rendering-driver", "opengl3", "--audio-driver", "Dummy",
                   "--fixed-fps", str(fps), "--script", str(SCRIPT), "--", str(ticks)]
        try:
            result = run(command, timeout=300)
        except subprocess.TimeoutExpired:
            print(f"FAIL {label}: timed out")
            failed += 1
            continue
        output = result.stdout + result.stderr
        summary = re.search(r"RESULT checks=(\d+) fails=(\d+)", output)
        clean = result.returncode == 0 and summary and summary[2] == "0" and "SCRIPT ERROR" not in output
        print(f"{'PASS' if clean else 'FAIL'} {label}: exit {result.returncode}, "
              f"{summary[0] if summary else 'no result line'}")
        if not clean:
            failed += 1
            print("\n".join(line for line in output.splitlines() if "FAIL" in line or "ERROR" in line))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
