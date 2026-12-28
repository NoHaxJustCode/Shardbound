# Story documents (spoilers)

State as of 2026-12-28, 17:20 UTC. These are text copies of pages ChatGPT cannot open. Where a copy and the code disagree, say so to the owner.

| File | What it is | Status |
| --- | --- | --- |
| [../design/story.md](../design/story.md) | World history, the five lies, chapters, endings | **Approved** by the owner (D033, D034) |
| [pitch.md](pitch.md) | First story pitch | **Approved** 2026-12-28 14:55 UTC: tone, no single villain, three endings, names and cast |
| [script-outline.md](script-outline.md) | Early opening, chapter outline, eight character arcs | **Draft.** Shown to the owner; the parts also in story.md are approved |
| [../design/voices.md](../design/voices.md) | How each person talks; world facts | **Draft**, written by Claude |
| [ten-hour-plan.md](ten-hour-plan.md) | Plan for a game of about 10 hours | **Draft.** The 10-hour length is the owner's wish; the plan and its three choices are unanswered. Paused |
| [first-15-minutes.md](first-15-minutes.md) | Outline of the new opening | **Draft**, no reaction yet. Current priority |
| [first-day.md](first-day.md) | Full acted script of the new opening | **Draft**, no reaction yet |

## Why the opening is being rebuilt

The owner played on 2026-12-28 and found the game boring: walking and interacting gives random text and no attachment. They asked for a fuller map, voiced cutscenes, houses to enter, new animations and real ability effects. Side stories and further chapters are paused; the aim is one great first 15 minutes. The game is also becoming 3D and moving from Godot to Unreal Engine (owner's decision). The Godot game stays as reference.

## Open story questions for the owner

1. Is Wren, a nine-year-old, the right person to lose, or a grown friend? (Claude suggested Wren.)
2. Who can you play as? (Suggested: Mira and Cael for now.)
3. Who can travel with you? (Suggested: Mira or Cael, plus Rovan, Seris and Liora, one at a time.)
4. Should regions change after your choices? (Suggested: yes.)

## Where the written story is in code

`src/Shardbound.Core/Story/`: opening and chapters 1-2 (`PrototypeStory.cs`), chapters 3-6 and three endings (`BrokenStories.cs`, `LastChapters.cs`), merged to main. Three side stories (`SideStory.cs`, `Veyr.cs`) are only on branch `claude/project-thread-x8fk7g`: unit tests passed (177), engine smoke and playthrough were **not** run to the end, so they are not merged.
