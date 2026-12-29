# UE-UX-01: combat readiness HUD

Status: source implementation and partial compile verified 2026-12-29; visual/runtime check pending. D041 glass-inspired presentation, D036 remappable controls.

Five action cards reflect the current hero's actual four abilities plus dodge. Keys are read from the live bindings, readiness from gameplay, and text distinguishes READY, RECHARGING and DOWN without depending on colour. Shield amount appears next to health. Cards hide in settings and character selection and scale to available screen width. No duplicate cooldown logic or fabricated timers.

Verification: portable helper check passed with a minimal type shim; actual UE5.9 MSVC existing response/PCH compilation of ShardboundHUD.cpp and ShardboundActionHUDTest.cpp passed in isolation. No full UBT/UHT/link or runtime visual check. Run Automation test Shardbound.HUD.ActionStrip; manually see both heroes, remap dodge, cast each ability, verify recharging/ready transitions, shield, down state, modal hiding and readability at 1024x768 and 1600x900. No gameplay, save or asset changes.

Checked in UE 5.9 at 1024x768 and 1600x900 (2026-12-29). The hint line and the shield value were hard to read on the pale cobbles and now have a dark backing.
