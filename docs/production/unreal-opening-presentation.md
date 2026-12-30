# UE-NAR-01b/d/e — Opening presentation and cinematic storyboard

**Status:** Implemented in-engine camera/text prototype source; final cinematic video, voice, polished Blender shots and owner playtest pending. Narration and shot details below are PROPOSED, not confirmed canon. D045 confirms the prologue -> hero choice -> tutorial -> first story area order only. D003 retains eight final selectable protagonists; this preview offers Mira and Cael only.

## Implemented mechanics preview

- Start using the project's opt-in `-OpeningPrototype` path; default sandbox remains unchanged. The presentation adapter owns transient per-controller camera/actor state, not gameplay or narrative flags.
- Four 8-second, gently moving world-camera shots of the current town prototype; readable two-line text captions and letterbox treatment. Enter skips; Escape pauses in existing settings. An explicit prologue-finished event is submitted at end of the fourth caption; no choice is made by playback or skip.
- Explicit 1/2 selection of Mira/Cael. Neutral non-colliding showcase actors reuse the imported skeletal meshes, idle animations and weapons if present. No gameplay actors or party composition changes are created by the presentation. Selection remains accessible and explicit without imported meshes. On exit, restore prior pawn visibility/view and destroy showcase actors.
- In the playable stages, compact contextual objectives read current remapped controls, including the existing attack/interact binding. Trial retry is explicit; no scripted damage, skips or rewards from UI. Complete overlay labels arrival as a story destination placeholder.
- Presentation includes no final video/audio, no final narrator casting, and no story claims about which faction account is true. Wren and the deferred opening draft are not depicted.

## Prologue: draft narrator manifest and shot list

The visible caption text is a reviewable draft, based on the confirmed shared premise in D033/D034 and [story](../design/story.md). Do not add the hidden agreement, who caused the catastrophe, Ilse's fate, or the Unwritten reveal. Voice identity, final phrasing, timing, faction visual motifs and cinematography are not approved. Narrator role is an original fictional voice; do not imitate a real individual. The world-camera shots are a live prototype fallback, not literally the final lore footage.

| Cue ID | Preview timing | Draft captions / proposed VO | Live placeholder shot | Proposed original Blender animatic shot |
|---|---|---|---|---|
| PRO-001 | 0–8 s | Centuries ago, a catastrophe divided the world. What came before is remembered in very different ways. | Raised wide village establishing shot; town roofs and distant terrain | Wide landscape framed by clouds, a distant boundary of light, an isolated gate silhouette; no reveal of the catastrophe's cause |
| PRO-002 | 8–16 s | Five factions carry five accounts of that day. Each has its own story of what was lost. | Gentle elevated street pan | Five abstract book pages with distinct color/shape motifs; separate accounts with no readable hidden timeline or unapproved literal emblems |
| PRO-003 | 16–24 s | Now, gateways that once lay silent are stirring. Questions follow every new opening. | Look toward existing gate, from street level | Close original gate silhouette at dusk; a restrained light flicker and dust; avoid declaring new portal rules |
| PRO-004 | 24–32 s | You inherit one account of the past. What you make of it is your story to discover. | Drift toward an open route through town | Human-scale journey shot; an empty path toward an unnamed horizon; dissolve to hero choice |
| SEL-001 | untimed, explicit choice | Mira — Lancer, longer reach. Cael — Blade, close-range attacks. | Pair of neutral idle showcase actors; name/kit labels, no countdown | Individually composed shots from existing approved hero models, lit consistently; both identities equally legible; no new lore dialogue |

### Art handoff

- Original Blender source, not image-generator output or assets copied from other games. Preserve editable .blend materials and shot camera rigs, documented source provenance, and reproducible exports. Draft gate, world and factions must remain visual-neutral until approved world geography/symbols are final.
- Deliver a timed animatic at 1920x1080, 24/30fps draft, plus shot durations and subtitle cue IDs. Verify UE5.9 Windows playback and packaging before committing an import choice; fallback remains available independent of media. No large binary assets or LFS changes without approval.
- For the hero scene, use existing approved Mira/Cael asset source (no redesign). Both should be readable in silhouette, preserve current weapons and real character proportions, and never show a character as an active party member merely because they appear together in the tableau.

### Voice/audio handoff

- Approve script and original narrator voice before final recording. Use cue ID filenames, line text, locale, optional reference, voice version/license, duration and transcript. 48 kHz 16-bit WAV source per delivery spec.
- Original score/ambience or authorized shared source only; no recognizable music or recordings from reference games. Mix for narration intelligibility. Music should duck under VO and restore on finish/skip/pause without surprise changes. Text-only fallback and captions must survive missing/muted audio.
- No new audio produced in this task. Existing sound and narration systems are not represented as final cinematic assets.

## Verification

Source translation unit `ShardboundOpeningPresentation.cpp` compiled locally with installed UE5.9 MSVC and existing PCH/generated headers, using staged controller and rules headers. No full UHT/link/editor or packaged playback performed here. Integration owner must verify these on actual UE5.9 runtime:

1. Start opt-in with both imported hero assets: each prologue caption remains readable on 1024x768 and 1600x900; camera movement comfortable and not clipping buildings; skip immediately selects the next scene but does not pick a hero.
2. Watch complete prologue and separately skip early. Selection visible either way; leave untouched for 30 seconds and ensure no automatic choice. Confirm Mira and Cael in separate runs; gameplay pawn and camera restored, chosen identity correct, transient previews removed and cannot interact or collide.
3. Temporarily omit one or both imported mesh/animation packages on a separate editor test fixture: chooser remains readable and usable. Do not delete committed/production assets.
4. Pause mid-prologue, resume; elapsed caption time and cam movement stop when paused. Verify settings inputs (1/2) do not select a hero; repeat on selection screen.
5. In trial/other stages test HUD prompts with remapped movement/attack/ability/dodge, retry, and departure. Verify health/cooldowns, warning and choice panels don't overlap; confirm completion is labelled placeholder.
6. Test world exit/restart, failed camera creation fallback if feasible, and default sandbox without opening flag, followed by regression smoke. Actual camera shots, assets and text legibility require visual playtest; static compilation is not runtime verification.

**Open:** final recorded/animated lore video, narrator casting, audio controls for cinematic media, shot art, first story destination, and approval of final narration. These remain separate production work.