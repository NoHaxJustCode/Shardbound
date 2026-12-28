---
name: shardbound-dialogue-systems
description: "Plan and validate Shardbound authored dialogue graphs, origin knowledge, choice conditions and relationship continuity; not unapproved story canon or imported dialogue runtimes."
---

1. Read AGENTS.md, docs/production/decisions.md (D003-D009/D016-D018/D022/D027), docs/design/world-bible.md, docs/design/characters.md, docs/design/partnerships.md, docs/technical/content-contracts.md and docs/production/backlog.md. Check B015/B016 dependencies. Proposed names, histories, thresholds and endings are not final.
2. Design a bounded authored graph with stable node, speaker, text and choice IDs; typed facts, conditions, effects and transitions. Separate UI from authoritative narrative state. Do not introduce an unapproved dialogue engine, arbitrary expression interpreter or generated dialogue.
3. Distinguish inherited beliefs, disputed testimony and corroborated evidence. Track knowledge/disclosure per actor; validate choice conditions again when chosen. Apply successful effects and transitions atomically; prevent duplicate rewards or partial mutations on rejection.
4. Preserve the selected protagonist and at most one partner. Romance is optional; the other seven characters remain independent and can decline, leave or conditionally reunite. Ensure required evidence is obtainable without a particular partner or romance; prefer shared guarded scenes over duplicated trees.
5. Validate references, reachable exits, spoiler guards, solo/replacement routes, choice persistence and both allowed and denied conditions. Plan all 56 directed pairings and eight solo origins as content expands; distinguish fixture checks from authored scenes and manual playthroughs. Report contradictions and ask for decisions rather than invent canon.
