# ADR 0002 — Parallel work with subagents

Date: 2026-12-27. Status: accepted by the owner (asked for subagents to parallelise work, with system metrics watched and due diligence before merging).

## Decision
- One coordinator owns scheduling, integration, evidence and merges.
- Read-only reviewers and verification runs may run in parallel. A reviewer of a change must not be its writer. Verification runs use their own clone.
- A second writer is allowed only for a unit whose dependencies are met, in its own git worktree, with a file list that does not overlap any other writer's. Shared contracts (Core public types, scenes, plan.json) have a single owner at a time.
- Before merging: build and unit tests, engine smoke at all listed rates, plan check, and a fresh subagent review with no open P0 or P1. Windows feel and other human checks stay NOT_RUN until a person reports them.
- Resource limits: run one build or engine suite at a time per machine. Start no new heavy step with less than 2 GB of free memory or 5 GB of free disk. Stop only processes the run started.

## Consequences
This replaces the "one writer, no parallel implementation" rule in the sprint plan and agent workflow only as far as stated above. Sprint cards are mostly sequential, so most gains come from parallel review and verification.
