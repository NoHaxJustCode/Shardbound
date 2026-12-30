# Guardian recovery and Cael's way back in (2026-12-29, Unreal 5.9)

**Provisional number, not canon.** Judge it by hand before treating it as settled.

## Problem

Cael reaches 120 past the guardian's body, Mira 300. The guardian starts a new mark as soon as its recovery ends and the hero is within 320, so Mira can hit from where Cael cannot. A Cael who dodged clear of the slam could not get back before the next mark, and one who then waited out each mark never landed a hit.

## Change

`RecoverSeconds` in `ShardboundGuardian.h`: **0.9 to 1.1 s**. Nothing else in the game changes.

## How it was measured

`ShardboundBalanceProbe.cpp` (not in shipping builds) plays full fights through the bound keys, from 5 m, basic attack and dodge only. Run it with `-game -BalanceProbe -Hero=Mira -Reaction=0.25 -benchmark -fps=60` (without a `-Hero=`, the hero choice screen blocks input and 6 fights are reported as failures); it ends with `BALANCE DONE: N failures`. "Reaction" is the delay before answering a mark or a slam.

| Habit | What it does |
| --- | --- |
| careful | dodges clear, never swings while a mark fills, runs back after the slam |
| edge | the same, but steps back to the rim of the mark while it fills |
| greedy | keeps swinging, leaves at 0.7 s |
| tank | never leaves (must lose) |

Seconds to win at 0.25 s reaction. The hero was never hit except as tank.

| | 0.9 s (before) | 1.1 s (after) |
| --- | --- | --- |
| Cael careful | **no hit in 90 s** | 54.5 |
| Cael edge | 54.3 | 54.4 |
| Cael greedy | 45.8 | 49.8 |
| Cael tank | lost at 12.3 | lost at 13.3 |
| Mira careful | 69.8 | 75.2 |
| Mira edge | 69.9 | 75.3 |
| Mira greedy | 70.3 | 75.7 |
| Mira tank | lost at 8.1 | lost at 8.7 |

After the change all eight fights meet expectations at 0.15, 0.25 and 0.4 s reaction. Before it, at 0.4 s, Cael's edge habit also never landed a hit.

Careful Cael's swing usually lands after the next mark has started (21 of 22 hits at 0.25 s), so he has to get out again: possible, not free. The dodge (2 s cooldown) is ready by then (the cycle is 2.3 s).

## Values tried

| Recovery | Careful Cael wins at reaction |
| --- | --- |
| 0.9 | none of 0.15, 0.25, 0.4 |
| 1.0 | 0.15, 0.25 |
| **1.1** | 0.15, 0.25, 0.4 (not 0.5) |
| 1.2, 1.3, 1.5, 1.7 | tried values all win; more of the hits become free |

1.1 is the smallest tried that works at all three.

## Costs and gaps

- Mira's fights take about 8% longer. Her risk is unchanged: the scripted Mira is not hit either way.
- At 0.5 s reaction careful Cael still cannot get back; edge and greedy still win.
- The probe uses no abilities. Lunge in particular should make returning easier.
- One flat, open square, one guardian. No person has played it, so feel and difficulty are unjudged.
- A change to how the dodge picks its direction could move these numbers: rerun the probe after one.

## Verification

Build succeeded; 5 of 5 `Shardbound` automation tests; `-SmokeTest` 67 of 67 twice (guardian beaten, hero 100); 13 Python tests; the balance probe at three reaction speeds with 0 failures.

## Rerun with the dodge change (PR 56)

`d161817` merged locally with `b868a4b`: build succeeded, 7 of 7 automation tests, `-SmokeTest` 68 of 68 twice, 14 Python tests, and 0 probe failures at 0.15, 0.25 and 0.4 s. At 0.25 s the win and loss times equal the table above. Careful Cael still cannot get back at 0.5 s. Still not played by hand.
