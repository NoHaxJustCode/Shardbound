# Verification loops, evidence and release gates

This is an execution protocol and planned checks, not an executed test report. Companion roles are read-only under the current [agent workflow](../agent-workflow.md). See [technical testing](../../../technical/testing.md), [delivery plan](../sprint-plan.md), and [task dispatch template](dispatch-template.md).

## Loop A — before coding (coordinator and advisory review)
- Record task/package ID, epic, main/base SHA, approved decision references, input artifacts, write boundary, expected output and acceptance criteria. Check prior gate, dependency evidence, actual environment and branch cleanliness.
- Define cases before implementation: positive, negative and boundary; expected state/observable output; reproducible fixture/seed; appropriate domain/engine/manual level. For balance, define sample size, eligibility/expected weights and tolerance before sampling. For content, include invalid references and unreachable quest conditions. If a test cannot be run, identify alternative evidence and which criterion stays blocked.
- QA reads criteria without editing; narrative/balance advise only for relevant contracts. Coordinator clarifies owner decisions and then authorizes one writer. Do not assume tool access or unattended approvals.

## Loop B — implement, observe and repair
- Sole writer creates minimal code/content increment, adds focused test(s); for bug fixes capture failing regression first where feasible; run smallest relevant check -> repair -> rerun -> broader existing suite. Verify negative and boundary behavior (reject-without-mutation, idempotency, state invariants, reload, time/cooldown, proc caps when relevant).
- Test command must be actual project command introduced/verified by B001, not guessed. On failure save expected/actual, stderr, seed, reproduction and changed state. Reproduce with smallest case, fix cause, rerun targeted and related tests. If repeated failure or unknown canon/tool/runtime blocks success, mark blocked and send owner question instead of bypassing. A false positive or stale green is a defect.
- Engine affordances: boot actual scene, check user-visible controls/telegraphs against simulation, check actual Windows export only on supported environment; capture evidence. Unit tests alone do not prove Godot collision/render/input. If engine missing, mark engine/manual NOT RUN and don't pass mandatory runtime gate.
- In variants that affect save state, test both before/after transition, crash/corrupt backup, migration or explicitly approved prototype reset policy; compare unique item ownership and MC/partner/controller consistency. No silent user-save reset.
- Content and original art/audio: check ID/ref/provenance manifest, validate dialogue graph and per-actor knowledge, review optional alternate paths; manually verify cues and actual original/licensed asset usage. No asset rights inferred from placeholder origin.

## Loop C — independent review, then repair
1. Writer ends writes and gives coordinator patch/diff, prior/current commits, commands/exits, fixture results, screenshots/log snippets and limitations. Coordinator verifies diff against scope and assigns read-only specialist(es). Reviewers cannot run tests or alter files just because task calls for review; coordinator supplies evidence and performs authorized commands.
2. QA maps all acceptance criteria to evidence; narrative verifies chronology, origin beliefs, per-actor truth, optional romance/solo alternate paths and canonical status; balance verifies expected-vs-observed where relevant, no mandatory pairing, solo harder but viable, capacity and proc boundaries. Reviewers identify P0–P3 findings with criterion, case, impact and minimal repro/correction.
3. Coordinator triages. Return fix to designated sole writer only after review ends. Rerun targeted failed case, prior green related cases and appropriate smoke. Repeat fresh reviewer check on changed areas. A new commit invalidates earlier evidence for affected checks; carry unaffected evidence only with explicit rationale.
4. Coordinator validates the final integrated commit once, resolves branch conflicts by reviewing both changes; no force push. PR with repository template, actual tests, scope/non-goals, screenshots/log summary and limitations. Merge only after owner authorization. No fabricated test counts or claim that reviewing a plan == running game.

## Loop D — sprint integration and acceptance
- Run complete available automated suite on integrated candidate; content/graph/seed validation and save migration checks if affected; scenario smoke on supported platform. Record exact candidate SHA, build version, environment/hardware, commands and exits, test counts and seed/fixture identifiers.
- Demonstrate sprint outcome with player-visible steps described by that sprint's gate. Verify all parent cards/packages complete and dependency evidence, no new P0/P1; review known lower severity limitations, unfinished content clearly labeled. If gate fails, block next sprint, triage/re-scope, fix/retest. Owner accepts/rejects explicitly and gate evidence is stored.
- For release, repeat build/export and fresh Windows smoke with hash, migration and corrupt recovery, measured performance against target, all approved narrative outcomes and rights audits. Publish only with separate owner authorization.

## Severity and evidence standards

| Severity | Examples | Action |
|---|---|---|
| P0 | Data loss/corruption, hard crash preventing start, critical security/rights issue | Stop, fix, retest; no merge/gate |
| P1 | Required progression softlock, invalid partner/duplicate item, unavoidable boss, false success on mandatory test | Fix before affected gate; no hidden waiver |
| P2 | Nonblocking usability, minor balance/optional content defect | Triage, owner-approved deferral with ticket and impact |
| P3 | Polish, cosmetic and documentation improvement | Backlog or fix if within scope |

Result codes: PASS (observed expected behavior), FAIL (observed deviation), BLOCKED (known prerequisite prevents check), NOT_RUN (not executed), NOT_AVAILABLE (content/tool not built/present). NOT_RUN/NOT_AVAILABLE/blocked are never PASS. For mandatory acceptance criteria only PASS satisfies the gate; nonblocking deferred scope needs an explicit owner decision with revised criteria and rationale. Do not downgrade data loss, required softlock, or serious security/rights problems to deferrals.

## Evidence record (copy into issue/PR or coordinator's verification artifact)

```text
Task/package ID: Sxx-yy[.n] / Bxxx
Base SHA, candidate SHA, branch:
Writer, read-only reviewer(s), review date:
Environment: editor/SDK versions, OS, hardware if performance,
             fixture/seed/save schema, build/artifact hash if applicable
Criterion ID or verbatim acceptance:
Case ID, layer (data/domain/engine/manual/balance/rights):
Setup / exact command or play steps:
Expected:
Actual incl. test counts / exit code / log or screenshot ref:
Result: PASS | FAIL | BLOCKED | NOT_RUN | NOT_AVAILABLE
Finding severity and repro:
Fix commit / rerun result:
Remaining limitation / owner decision / follow-up:
```

Store a link/reference to evidence in manifest for done cards and gates, not huge logs, secrets or personal data. Evidence links should point to a PR/check or a committed small report accessible to the maintainer. For public repositories, omit private identifiers and credentials. Keep actual results separate from templates.

## Coverage matrix and meaningful gates

| Dimension | Required final coverage | Slice coverage target |
|---|---|---|
| Identities | 8 selectable origin data and starts; 8 solo paths | 8 valid identity records by S05, 2 origin-specific playable prologues |
| Directed relationship | 8×7=56 ordered MC/partner; eligibility, join/exit, swap, romance optional, reunion | 56 data/domain fixtures as available, current authored pair/branch smoke only |
| Mechanical | 28 unordered duos + 8 solo builds; representative actual fights and all modeled configurations | Current implemented kits and available pair(s) only |
| Mystery | 5 distinct faction accounts + evidence, every origin and required solo route, approved ending reachability | 2 origins, one contradiction and disclosure/withhold branch, no full campaign claim |
| Loot/save | item uniqueness, gear secured-state preservation, repeated bank/death/reload, recovery and migrations | Scriptable/domain cases + one full expedition |
| Procgen/world | versioned seeds, reachable POIs, schedules/conflicts, stable saves | Seed corpus + one zone, two factions and sample dynamic event |
| Performance | Actual Windows hardware, build hash, measured frame time vs 16.7ms/60fps target | Measured representative slice if runtime exists |
| Release | Rights, accessibility, supported Windows build and actual playtest | Original/authorized placeholders with provenance |

At M8, report **data validation, domain behavior, engine integration and manually authored route coverage separately**. Passing 56 pair fixtures is not proof that 56 unique campaigns or romances were authored or played. Include actual numerators/denominators and list untested routes, not just a green percentage. QA reviews one sample scenario independently using coordinator's evidence; owner decides acceptable additional manual coverage before release.
