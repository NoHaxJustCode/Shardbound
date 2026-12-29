# Verification of pull requests 53, 54 and 55 (2026-12-29, Unreal 5.9, Windows)

Merged into `main` at `8ca2fab`. The merged tree is the combination `7da40f8` plus `03e18cc` (on 53) and `35d3f09` (on 54).

## Commands and results

| What | Command | Result |
| --- | --- | --- |
| Full build and link | `Build.bat ShardboundEditor Win64 Development -project=unreal/Shardbound.uproject` | Succeeded |
| Asset import in a fresh checkout | `UnrealEditor-Cmd ... -run=pythonscript` with `import_town.py`, `import_characters.py`, `import_audio.py` | All three done, 58 of 58 sounds |
| Automation | `-ExecCmds="Automation RunTests Shardbound.Combat.LancePath+Shardbound.HUD.ActionStrip+Shardbound.Controls;Quit"` | 5 of 5 succeeded |
| Self-test, first run on `7da40f8` | `-game -windowed -SmokeTest`, then `verify_smoke.py` | **Failed, 64 of 67**: the guardian was not beaten (hero 0, guardian 106), so its two victory sounds never played |
| Self-test after the fixes | same, run twice on the final tree (three times after the first fix alone) | 67 of 67; won with the hero at 100 |
| Python tests | `python -m unittest discover -s unreal/Scripts -p "test_*.py"` | 13 passed |

## Fixes made

1. 53: the fight test pressed Dodge in the same frame as Back, so the hero dodged toward the guardian. It now dodges once Back has been held.
2. 53: with the world paused the music kept playing, but keys 1 and 2 did not change it until resume. The music actor now ticks while paused, with fades and timers held.
3. 54: the bottom hint and the shield value were hard to read on the pale cobbles. Both have a dark backing.

## Behaviour checks

These were driven by a temporary in-game script sending real key events, not by a person at the keyboard. The script is not committed.

- Lance: hits straight ahead; keeps its path when the hero turns and moves after release; takes the facing at release; is not steered back.
- A wall stops the Lance, Mira's thrust and Cael's cut. From 4.5 m above, all three miss.
- HUD viewed at 1024x768 and 1600x900 (rendered offscreen, because the display caps a window at 720 lines), and with a long remapped key name.
- Rebinding to Escape, Tab, 1, 5 or a non-key is refused; a taken key swaps; new keys work, old ones stop, and they survive a restart.
- Escape during a wind-up: three seconds change nothing, Tab is ignored, and the slam lands after resume. A key released while paused does not stick.
- Both heroes beat the guardian from full health. Loss and reset are covered by the self-test.
- With Cael's mesh removed, no old figure or weapon is left behind, and switching back restores Mira.

## Not done

- Nobody has played it by hand, and nothing was listened to. Feel, timing and mix are unjudged.
- No packaged build.

## Known limitations

- Without a hero's mesh, the basic attack does nothing (abilities still work). This predates these pull requests.
- A scripted Cael that backs out of every wind-up never gets back into range. He wins by swinging as he steps out. Worth judging by hand whether that is too hard.
- Dodge pressed on the same frame as a direction goes the previous way.
- The HUD re-resolves the key bindings for every card on every frame. Cheap today, easy to cache.
- Ground abilities and dashes still ignore walls, as intended for this change.
