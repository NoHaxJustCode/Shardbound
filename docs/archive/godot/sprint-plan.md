# Shardbound delivery plan

> **Historical (2026-12-28).** This plan is for the 2D Godot prototype, which is now reference only (D037). Current state and next steps: [HANDOFF.md](../../HANDOFF.md).

**Planning baseline:** 2026-12-27, main at `7404d1b8f5480bc6c67ad761bf6dc9b47db84413` when planning began. Current status lives in [plan.json](sprints/plan.json) and the generated sprint cards; handoffs and blockers are logged in the [delivery control room (issue #4)](https://github.com/NoHaxJustCode/Shardbound/issues/4). This is a proposed delivery plan, not evidence that any implementation, tests, CI, client invocation, or game build exists. The already merged project-role and skill workflow is preserved. Read [AGENTS.md](../../../AGENTS.md), [decision register](../../production/decisions.md), [roadmap](roadmap.md), [backlog](backlog.md), and [agent workflow](agent-workflow.md) before dispatch.

## Objective and release scope

Build a continuously runnable game in increments. S00–S07 target the one-Realm, two-faction, two/three available character **vertical slice** with at most one active partner. The full vision then expands toward eight selectable MCs, seven eligible potential partners per origin, five competing factions and the full truth/ending campaign. The slice is not a commercial release. No new canon, version pin, numerical balance or ending is approved merely by this plan.

Sixteen proposed sprint slots, nominal two-week timeboxes (calendar planning only), with 106 parent task cards; 57 in the initial slice including split rollups, and 49 in expansion. 19 large cards are explicitly broken into 40 smaller independently claimable work packages, for **127 dispatchable units** total. A parent with packages is a rollup, not a single giant implementation session. S08–S15 are release-train planning slots: several may require multiple real sprints, especially character/region/content authoring. Re-estimate after S00 and S01; freeze S08+ until the owner accepts the slice. The earlier 12–16+ week estimate for a technical prototype is aspirational, not a commitment. Do not fit work to a deadline by skipping verification.

## Sprint map

| Sprint | Milestone | Outcome | Parent cards | Dispatchable units |
|---|---|---|---:|---:|
| [S00](sprints/S00.md) | M0 | Foundation and verification harness | 5 | 5 |
| [S01](sprints/S01.md) | M1 | Solo combat sandbox | 6 | 6 |
| [S02](sprints/S02.md) | M2 | Duo, switching and Resonance | 6 | 6 |
| [S03](sprints/S03.md) | M3 | Buildcraft, loot and enchanting | 8 | 8 |
| [S04](sprints/S04.md) | M4 | Persistence, travel and Warfront risk | 8 | 8 |
| [S05](sprints/S05.md) | M5 | Mystery, dialogue and partner consequences | 9 | 9 |
| [S06](sprints/S06.md) | M6 | Factions, living events and guild | 7 | 7 |
| [S07](sprints/S07.md) | M7 | Polished vertical slice and go/no-go | 8 | 11 |
| [S08](sprints/S08.md) | M8 | Campaign preproduction and scalable content | 5 | 5 |
| [S09](sprints/S09.md) | M8 | Eight complete playable character kits | 9 | 10 |
| [S10](sprints/S10.md) | M8 | Prologues, opening Realm and first two faction accounts | 5 | 7 |
| [S11](sprints/S11.md) | M8 | Veyr and Ossara: contested chapters | 5 | 7 |
| [S12](sprints/S12.md) | M8 | Nerathis, Freebound and the last account | 5 | 8 |
| [S13](sprints/S13.md) | M8 | Character relationships and independent arcs | 10 | 11 |
| [S14](sprints/S14.md) | M8 | Final mystery, Unwritten and postgame | 5 | 10 |
| [S15](sprints/S15.md) | M8 | Release candidate stabilization | 5 | 9 |

## Schedule and prioritization

- **NOW:** read the current card and gate statuses in [plan.json](sprints/plan.json); the open blockers are listed there and in the [delivery control room (issue #4)](https://github.com/NoHaxJustCode/Shardbound/issues/4). Do not assume a runtime is installed; no installation or permission changes merely because a task lists setup.
- **NEXT:** S00–S02 prove input, combat, two-character maximum, solo viability and Resonance before deeper loot/narrative. S03–S04 prove loot, persistence and extract/secure risk. S05–S07 prove narrative choices, two rival factions and a complete playable slice.
- **LATER:** S08 owner reviews the slice and approves actual canon/production scope, then S09–S15 expand roster, chapters, all faction evidence, independent relationships, finale, optional endgame and release candidate. Critical required story stays completable alone; an incomplete route is explicitly recorded, not counted as covered.
- B001–B021 remain the original epics in [backlog.md](backlog.md). Each sprint card has an epic link by ID; the machine-readable manifest is [plan.json](sprints/plan.json), the source of truth for task IDs/dependencies/writer/reviewer/status/packages. Generated S00–S15 pages are for reading. The current [roadmap](roadmap.md) is the milestone view.

## Capacity and operating model

Sizes: S = narrow change or review (roughly one focused session); M = one coherent change with tests (possibly several sessions); L = **rollup only**: dispatch its explicit numbered packages in order; split further if needed rather than batching changes into a mega-PR. These are qualitative effort labels, not promises of hours per agent. Reserve about 30% of real sprint capacity for verification, fixes, integration and owner decisions; replan based on actual throughput. Slice sprints are sequential gates even when a later card's explicit module dependency is already satisfied. No dependency grants permission.

Preserve the [existing roles](agent-workflow.md):

| Role in manifest | Assignment |
|---|---|
| coordinator | Project manager / general implementation session, **sole writer only when designated**; owns scheduling, integration, owner questions, test execution and evidence. Not a new custom agent. |
| gameplay | Existing `shardbound-gameplay`, **sole writer only when explicitly designated**; gameplay/engine implementation. |
| qa | Existing `shardbound-qa`; read-only validation and regression reviewer. |
| narrative | Existing `shardbound-narrative`; read-only continuity and story reviewer. |
| balance | Existing `shardbound-balance`; read-only numerical and gameplay fairness reviewer. |

Parallelism is **parallel read-only preparation/review, not parallel writers**. While gameplay writes S01-03, the coordinator may send a fresh narrative reviewer a *read-only* upcoming lore contract or a balance reviewer provisional fixtures, and QA may independently inspect passed-in logs/diff. They return findings to the designated writer; advisory roles never modify files/run write-capable operations. One writer at a time across this checkout/repo as specified by the merged workflow, even across disjoint modules. Do not change role permissions, spin nested delegation, or start implementation without authorization. If later the owner authorizes parallel implementation, first document a new ADR explicitly governing isolated worktrees, disjoint file ownership, interface freeze, integration order and merge conflicts; it is not enabled here.

Parallel work now follows [ADR 0002](../../adr/0002-parallel-agent-work.md), which takes precedence over the single-writer wording above.

## Readiness, status and dependencies

1. Coordinator chooses the earliest sprint whose prior sprint gates are accepted. A card is READY only when **all** listed dependencies are DONE, all prior sprint gates are accepted, relevant OPEN decisions have owner resolution or a clearly approved temporary fixture, a writer is designated, and expected verification is runnable or explicitly scoped. Do not treat stale planned status as permission.
2. Dispatch one card/package with its refs, write boundaries, exact prerequisite commits and acceptance/verification. Parent rollups cannot be dispatched: packages are the units, first package inherits parent deps, later packages depend on preceding package; mark parent DONE only after packages plus parent acceptance check. For oversized M/S, coordinator can split with explicit dependency and tests recorded in manifest; don't start blocked work.
3. State per card/package: `not_started`, `in_progress`, `blocked`, `in_review`, `done`. Current status is whatever plan.json records. Store evidence reference in manifest when DONE; do not edit generated pages directly. Sprint gate status is `not_started`, `blocked`, `in_review` or `done`; owner acceptance and evidence required to mark done. Actual implementation statuses are advanced by the coordinator, not speculative agents.
4. On blockers, stop, provide exact error/owner question, scope alternative and dependency impacted. Do not convert OPEN into final canon. A decision packet can be complete while a feature remains blocked. If main changed, update the task baseline and re-review rather than overwriting another change.
5. Complete implementation and verification on isolated branch; stop writes for fresh independent read-only review; coordinator runs authorized tests and integration smoke; repair findings until criteria pass, then PR/merge only with owner authorization. Never merge an incomplete design or feature pretending to be done.

## Daily dispatch and sprint rituals

- **Planning:** inspect current main, actual build toolchain, prior gate report, review unresolved decisions, choose 1–3 sequential small cards for first block. Reserve reviewer and capacity. Assign only ready units, not all future cards.
- **Daily loop:** one writer proposes minimal patch, adds tests, executes targeted checks, sends evidence. Reviewer(s) read independently; coordinator fixes or reassigns only after writer stops. Record blocked status and next step.
- **Mid-sprint demo:** boot current playable build, show incremental player experience and evidence, update risks/forecast. Drop optional work before compromising a gate.
- **Sprint close:** run regression suite on actual integrated commit, demonstrate outcome and all acceptance criteria, owner chooses accept/replan. Unrun/failed mandatory checks remain blocked; no spurious green. Review completed vs planned, defects and test debt, estimate actual velocity and next sprint. Gate applies to completed gameplay only; incomplete characters explicitly placeholders.
- **Release:** publish/store/visibility changes are separate authorization. Work here is planning; no issues, builds, game code or workflows are automatically created by the manifest.

## Verification and agent prompts

Use [verification loops and evidence](sprints/verification.md) and [task dispatch template](sprints/dispatch-template.md) for every unit. After changing manifest, run `python tools/sprint_plan.py --render` and `python tools/sprint_plan.py --check` from repo root (standard library only). Renderer deterministically produces the sprint Markdown views; check also validates the task graph, packages, all 21 backlog epic mappings and state consistency. Run `python -m unittest discover -s tools -p 'test_sprint_plan.py'` to regress the validator itself. This checks plan structure, **not** gameplay or client discovery.

First suggested dispatch: S00-01. Ask the coordinator to inspect the actual available editor/SDK/export support and prepare the compatibility ADR/owner decision; ask QA for fresh read-only review of that report. Only once accepted assign S00-02 to one gameplay writer.

## Planning validation at initial check-in

Historical record of the planning check-in, not current status.

Local Python 3.12: manifest graph and all 21 epic mappings validated; all 16 generated sprint pages matched; 11 planning validator regression tests passed, including rejection of missing dependencies, a cycle, duplicate IDs, future dependencies, incomplete gates, missing evidence, unauthorized reviewer-as-writer, invalid package ordering and premature start. A deliberately stale generated page was rejected then restored and rechecked. Local Markdown links in changed/new planning documents were checked. No Godot/gameplay/client-discovery or CI runs were performed; all implementation statuses remain not_started.
