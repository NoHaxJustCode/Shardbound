# Gear, rarities and enchantments (first version, 2026-12-31)

Asked for by the owner: new gear, weapons and items with enchantments, abilities and unique looks, so that players
want to farm the rarities. **All numbers are provisional.** Rules are in `unreal/Source/Shardbound/ShardboundLoot.h`.

## In play
- Beating the stone guardian drops one piece (30%: two) as a pillar of light in its rarity colour; walk over it.
  25% also a protection rune. The guardian rises again after 15 s.
- Each defeat makes it one level stronger (up to 10): +30% health and +8% damage a level, and better drop chances.
- **I** opens the gear screen (pauses): equip, salvage for shards, inscribe.
- At least Epic is certain within 11 drops.

| Rarity | Level 0 chance | Weapon damage | Enchantments (rolled / room) | Mantle | Charm cooldowns |
|---|---|---|---|---|---|
| Common | 45% | x1.00 | 0 / 1 | none | none |
| Uncommon | 30% | x1.15 | 1 / 2 | +10 health, stops 3% | -5% |
| Rare | 16% | x1.30 | 1 / 2 | +20, 6% | -8% |
| Epic | 7% | x1.50 | 2 / 3 | +35, 10% | -12% |
| Legendary | 1.7% | x1.75 | 2 / 3 | +50, 14% | -17% |
| Mythic | 0.3% | x2.10 | 3 / 4 | +75, 20% | -25% |

Weapon signatures: Uncommon a thorn strike every 3rd hit, Rare a tidal burst every 4th, Epic lightning every 3rd,
Legendary a pillar of sunfire every 4th, Mythic crystal blades on every ability.

Enchantments (stronger on rarer gear): Frostbite, Emberbrand, Stormcall, Fractured Second, Leech, Executioner,
First Cut, Spellweaver, Borrowed Time, Quick Step, Bulwark.

Inscribing (D031): 5 shards, a random new enchantment. The chance is shown (80% Common to 30% Mythic, +20% for 10
more shards). A failure can destroy the weapon (10% to 50%); a protection rune prevents that and is used up.

## Looks
Five new spears, five new swords and a mantle per rarity (shoulders; from Epic also something behind the back),
built by `tools/art3d/gear/make_gear.py` into `art-source/gear`. Original work made in Blender for this project.
A charm circles the hero as motes of its colour, one for each rarity step.

## Saved
`unreal/Saved/SaveGames/ShardboundGear.sav`. The self-tests, the opening preview and `-GearShowcase` neither read
nor write it, and the guardian is unchanged for them.

## Check
`-GearShowcase` (with `-Hero=Mira` or `Cael`) wears each rarity, saves pictures to `Saved/Screenshots`, beats the
guardian, collects the drop and quits; look for `GEAR DONE: 0 failures`.

Verified on Windows, Unreal 5.9: it compiles, imports 181 of 181 assets, the 10 `Shardbound.*` tests, the
self-test, both opening self-tests and both showcases pass. A test writes gear to a save and reads it back.
Keeping gear between two real sessions, the gear
screen's clicks and how a fight with gear feels have not been tested. Pictures: [gear-pictures](gear-pictures/).

## Not yet
No sound of its own, no gear for enemies other than the guardian, one guardian as the only source.
