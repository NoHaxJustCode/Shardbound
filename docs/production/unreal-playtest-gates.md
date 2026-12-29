# Unreal first-playtest verification gate (UE-QA-01)

Status: proposed QA gate for D043, based on UE 5.9 baseline `fb59ff2`; no gameplay or canon changes. The old Godot sprint plan remains historical.

## Why

The engine smoke actor skips asset-dependent steps if imported assets are absent. Its final zero-failures line alone does not prove the town, guardian, hero animations, abilities or sounds were tested. The full-playtest gate requires the 64 named baseline checks, zero failures, and exactly one UE 5.9 completion.

## Run

1. Build and import with `unreal/Play.cmd` on the editor machine, then close the game.
2. Use a fresh log filename for each run (do not reuse a previous pass). Run the editor with `<uproject> -game -windowed -SmokeTest -log=smoke-full.log` and wait for exit without touching input.
3. From the repo root:
   ```powershell
   python unreal/Scripts/verify_smoke.py unreal/Saved/Logs/smoke-full.log
   python -m unittest discover -s unreal/Scripts -p test_verify_smoke.py
   ```
4. Record commit, log filename, run time, exit status, coverage and any failures. Do not commit logs, screenshots containing private information or generated assets. A partial/missing log is a failed full gate, not a product failure diagnosis.
5. Update the required check names in the verifier and tests whenever the smoke contract intentionally changes. New unique passing checks are allowed; duplicate markers or appended runs are not.

## Human playtest (not replaced by automation)

- Both heroes: choose, move around the house, enter/exit, aim, dodge and use all four skills; verify readable controls and recovery.
- Guardian: recognize danger without reading docs; dodge and avoid damage, attack until defeated using real inputs, deliberately lose, then restart. The automated victory currently directly reduces guardian health; it is not proof of a fair full fight.
- Check ability visual/damage alignment while moving and turning, telegraph accuracy, input/animation responsiveness, collision and camera in tight places.
- Check sound readability and volume, shake-off setting, performance and comfort. Audio log calls do not prove audibility.
- Capture findings with hero, action, expected/observed result and reproduction steps. Do not mark D043 accepted until the owner has played the actual first 15 minutes.

## Next dispatch candidates

- UE-UX-01: HUD action strip reflects live key remaps and readiness, no fabricated timers; both heroes, dodge, settings and death state; visual review at narrow and wide sizes.
- UE-COMBAT-01: Mira Q projectile damage must follow its visible launch path after the hero turns or moves. Regression: hit along original path, miss off-path, enforce intended range. Keep tuning provisional.
- UE-COMBAT-02: decide and test height and obstacle rules for melee/projectiles/area attacks; avoid unapproved gameplay changes.
- UE-QA-02: full win through real input without direct health mutation; record time-to-kill, damage taken and ability use. Review settings pause behavior separately.

These are proposed task IDs for the Unreal migration, not claims of completion or changes to approved design.

## Baseline evidence (2026-12-29)

The verifier was run against the existing smoke.log ending at 02:42:31 UTC: 64/64 required checks, zero reported failures. This is Claude's existing run, not a new editor run. The verifier's 13 Python unit tests passed locally. The independent reviewer found a split-session log edge case; it was fixed and covered by two additional tests. Human playtest and packaged build remain pending.

## UE-QA-02 and UE-CONTROLS-01 (staged 2026-12-29)

The smoke victory now starts from full health and uses attack, ability, movement and dodge inputs until victory/death/timeout rather than forcing guardian health to zero. Position and facing are initialized by the fixture; the harness aims via control rotation during the encounter. This is an integration test, not a replacement for a human playtest. Loss still uses a low-health fixture for deterministic reset coverage. Three new required checks cover pausing, freezing actor positions/health, and resuming; the full verifier now requires 67 checks. The historical 64-check log is deliberately insufficient for this version.

The new C++ has not been compiled or exercised: the isolated UnrealBuildTool attempt was denied access to its AppData configuration path before compilation. Run the build, the Unreal automation tests, a fresh full smoke log, and the manual checks before accepting. Prototype tuning is unchanged; a full win must be demonstrated, not assumed.

Controls: reserved menu keys and invalid inputs are rejected; malformed saved overrides are normalized without duplicate bindings. Existing saved valid assignments retain the same config schema. The controller, key binding and control-test translation units and the corrected smoke-test translation unit each compiled to isolated objects with existing UE 5.9 generated headers/PCH. Independent source review passed. The 13 updated Python verifier tests passed, and the old 64/67 log was correctly rejected. This is not a linked build or a fresh runtime test.

## Fixes from the first full run (2026-12-29, UE 5.9)

- The real-input fight pressed Dodge in the same frame as Back, so the hero dodged toward the guardian and lost (hero 0, guardian 106). The test now dodges only once Back has been held. Three runs: 67/67, won with the hero at 100.
- With settings pausing the world, the music kept playing but 1/2 did not change its volume until resume. The music now ticks while paused, with its fades and timers held.
