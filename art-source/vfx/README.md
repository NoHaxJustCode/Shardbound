# Effect source art and Niagara build notes

Original art, made only by `make_vfx.py` (seeded, needs numpy and Pillow). Nothing is downloaded or traced.
Design: https://claude.ai/artifact/WaxByxidMbD3nY5c1tWFpv. Not yet imported into Unreal.

## Import

- **Textures** (white with alpha, tinted in Niagara): sRGB off for `T_FX_Noise` and `T_FX_Crack`. `T_FX_Noise` and
  `T_FX_Smoke_4x4` (SubUV 4x4) are tiled or sheeted; clamp all others.
- **Meshes** (OBJ, cm, Z up, mostly 100 cm radius): check axis and facing on the first import. The flat bands
  (`SlashArc`, `SlashRing`, `Wall`) need a two-sided material. Their U runs along the sweep.

## Scale

1 game unit = 2 cm (50 units = 1 m, proposed). A warning radius R in game units is `2R` cm. The danger texture's
rim sits at 0.9375 of its half width, so the decal's half width is `2R / 0.9375` cm. The rim's outer side is the
damage boundary and must not be animated.

## Materials

| Material | Kind | Uses |
| --- | --- | --- |
| M_FX_Sprite | Additive, unlit, particle colour | Glow, Spark, Flare |
| M_FX_Smoke | Translucent, SubUV, soft depth fade | Smoke_4x4 |
| M_FX_Ribbon | Additive, panning Noise | Trail, Slash |
| M_FX_Warning | Deferred decal, emissive; parameter `Progress` 0 to 1 | WarnRim, Crack (show where R <= Progress), Frost, StarChart, ClockRunes |
| M_FX_Ice | Translucent with fresnel rim | Crystal, Shard |
| M_FX_Rock | Lit, emissive seams | Rock1-3, Slab |

## Niagara systems

User parameters on all: `Radius` (cm), `Duration` (s, the game's wind-up), `Tint`. Gameplay code spawns them; the
effect never decides damage.

| System | Emitters |
| --- | --- |
| NS_Mira_Basic | Trail jab, 6 sparks |
| NS_Mira_Lance | Gather (inward glows), Crystal mesh head, ribbon trail, light, hit burst of Shards, brittle frost loop |
| NS_Mira_Shatterfield | Frost decal, ring of Crystal meshes rising at impact, smoke mist |
| NS_Mira_Vault | Ribbon, mesh afterimages, dust at both ends |
| NS_Mira_Starfall | StarChart decal, comet (glow + ribbon), Flare flash, Shockwave, rocks, crater |
| NS_Cael_Basic | SlashArc with Slash material, directional sparks |
| NS_Cael_Cleave | SlashRing spin, embers, dust ring |
| NS_Cael_Guard | Curved gold plates (Wall segments) orbiting, hit flash, shatter on spend |
| NS_Cael_Lunge | Ribbon cone, cut mark on each target |
| NS_Cael_Faultline | Crack decal, Slabs heaving, embers, rock debris, smoke |
| NS_Enemy_Slam | WarnRim + Crack decals, rocks, Shockwave, smoke |
| NS_Enemy_SafeRing | Smouldering floor outside the radius, green Wall barrier, outward fire wave |
| NS_Enemy_Hold | ClockRunes decal turning, violet ripple, light chains |
| NS_Enemy_Burst | Pulsing glow, Shard explosion |
| NS_Enemy_Mend | Motes in, pulse, motes out to each healed ally |

Hit pause pauses animation only (about 0.08 s). Camera shake: light for Q and basic, heavy for R and boss slams.
