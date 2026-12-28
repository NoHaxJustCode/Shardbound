# ADR 0001 — Engine and modular architecture

**Engine choice superseded by [ADR 0003](0003-unreal-and-3d.md) on 2026-12-28.** Date: 2026-12-27. Status: engine and SDK versions accepted by the owner on 2026-12-27 (Godot 4.8 .NET, .NET 10); the layout follows the proposal below.

## Context
Single-player desktop 2D action RPG, with rich systems and an incremental runnable prototype. The author wants a strong engineering project, but a solo developer cannot afford unnecessary infrastructure. Need editor workflow, 2D collision/rendering and clean testable rules.

## Proposed decision
Use Godot 4 .NET editor/C# targeting Windows desktop. Pure C# core and application as plain class libraries with Godot adapter owning scenes/physics/input/audio; use typed definitions and stable IDs, local file saves. Pin engine/editor/.NET versions only after verification. No microservices, database server, mandatory network dependencies, global ECS or full custom engine. Compose modular systems; keep real-time domain testability. Use offscreen coarse simulation for factions and seeded generation with versioning.

## Alternatives
- Godot GDScript: fast engine iteration and simpler project tooling; C# preferred for typed rules and user's software engineering background.
- Unity/C#: established 2D tooling and broad ecosystem, but Godot's lightweight 2D runtime and project model appeal for this scope.
- Unreal: powerful, but higher overhead for the proposed 2D game and solo development.
- Custom engine: fine as a learning exercise, but not justified given the amount of narrative/combat content to produce.

## Consequences
.NET editor needed; verify supported Godot/.NET versions and Windows export before pinning. Godot C# web export limitations are acceptable given Windows-only target (see official stable docs). Unit tests do not replace engine integration/playtests; do not promise cross-machine physics determinism. External tools/libraries must be justified and licensed.

Sources:
- https://docs.godotengine.org/en/stable/tutorials/scripting/c_sharp/
- https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_windows.html
- https://docs.godotengine.org/en/stable/tutorials/scripting/resources.html

## Verified toolchain (2026-12-27)
- Godot `4.8.stable.mono.official.6b1d9928d`, .NET SDK `10.0.116` (`global.json` accepts any 10.0.x), Ubuntu 24.04 x86_64.
- Verified: restore, build, unit tests, project import and scene boot.
- Not verified: Windows editor launch and Windows export (export templates not installed).
