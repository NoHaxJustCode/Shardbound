# Sound provenance

| Files | Source | Date | Status |
|---|---|---|---|
| every `.ogg` in `music/`; `victory`, `defeat`, `level_up` in `sfx/` | Original work composed and synthesised for this project by Claude (Anthropic), computed note by note from formulas in `tools/audio/`. No existing tune was used as a model. `victory` and `defeat` also carry one low blow made from the recordings below. | 2026-12-28 | Provisional playtest sound |
| every other `.wav` in `sfx/` | Layered for this project by Claude (Anthropic) from real recordings by Kenney (https://kenney.nl), CC0 1.0. The recordings, their pages and the license check are in `tools/audio/recordings/README.md`. The recipes are in `tools/audio/effects.py`. | 2026-12-28 | Provisional playtest sound, in the "heavy" style the owner picked |

No AI audio generators and no sound from any other game went in.

Direction, from the owner: colourful anime fantasy, bright on the surface and heavy underneath. In the music, a rising phrase in a major key carries the brightness. A tolling bell and a borrowed minor chord carry the weight.

To change music, edit `tools/audio/make_audio.py`; to change an effect, edit `tools/audio/effects.py`. Then run `tools/audio/make_audio.py` (it needs numpy and ffmpeg). The same versions of those tools give the same files.

## Music (loops)

| File | Plays | Length |
|---|---|---|
| `town.ogg` | In town | 1:09 |
| `wilds.ogg` | Trial arena and wilderness while nothing is hunting you, and after a fight | 0:53 |
| `combat.ogg` | From the moment an enemy notices you until 2.5 s after it stops, or until the fight is won or lost | 0:56 |
| `boss.ogg` | In the Warden's room | 0:51 |

## Effects

Hits are a deep thump with a quick crack on top and no ringing metal. Files ending in `_0`, `_1`, `_2` are takes of one sound; the game never plays the same take twice in a row.

| File | Plays when |
|---|---|
| `lance_hit`, `sword_hit` | That weapon wounds an enemy |
| `hero_hurt` | You or your partner is hurt |
| `guard`, `block` | A shield goes up, a shield takes a blow |
| `lance_cast`, `cleave_cast`, `rush` | A skill was really used, hit or miss |
| `mark_cast`, `big_mark` | A circle of yours is marked; the big one is for the ultimates |
| `blast`, `big_blast` | That circle goes off |
| `dodge` | A dodge was really used |
| `circle_warning` | Three rising knocks: a circle to leave |
| `ring_warning` | Two falling bells: a ring to enter |
| `slam` | The marked blow lands |
| `small_warning`, `small_slam`, `small_down` | The same for shardlings, quieter, so that a pack does not drown out the guardian |
| `resonance` | A Resonance reaction |
| `enemy_down`, `boss_phase` | A guardian falls, the boss changes phase |
| `victory`, `defeat`, `level_up` | The end of a fight, and a new level |
| `swap`, `gate` | Control passes to the other fighter, travel to another place |

Your partner's casts, dodges, blocks and wounds are 5 dB quieter than yours. Warnings always have their own channel. Nothing in the game depends on hearing: each warning is also drawn and, for the boss, written.
