---
name: shardbound-save-systems
description: "Plan or verify Shardbound local versioned snapshots, migrations, safe save/load, partnership and expedition ownership; not cloud sync or unapproved save restrictions."
---

1. Read AGENTS.md, docs/production/decisions.md (D019/D024/D025), docs/technical/architecture.md, docs/technical/content-contracts.md, docs/technical/testing.md, docs/design/partnerships.md and docs/production/backlog.md. Check B012 dependencies and actual implementation. Versioned JSON and layout are proposed, not an existing API.
2. Design an explicit typed snapshot of authoritative data: schema/game/content/generation versions; stable protagonist, partner and controller IDs; shared/individual character state; relationship, knowledge and quest state; item IDs and ownership; expedition state; scene/checkpoint; world deltas and RNG seed/state as applicable. Never serialize live Nodes or display-name keys.
3. Save at a consistent transaction boundary. Use local user-data storage, a same-directory temporary file, validation, supported atomic replacement and a prior known-good backup. Verify Windows failure behavior; do not promise power-loss durability.
4. Parse and migrate into a candidate state, check version, references and invariants before applying. Reject unsupported versions safely, preserve invalid originals, report backup recovery and never silently reset. Require an approved migration or documented prototype reset policy.
5. Check round trips and process restart for solo/duo, control switch, exit/replacement/reunion, independent characters, truth ledger, item uniqueness, banking/death/reload, interrupted writes, corrupt/missing-content saves and incompatible versions. Record results and gaps. Do not invent expedition save restrictions while D024 is open.
