# UE-COMBAT-03 / UE-UX-02 — combat input and feedback

Status: staged and source-reviewed 2026-12-29 against d4b52cc83d508e0e184397e9984cf07581c65a6a. Full UE 5.9 runtime certification pending. Scope: fix the same-frame movement/dodge bug documented in [PR53–55 verification](unreal-pr53-55-verification.md), keep fallback basic attacks functional with missing visual assets, and expose readable authoritative cooldowns. No changed canon, save schema, binary assets, approved control defaults or new gameplay tuning beyond provisional assetless recovery.

- Controller reads current remapped digital movement key states before dodging, converts to camera-relative normalized intent, and uses facing when neutral. Previous movement acceleration is no longer the input source.
- Placeholder basic attack uses the same delayed strike and visual cue as animated attacks, with provisional total duration twice the existing kit hit delay. A pending strike prevents overlap. Death/hero selection clear the old actions as before.
- Ability and dodge HUD timers read the actual gameplay deadlines; READY and DOWN remain textual, positive remaining seconds round up (tenths below ten seconds). No independent timer or time advancement in pause.
- Fresh smoke presses Back and Dodge in a single input pass from a stationary spawn, asserts backward displacement and cooldown, and requires the named new check. Previously verified 67-check logs cannot satisfy the now 68-check full gate.

## Evidence

Existing UE 5.9 MSVC response files, generated headers and shared PCH were used to compile Character, PlayerController, CombatIntentTests, HUD, ActionHUDTest and SmokeTest translation units into isolated objects (exit 0 each). This did not run UHT, link or execute the game. HUD helper portable harness passed 35 assertions (format/layout). Python `python -m unittest discover -s unreal/Scripts -p test_verify_smoke.py` on staged scripts passed 14 tests. No new editor runtime claims.

## Acceptance / independent runtime verification

- Build in UE 5.9, run all Shardbound automation (including Combat.DodgeIntent, Combat.FallbackAttackRecovery and HUD.ActionStrip) and fresh full smoke; require all 68 marker checks and zero failures. Repeat at different frame rates. Test reversed direction, remapped keys, diagonal, neutral and paused inputs; prove the actual input path, not merely the helper.
- In both heroes, cast abilities and dodge, verify accurate cooldown, no early readiness, freeze in settings, reset on hero change, readable at 1024x768 and 1600x900. Capture screenshots or video; assess UI fit.
- With missing mesh and/or clips verify timed hit, VFX, no spam and recovery with both kits; restore imported assets and verify normal attacks. Do not modify committed binary assets for this test.
- Guardian balance is a separate Claude-owned workstream (UE-COMBAT-04 proposed): measure Cael dodge/re-entry/punish window and check Mira without changing Character/HUD files. No merged claims until runtime evidence; human playtest still required.

Follow [delivery rules](../technical/unreal-delivery.md) and [gate](unreal-playtest-gates.md). No packaging or owner playtest performed by this branch.
