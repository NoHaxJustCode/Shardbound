# Decision register

Last updated: 2027-01-01. Labels: CONFIRMED = directly selected by game owner; PROPOSED = design discussed in planning, subject to owner review; OPEN = not resolved. Do not infer canon from earlier conflicting brainstorms. Latest confirmed rows supersede previous concepts.

| ID | Status | Decision |
|---|---|---|
| D001 | CONFIRMED (2D superseded by D037) | Single-player 2D top-down action RPG targeting Windows PC; original universe, stylized anime art; colorful adventure with darker undertones. |
| D002 | CONFIRMED (controls superseded by D036) | MOBA-inspired skillshots/cooldowns, WASD/mouse control, challenging but fair, both cinematic and humanoid bosses. |
| D003 | CONFIRMED | Eight total selectable established characters; choose one as MC, remaining seven encountered in story. Supersedes the two-protagonist concept and larger recruitable cast. |
| D004 | CONFIRMED | Active party maximum two: MC plus zero or one partner; solo allowed, significantly harder. Supersedes all three-character party designs. |
| D005 | CONFIRMED | Partner AI uses abilities automatically; switch controlled character with short cooldown; character-specific resources. |
| D006 | CONFIRMED | All seven possible partners are romance-eligible; romance optional; replacement and relationship outcomes meaningful, departures can create enemies/vengeful exes, conditional reunion possible. |
| D007 | CONFIRMED | Other characters pursue independent stories and may become allies/enemies. Player decisions may permanently alter worlds/factions. |
| D008 | CONFIRMED | Main story is mystery: MC inherits faction version of history; five leaders know concealed truth and choose lies for motives; piece together five factions' stories, then reach final destination and act to bring peace/save world. |
| D009 | CONFIRMED | Deep relationships with choice, hard sacrifices, secrecy, burden of truth. Partners may leave or become enemies. |
| D010 | CONFIRMED | Open zones connected through gateways/towns; handcrafted story areas and procedural wilderness; full day/night, weather, NPC schedules, dynamic events (long-term). |
| D011 | CONFIRMED | Races with meaningful attributes; rivalry, contested Warfront with varying rarity loot and minibosses. |
| D012 | CONFIRMED | Join existing faction and rank up; participate as adventurer, no army management. |
| D013 | CONFIRMED | Warfront death loses unsecured loot/resources, retains equipment; fixed story regions and scalable Warfront/endgame. |
| D014 | CONFIRMED | Shared party level with individual skill trees, simplified gear slots focused on enchantments, hybrid rarity frequency, enchanting risk and optional protection. |
| D015 | CONFIRMED | Upgradeable guild HQ with recruited NPCs; simple crafting and gear upgrades; useful pets; secret bosses and side quests for unique loot. |
| D016 | CONFIRMED | Visual-novel style expressive dialogues; optional endgame bosses/dungeons; incremental systems alongside continuously playable prototype. |
| D017 | PROPOSED | Shardbound working name; Sundering/Archive and five faction names, leaders, realms, actual history, specific endings. |
| D018 | PROPOSED | Roster: Cael, Mira, Seris, Rovan, Liora, Nyx, Eren, Vesper; origins, kits, racial traits and relationship patterns in characters.md. |
| D019 | PROPOSED | Godot 4 .NET/C#, typed modules, data-driven effects/quests, versioned JSON save; ADR 0001. |
| D020 | PROPOSED | Resonance tag interaction table; three standard abilities (D030)/passive/basic/ultimate initially, short swap cooldown; role-equivalent duo benefits for friendships and romance. |
| D021 | PROPOSED | Five simplified gear slots, six rarity names, inscription capacity, deterministic loot, gear-safe engraving failure (this last part is superseded by D031). |
| D022 | OPEN | Exact real history mechanism and final resolution/ending requirements; faction/character names and identities pending owner review. |
| D023 | OPEN | Whether faction membership can change, exact defection rules/reputation thresholds, final faction territory structure. |
| D024 | OPEN | Final combat ratios, ability count, controls, cooldown, solo balancing, XP and loot rates, drop-on-death fraction and anti-duplication expediting save behavior. |
| D025 | OPEN | Gear ownership when partner leaves/rejoins or becomes enemy, exact enchant fail/protection figures. (2026-12-28: the owner settled the inscription rules, D031; they are implemented with provisional figures, listed in docs/design/combat-and-loot.md.) |
| D026 | OPEN | Exact art production workflow, animation scale/UI direction, music composition workflow, release scope, engine/runtime version. |
| D027 | OPEN | Relationship numeric thresholds and disclosure UI; pair-specific combo/ultimate investment; exact character encounter order; accessible romance arc design. |
| D028 | PROPOSED | Narrow first slice: one opening region, two factions, two or three authored characters (only one active partner), one small Warfront and a boss. Full eight-origin game remains long-term goal. |
| D029 | SUPERSEDED by D037 | (2026-12-27) Godot 4.8 .NET editor with C# on .NET 10. Settles the engine choice in D019 and the version question in D026. |
| D030 | SUPERSEDED by D036 | (2026-12-27) League of Legends style controls: the mouse moves the character and Q, W, E, R are abilities. No WASD movement. Supersedes the WASD part of D002 and the proposed Q/E + R layout. |
| D031 | CONFIRMED (odds provisional) | (2026-12-28, owner) A failed inscription has a chance of destroying the gear. Each inscription displays its own odds. Protection runes and similar items can protect gear, and other modifiers can raise the success chance. Supersedes the prototype rule that gear is never lost; answers the protection-mechanics part of D025. Implemented with provisional figures, listed in docs/design/combat-and-loot.md. |
| D032 | CONFIRMED | (2026-12-28, owner) Art direction: similar in feel to League of Legends but more anime, with original designs only. The playtest art is 3D-modelled in code and rendered to painted sprites; it is provisional, not canon. Answers the art-direction part of D026. |
| D033 | CONFIRMED | (2026-12-28, owner) Story direction, as written in docs/design/story.md: bright on the surface and heavy underneath, no true villain, three endings the player chooses between with the hopeful one hardest to earn. The founders split the world and agreed to tell five different stories. Answers the history and ending parts of D022. |
| D034 | CONFIRMED (for now) | (2026-12-28, owner) Keep the five factions, their leaders and the eight characters by name. Tamsin, the records keeper, and Nyx's birth in the Unwritten are part of the story. Confirms the names in D017 and D018; kits, races and numbers there stay PROPOSED. |
| D035 | PROPOSED | In the first playable build the Lancer kit is Mira and the Blade kit is Cael. Their own kits are still to be made. |
| D036 | CONFIRMED (default keys provisional) | (2026-12-28, owner) WASD moves, the mouse points and interacts, and abilities are on keys the player can remap. Supersedes D030. Provisional defaults: left click basic attack and interact, Q, E, R, F abilities, Space dodge. |
| D037 | CONFIRMED | (2026-12-28, owner) The game is 3D and is built in Unreal Engine. Supersedes "2D" in D001 and the engine choice in D029. See ADR 0003. |
| D038 | CONFIRMED | (2026-12-28, owner) The game should be about 10 hours long. Only gear farming may be grindy. Gear and weapons must change how the character looks. |
| D039 | CONFIRMED | (2026-12-28, owner, after playing) Required: a much fuller map and environment, houses that can be entered, voice-acted cutscenes, new animations, real ability effects instead of coloured circles, and attachment to the people in the story. |
| D040 | CONFIRMED | (2026-12-28, owner) Art is made in Blender, following the look of the owner's reference picture (painted anime, clean outlines, angled three-quarter view, detailed characters, mossy ruins and a stone guardian). No AI image generator. No finished art is approved. The direction of the new Lancer and town-corner render was accepted ("Much better", 19:14 UTC, our reading). |
| D041 | CONFIRMED | (2026-12-28, owner) Interface look is "iOS Liquid Glass" style; the approved screens are the Godot ones. Sound effects use the "Heavy" style: deep, weighty hits. |
| D042 | CONFIRMED | (2026-12-28, owner) Free rein to merge tested, reviewed work. Spending money and signing up to services still need the owner's yes. |
| D043 | PROPOSED | Priority is one great first 15 minutes; side stories and further chapters are paused. New opening in docs/story/first-15-minutes.md (the person lost, Wren, is not approved). |
| D044 | CONFIRMED | (2026-12-28, owner) Third-person view, like Fortnite: the camera sits close behind the hero. Replaces the angled view from above (the camera in D001, D040 and earlier art notes). Built as: over the right shoulder, mouse turns the view, centre crosshair aims, WASD relative to the camera, camera pulls in at walls. Those details are PROPOSED. |

| D045 | CONFIRMED (structure only) | (2026-12-29, owner) Opening order: short narrator-led cinematic with video introducing world background/lore; cinematic choice between the two currently playable heroes; interactive tutorial village teaching mechanics; transition into the first main town/city/story area. Two preview heroes do not reduce the final eight (D003). Supersedes the first-day-first onboarding sequence in D043; its target of a strong first 15 minutes remains proposed. Exact lore/script, narrator, locations, timing, mechanics and Wren's draft remain OPEN. See [opening slice](unreal-opening-slice.md). |
| D046 | CONFIRMED | (2026-12-29, owner) Unreal is the only supported game development platform going forward; update the repository to reflect this. UE 5.9 + Blender workflow, no new Godot features or active Godot build/test paths. Historical reference may be archived with recoverable Git history; preserve original/shared inputs required by Unreal. Repository cleanup assigned UE-REPO-01; exact moves/deletions require dependency audit and verification. |

| D047 | CONFIRMED (art direction and material requirement) | (2027-01-01, owner) Use the stylized 3D anime-fantasy reference as a visual-quality benchmark, with original character/world designs, physically based rendering (PBR) materials and hyperrealistic surface relief via parallax occlusion mapping where appropriate. Retain expressive stylized silhouettes and painted color; use Blender for authored art and UE 5.9 for delivery. The precise shaders, relief values, quality tiers and visual approval are proposed, not final. See [material standard](../design/pbr-materials.md). |
| D048 | CONFIRMED (cinematic frame rate) | (2026-12-30, owner) Improve low-resolution visuals and run cinematics smoothly at 30 fps. Native 1440p preferred with 1080p fallback (proposed production target); no interpolation of the old 12 fps exports. Actual frame pacing and final art remain to be verified. |

## Change process
Record owner confirmation or explicit proposal context. Append a dated note (do not erase important historical rationale), update all affected specs + AGENTS.md if invariant changed, and write an ADR for major architecture changes. Small tuning changes stay in data or balancing notes rather than cluttering this register.
