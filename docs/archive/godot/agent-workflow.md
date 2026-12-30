# Shardbound agent and skill usage (proposal)

> **Historical (2026-12-28).** This plan is for the 2D Godot prototype, which is now reference only (D037). Current state and next steps: [HANDOFF.md](../../HANDOFF.md).

This is a project-local workflow proposal, not an approved design change. Current card and gate status is in [plan.json](sprints/plan.json); ongoing handoffs, owners and blockers are in the [delivery control room (issue #4)](https://github.com/NoHaxJustCode/Shardbound/issues/4). Read AGENTS.md, docs/production/decisions.md and docs/production/backlog.md first. Use the [sprint delivery plan](sprint-plan.md) and take only the unit that plan.json and the owner make ready.

## Invoke from the repository

- Codex: start a supported Codex CLI, IDE extension or repository-scoped Codex coding session at the actual repo root. Project skills are under .agents/skills/<name>/SKILL.md; use $shardbound-godot-csharp or the /skills picker in CLI/IDE (other clients may use a skill picker). Ask by exact custom agent name, e.g. "Use shardbound-qa to review planned B001 acceptance criteria, read-only." Roles are standalone TOML in .codex/agents/. Discovery depends on client version and project configuration/trust; if unavailable, explicitly read the appropriate file or use a separate session.
- Claude Code: start Claude Code at the actual repo root. Project skills are under .claude/skills/<name>/SKILL.md; invoke /shardbound-godot-csharp or ask Claude to use it. Select a named agent from the @ picker or request "Use shardbound-narrative to review this design, read-only." Roles are Markdown in .claude/agents/. Check that AGENTS.md loads; if not (version/settings/other instructions), explicitly ask Claude to read it. No settings or trust changes are part of this proposal.
- Ordinary ChatGPT or Claude desktop/chat conversations do not automatically discover arbitrary local repository files just because these paths exist. Use a supported repository-aware coding session or explicitly supply the files and relevant repository context.

Parallel work follows [ADR 0002](../../adr/0002-parallel-agent-work.md), which takes precedence over the single-writer wording below.

## Five paired skills

| Skill | Focus |
|---|---|
| shardbound-godot-csharp | B001 toolchain and C# adapter boundaries |
| shardbound-dialogue-systems | Authored graphs, per-actor truth and relationships |
| shardbound-rpg-progression | Shared XP, individual builds, loot and balance |
| shardbound-save-systems | Versioned snapshots, ownership and safe recovery |
| shardbound-2d-movement | Top-down movement, aiming, collision and control |

Keep .agents/skills/ as the canonical editing location. Copy each edited SKILL.md verbatim to the same-named folder in .claude/skills/; compare SHA-256/bytes before review. Both are real files (no symlinks), with only portable name/description YAML plus Markdown. No scripts, hooks or required dependencies. Paths in instructions are repository-relative. Skills inform authorized work; they do not grant permissions or start backlog tasks.

## Roles and permission boundaries

Use one designated sole implementer, then stop writes for independent review in a fresh read-only session. The existing shardbound-gameplay role may implement only if designated sole writer; shardbound-narrative, shardbound-qa and shardbound-balance advise read-only. General implementer/reviewer definitions and concurrency configuration are not in this patch. The coordinator supplies scoped criteria, diff and test logs. No parallel writers, nested delegation, new canon, or commit/push/merge without owner authorization.

Claude Code's advisory role tool lists permit Read, Grep and Glob, not Bash or file edits. The coordinator must supply diffs/logs and run authorized tests; gameplay also has ordinary edit/write/Bash tools, limited by session policy. Codex role text alone does not enforce a read-only sandbox; select an appropriate existing read-only parent session for enforced review. Do not override permissions. In either client, if invocation is unavailable, manually read the role/skill in a suitable session without assuming its tool restrictions transfer.

## Sprint dispatch

The [sprint plan](sprint-plan.md) preserves one sole writer and read-only reviewers. Use the [dispatch template](sprints/dispatch-template.md) and [verification loops](sprints/verification.md); only dispatch ready units with dependencies and owner decisions resolved. Large parent cards are rollups and their ordered work packages are the assignable units. Parallel read-only advice is permitted; no parallel implementation or nested delegation. The coordinator executes authorized checks, records evidence and explicitly seeks owner gate acceptance before the next sprint.

## Validation and limits

Before applying, review the combined patch. After applying in the actual checkout, check paths, YAML and TOML syntax, matching role prompts/skill bytes and diff. In each installed client confirm discovery, invoke one skill with a read-only B001 planning request, ask one advisory agent to review it, and confirm no writes. Do not launch implementation. Record client versions and any discovery, trust or permission limitations. Build and engine smoke commands are in the README. 56-pair gameplay checks and save/load are plans, not executed evidence.

## References

- [Agent Skills specification](https://agentskills.io/specification); [Codex skills](https://developers.openai.com/codex/skills) and [subagents](https://developers.openai.com/codex/multi-agent).
- [Claude Code skills](https://code.claude.com/docs/en/skills), [subagents](https://code.claude.com/docs/en/sub-agents), [project instructions](https://code.claude.com/docs/en/memory).
- [Godot C# basics](https://docs.godotengine.org/en/stable/tutorials/scripting/c_sharp/c_sharp_basics.html) and [2D movement](https://docs.godotengine.org/en/stable/tutorials/2d/2d_movement.html); switch to actual verified version during B001.
- Community [Awesome GameDev Agent Skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills): shortlisted godot-csharp (toolchain), dialogue-systems (graph validation), rpg (progression), save-systems (snapshots), godot-2d-movement (top-down). These are topic references only; reject unconfirmed version baselines, external tunings, unapproved runtimes and bundled scripts. Local workflows are original, not installed or copied from the pack.
