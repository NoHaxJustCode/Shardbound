# UE-COMBAT-01 / UE-COMBAT-02: direct attack accuracy

Status: source implementation and partial compile verified 2026-12-29; full build / runtime pending. Depends on original Unreal prototype (D037, D036); tuning remains provisional (D024).

- Mira's Lance locks origin and direction at release. The projectile sweeps the traveled interval against world static/dynamic and pawn collision until first impact or maximum range. VFX shares that path; changing facing after launch cannot redirect it. Death or hero switch cancels active Lance.
- Direct Strike (including melee/cleave) now respects target vertical capsule extent and solid-world obstruction. Delayed ground area and dash Blast rules remain unchanged until their intended obstacle and height behavior is settled. No new numeric balance tuning.
- Missing hero mesh clears the old hero's visual, weapon and animation references; the selected kit uses a placeholder rather than a mismatched mesh. Hero replacement clears dodge cooldown consistently.

Verification: existing Unreal 5.9 MSVC response/PCH and generated headers were used to compile Character.cpp and LancePathTests.cpp into isolated objects successfully; independent static review completed. Full UBT failed before C++ compilation due to denied per-user AppData configuration. UHT, link, full Automation execution, and runtime collision tests remain pending. Run Automation test Shardbound.Combat.LancePath and a fresh smoke run. Manually cast Lance then turn or move after release; target on original path hits once; lateral / beyond-range targets miss; wall blocks; verify both heroes' melee against walls and vertical targets. Verify hero selection with missing imports and clean reset. No binaries or assets changed.
