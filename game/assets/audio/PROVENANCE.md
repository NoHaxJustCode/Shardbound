# Sound provenance

| Files | Source | Date | Status |
|---|---|---|---|
| every `.wav` in `sfx/`, every `.ogg` in `music/` | Original work composed and synthesised for this project by Claude (Anthropic), computed note by note from formulas in `tools/audio/`. No samples, recordings, third-party sounds or AI audio generators went in, and no existing tune was used as a model. | 2026-12-28 | Provisional playtest sound |

Direction, from the owner: colourful anime fantasy, bright on the surface and heavy underneath. In the music, a rising phrase in a major key carries the brightness. A tolling bell and a borrowed minor chord carry the weight.

To change a sound, edit `tools/audio/make_audio.py` and run it again (it needs numpy and ffmpeg). The same versions of those tools give the same files.

## Music (loops)

| File | Plays | Length |
|---|---|---|
| `town.ogg` | In town | 1:09 |
| `wilds.ogg` | Trial arena and wilderness while nothing is hunting you, and after a fight | 0:53 |
| `combat.ogg` | From the moment an enemy notices you until 2.5 s after it stops, or until the fight is won or lost | 0:56 |
| `boss.ogg` | In the Warden's room | 0:51 |

## Effects

| File | Plays when |
|---|---|
| `impact` | An enemy is hurt |
| `hero_hurt` | You or your partner is hurt |
| `lance_cast`, `cleave_cast` | A skill was really used, hit or miss |
| `dodge` | A dodge was really used |
| `circle_warning` | Rising steps: a circle to leave |
| `ring_warning` | Two falling bells: a ring to enter |
| `slam` | The marked blow lands |
| `resonance` | A Resonance reaction |
| `enemy_down`, `boss_phase` | An enemy falls, the boss changes phase |
| `victory`, `defeat`, `level_up` | The end of a fight, and a new level |
| `swap`, `gate` | Control passes to the other fighter, travel to another place |

Your partner's sounds are 5 dB quieter than yours. Warnings always have their own channel. Nothing in the game depends on hearing: each warning is also drawn and, for the boss, written.
