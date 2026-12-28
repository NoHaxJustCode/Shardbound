---
name: shardbound-godot-csharp
description: "Guide Shardbound Godot .NET/C# bootstrap, build verification and engine/domain separation; use for approved B001 or C# adapter work, not unapproved engine upgrades."
---

1. Read AGENTS.md, README.md, docs/production/decisions.md (D019/D026), docs/adr/0001-engine-and-architecture.md, docs/technical/architecture.md and docs/production/backlog.md. Confirm an authorized unblocked item. Godot .NET/C#, layout and test tooling are proposed; B001 establishes the verified toolchain.
2. Inspect for project.godot, solution, project files and global.json. If absent, plan only unless B001 is authorized. Check installed .NET-enabled editor and compatible SDK using the editor's --version, dotnet --list-sdks and dotnet --info. Consult the matching official documentation; do not install or pin versions without approval.
3. Keep typed domain/application state separate from Godot scenes, input, navigation, collision and presentation. Use partial Godot-derived C# classes, matching script filenames, correct lifecycle signatures and appropriate signal subscription cleanup. Use stable IDs and typed commands; avoid unapproved frameworks or services.
4. When projects exist, use documented build/test commands. Verify the actual solution/project paths before dotnet build or dotnet test; build before a bounded .NET Godot headless launch. Record exit codes and errors. A headless launch is not an interactive Windows or export test.
5. For authorized user-facing changes, manually smoke-test the Windows scene when available. Report exact versions, commands and outcomes, missing prerequisites and what was not tested. Exclude caches/generated artifacts; do not advance the backlog or ADR without evidence and approval.
