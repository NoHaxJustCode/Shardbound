# Attack and ability effects (3D, Unreal Niagara)

Status 2026-12-28: designed, source art made, **nothing built in Unreal yet**. Avinash asked for real effects
instead of red and blue circles, then chose 3D and Unreal. Source art and Niagara build notes:
[art-source/vfx](../../art-source/vfx/README.md). Distances are game units (50 = 1 m, proposed).

## Rules

- Beats: wind-up, release, impact, leftover. Damage areas and timing stay as in the prototype rules.
- Warnings are part of the attack (cracking, glowing floor). The glowing edge is exactly the damage boundary and
  fills as the timer runs.
- Mira teal and white, Cael amber and gold, enemies red-orange, hold violet, safe ring green.
- MOVE OUT, HOLDS YOU and SAFE HERE stay as words; the Stronger warnings setting thickens edges.
- Heavy hits pause attacker and target animation about 0.08 s and nudge the camera. The game clock never stops.

## Mira (Lancer)

| Attack | Area | Wind-up and release | Impact and leftover |
| --- | --- | --- | --- |
| Basic | Reach 150 | Quick jab, thin teal streak | Small white spark |
| Q Lance | Line 450 | Spear gathers frost, throws a crystal bolt with ribbon trail and light | Ice burst; frost stays on a brittle target |
| W Shatterfield | Circle 110, 0.35 s | Frost races to the edge | Crystal spikes erupt and crumble; mist |
| E Vault | Dash 220 | Plants the spear, teal afterimages | Dust at both ends; light slash on anyone passed |
| R Starfall | Circle 150, 0.8 s | Star chart on floor, sky dims, comet falls | Flash, shockwave, stone, crater; heaviest shake |

## Cael (Blade)

| Attack | Area | Wind-up and release | Impact and leftover |
| --- | --- | --- | --- |
| Basic | Reach 60 | Short amber arc | Directional sparks |
| Q Cleave | Circle 110 | Full spin, fiery sword trail | Dust and ember ring; hit pause |
| W Guard | Self, 4 s | Gold plates swing into place | Flash when hit, break when spent |
| E Lunge | Dash 240 | Blade forward, cone of streaking light | Cut mark and frost cracks (brittle) |
| R Faultline | Circle 190 around self, 0.5 s | Sword driven down, glowing cracks spread | Slabs heave, lava light, debris; heavy shake |

Shared: an Impact hit on a brittle target shatters the frost with a bright flash. Dodge: afterimage and dust.

## Enemies

| Kind | Warning | Strike |
| --- | --- | --- |
| Slam | Rears back; cracks glow from centre to edge | Rock burst, shockwave, crater |
| Safe ring | Floor outside smoulders; green barrier marks safety | Fire wave sweeps outside |
| Hold | Violet clock runes turn and close | Time ripple, chains of light |
| Burst | Body swells, pulses faster | Explodes into shards |
| Mend | Green motes drawn in | Pulse; motes fly to healed allies |

| Enemy | Attacks (radius) | Flavour |
| --- | --- | --- |
| Stone guardian | Slam 70; miniboss 110 | Stone and moss |
| Warden | P1 slam 100; P2 ring 140, slam 130; P3 slams 140, 140, ring 120 | Cracks brighten per phase |
| Lamplit Sentry | Slams 70, 70, 160 | Lantern flame |
| Forgetful Heartwood | Slams 180, 120 | Roots |
| Banner Sergeant | Slam 90 | Banner gust, dust |
| Silent Archivist | Ring 150, slam 110, ring 130 | Pages and ink |
| Toll Breaker | Slam 120, ring 150 | Timber and chains |
| Doorkeeper | Holds, slams, rings, 120 to 150 | Clockwork, frozen dust |
| Shardling | Swipe 50 | Red claw arcs |
| Spitter | Glob onto 60 circle | Arc shot, sizzling pool |
| Burster | Burst 110 | Orange core |
| Mender | Mend 300 | Green motes |

Spitter, Burster and Mender come from pull request 36, open when this was written. Exact numbers live in
`reference/godot-rules/src/Shardbound.Core` (`Party/Kit.cs`, `Combat/Boss.cs`, `World/Place.cs`).

## Next steps

1. Get an Unreal project and a delivery folder from the Unreal migration work.
2. Import `art-source/vfx` (check OBJ axis and facing), make the six materials in the build notes.
3. Build `NS_Mira_Lance` and `NS_Enemy_Slam` first; show Avinash a short clip before the rest.
