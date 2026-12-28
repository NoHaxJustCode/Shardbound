---
name: shardbound-2d-movement
description: "Plan and review Shardbound Godot C# top-down right-click movement, mouse aim, collisions, camera and later companion control handoff; not platformers, 3D or unapproved expansion."
---

1. Read AGENTS.md, docs/production/decisions.md (D002/D004/D005/D019/D024/D030), docs/technical/architecture.md, docs/design/combat-and-loot.md, docs/technical/testing.md and docs/production/backlog.md. B002 follows B001; companion pathing/swap belongs to B007. Verify the actual pinned engine before using APIs.
2. Inspect scenes, collision shapes/layers and Input Map. For the proposed Godot approach, use CharacterBody2D floating motion, named actions, NavigationAgent2D pathfinding for right-click movement, configurable Velocity in units per second and MoveAndSlide in _PhysicsProcess(double delta). Do not multiply Velocity by delta or teleport through collision during normal movement.
3. Aim using mouse and actor world coordinates, guard zero-length direction, keep camera and visual feedback separate from rule mutation. Let the engine own collision; submit combat commands through the shared validation path. Do not invent dodge timing, bindings or movement tuning outside scope.
4. Once companion AI exists, only the uncontrolled partner/actor runs AI; throttle replans. Reject solo switch, enforce the short swap cooldown and restore MC control atomically on departure. Prevent double input or stale AI actions.
5. Check speed in every direction, arrival without jitter, idle drift, walls, camera/aim, pause, frame-rate changes, blocked paths and available control handoff. Build first; record headless checks separately from manual Windows input/feel smoke. Report unavailable runtime and missing tests.
