# Task dispatch template — coordinator handoff

Copy the following with actual values before assigning a task or package. Use the [plan manifest](plan.json), [delivery plan](../sprint-plan.md) and [verification protocol](verification.md). Roles are defined in the existing [agent workflow](../agent-workflow.md); do not modify permissions or dispatch parallel writers.

```text
TASK: [Sxx-yy or Sxx-yy.n] / [Bxxx], sprint [Sxx]
SOURCE: exact current main SHA / isolated branch / relevant specs and decisions
DEPENDENCIES: list completed IDs and evidence links; preceding gate accepted
PLAYER OUTCOME: [one specific outcome]
DESIGNATED SOLE WRITER: [coordinator/general session or shardbound-gameplay]
ADVISORY REVIEWERS: [shardbound-qa, shardbound-narrative, shardbound-balance as applicable]
WRITE BOUNDARY: [modules, proposed paths, tests, docs allowed — inspect actual repo first]
READ-ONLY REFS: [AGENTS.md, skill(s), specs, ADRs, prior evidence]
SCOPE: [manifest card/package scope]
NON-GOALS: [explicitly avoid adjacent features, extra canon, settings, unrelated files]
OPEN DECISIONS: [IDs, owner approval or approved temporary fixture; block if unresolved]
ACCEPTANCE: [verbatim acceptance and package outcome]
CHECKS: [manifest verification; commands/fixtures + manual steps as available]
OUTPUT: minimal diff, focused tests, evidence record, known limitations, status proposal
STOP CONDITIONS: missing dependency/runtime/approval, conflict, failed mandatory gate, scope creep
```

## Suggested prompts

**Writer (one authorized session):**

> Read AGENTS.md, docs/production/agent-workflow.md, docs/production/sprint-plan.md, the decision register, the exact card and applicable skill/spec. You are the designated sole writer for [ID] only. Verify dependencies and baseline first. Propose a focused patch, tests and evidence; perform only authorized checks. Stop if blocked. Do not install, push, merge, delegate or edit unrelated files without authorization. After implementation and local verification, stop writes for independent review.

**Read-only reviewer (fresh session):**

> You are [shardbound-qa/narrative/balance]. Review [ID] against the named spec, candidate diff SHA and supplied test logs. Remain read-only. Identify acceptance gaps, actual vs expected, severity, repro and minimal fix; distinguish PASS/FAIL/BLOCKED/NOT_RUN/NOT_AVAILABLE. Do not claim execution based on a plan or edit files. Return a handoff report to the coordinator.

**Sprint close:**

> Coordinator: verify candidate SHA, task and package evidence/dependencies, all required sprint outcomes and prior regressions. Run actual authorized checks; obtain independent read-only review. Demo the playable state, record blockers and get owner gate acceptance before proceeding. On failure, triage and repeat the repair/rerun loop; do not mark done until criteria are satisfied.

## Example first dispatch

S00-01 / B001 is the only initial ready implementation-planning unit, conditional on the actual environment and designation. Coordinator inspects Godot .NET, SDK and Windows export compatibility and prepares a decision packet. QA reviews facts, version evidence and missing prerequisites independently. No runtime installation, scaffolding or version pin until owner approval. Record the outcome and only then dispatch S00-02.
