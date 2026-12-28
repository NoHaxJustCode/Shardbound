#!/usr/bin/env python3
"""Validate the sprint planning DAG; generate/verify human-readable views. Stdlib only."""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAN_DIR = ROOT / "docs" / "production" / "sprints"
PLAN_FILE = PLAN_DIR / "plan.json"
STATUSES = {"not_started", "in_progress", "blocked", "in_review", "done"}
GATE_STATUSES = {"not_started", "blocked", "in_review", "done"}
WRITERS = {"coordinator", "gameplay"}
REVIEWERS = {"qa", "narrative", "balance"}
TASK_PATTERN = re.compile(r"S\d{2}-\d{2}")
PACKAGE_PATTERN = re.compile(r"S\d{2}-\d{2}\.\d+")
ROLE_LABEL = {
    "coordinator": "coordinator (sole general writer if designated)",
    "gameplay": "shardbound-gameplay (sole writer if designated)",
    "qa": "shardbound-qa",
    "narrative": "shardbound-narrative",
    "balance": "shardbound-balance",
}


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def nonempty(entry: dict, fields: tuple[str, ...], context: str) -> None:
    for field in fields:
        require(isinstance(entry.get(field), str) and bool(entry[field].strip()),
                f"{context}: missing {field}")


def validate(plan: dict) -> dict[str, int]:
    require(plan.get("schema_version") == 1, "Unsupported manifest schema")
    require(isinstance(plan.get("timebox_days"), int) and plan["timebox_days"] > 0,
            "Positive timebox required")
    sprints = plan.get("sprints", [])
    require(bool(sprints), "No sprints")
    require([s["id"] for s in sprints] == [f"S{i:02}" for i in range(len(sprints))],
            "Sprint IDs must be consecutive")
    epics = set(re.findall(r"^\| (B\d{3}) \|", (ROOT / "docs/production/backlog.md").read_text(),
                           flags=re.MULTILINE))
    require(bool(epics), "Missing legacy backlog epics")
    require(set(plan.get("roles", {})) >= (WRITERS | REVIEWERS), "Role mapping incomplete")
    seen_epics = set()
    nodes: dict[str, dict] = {}
    graph: dict[str, set[str]] = {}
    parent_count = package_count = rollup_count = 0

    def add(node: dict, sprint_id: str, deps: list[str]) -> None:
        ident = node["id"]
        require(ident not in nodes, f"Duplicate ID {ident}")
        require(node.get("status") in STATUSES, f"{ident}: invalid status")
        require(isinstance(deps, list) and all(isinstance(d, str) for d in deps),
                f"{ident}: dependencies must be string list")
        require(len(deps) == len(set(deps)), f"{ident}: duplicate dependency")
        if node["status"] == "done":
            nonempty(node, ("evidence",), ident)
        nodes[ident] = {**node, "sprint": sprint_id}
        graph[ident] = set(deps)

    for sprint in sprints:
        sid = sprint["id"]
        nonempty(sprint, ("title", "milestone", "outcome", "gate"), sid)
        require(sprint.get("gate_status") in GATE_STATUSES, f"{sid}: invalid gate status")
        if sprint["gate_status"] == "done":
            nonempty(sprint, ("gate_evidence",), sid)
            require(all(t["status"] == "done" for t in sprint["tasks"]),
                    f"{sid}: gate done with incomplete tasks")
        require(bool(sprint.get("tasks")), f"{sid}: no tasks")
        for task in sprint["tasks"]:
            ident = task["id"]
            parent_count += 1
            require(TASK_PATTERN.fullmatch(ident) is not None and ident.startswith(sid + "-"),
                    f"{ident}: invalid parent identifier")
            require(task["epic"] in epics, f"{ident}: unknown epic {task['epic']}")
            seen_epics.add(task["epic"])
            require(task["writer"] in WRITERS, f"{ident}: unsupported writer")
            require(bool(task["reviewers"]) and set(task["reviewers"]) <= REVIEWERS,
                    f"{ident}: invalid reviewers")
            require(len(task["reviewers"]) == len(set(task["reviewers"])),
                    f"{ident}: duplicate reviewer")
            require(task["size"] in {"S", "M", "L"}, f"{ident}: invalid size")
            nonempty(task, ("title", "scope", "acceptance", "verification", "write_boundary"), ident)
            require(bool(task.get("references")), f"{ident}: no references")
            for ref in task["references"]:
                require((ROOT / ref).is_file(), f"{ident}: missing reference {ref}")
            packages = task.get("work_packages", [])
            require(bool(packages) == (task["size"] == "L"), f"{ident}: L cards require packages only")
            add(task, sid, task["dependencies"])
            if packages:
                rollup_count += 1
                require(len(packages) >= 2, f"{ident}: rollup needs at least 2 packages")
                for i, package in enumerate(packages, 1):
                    pid = package["id"]
                    require(PACKAGE_PATTERN.fullmatch(pid) is not None
                            and pid == f"{ident}.{i}", f"{pid}: invalid package ID")
                    nonempty(package, ("title", "scope", "verification"), pid)
                    expected = task["dependencies"] if i == 1 else [f"{ident}.{i-1}"]
                    require(set(package["dependencies"]) == set(expected),
                            f"{pid}: package order/deps not explicit")
                    add(package, sid, package["dependencies"])
                    graph[ident].add(pid)  # rollup depends on all child completion
                    package_count += 1

    require(seen_epics == epics, f"Unmapped backlog epics: {sorted(epics - seen_epics)}")
    for ident, deps in graph.items():
        for dep in deps:
            require(dep in graph, f"{ident}: unknown dependency {dep}")
            require(nodes[dep]["sprint"] <= nodes[ident]["sprint"], f"{ident}: future sprint dep {dep}")
    visiting: set[str] = set()
    visited: set[str] = set()

    def dfs(ident: str) -> None:
        require(ident not in visiting, f"Dependency cycle at {ident}")
        if ident in visited:
            return
        visiting.add(ident)
        for dep in sorted(graph[ident]):
            dfs(dep)
        visiting.remove(ident)
        visited.add(ident)

    for ident in sorted(graph):
        dfs(ident)
        node = nodes[ident]
        # An in-progress rollup does not require all unfinished children, but
        # its own explicit prerequisites still must be done.
        if node["status"] in {"in_progress", "in_review", "done"}:
            deps = graph[ident] if node["status"] in {"in_review", "done"} else set(node["dependencies"])
            require(all(nodes[d]["status"] == "done" for d in deps),
                    f"{ident}: started/done before prerequisite")
            require(all(s["gate_status"] == "done" for s in sprints if s["id"] < node["sprint"]),
                    f"{ident}: prior sprint gate not done")

    dispatchable = parent_count - rollup_count + package_count
    return {"sprints": len(sprints), "parent_cards": parent_count, "rollups": rollup_count,
            "packages": package_count, "dispatchable": dispatchable, "legacy_epics": len(epics)}


def render_sprint(plan: dict, s: dict) -> str:
    lines = [
        f"# {s['id']} — {s['title']}",
        "",
        "Generated from [plan.json](plan.json). Do not manually edit; update manifest and run "
        "`python tools/sprint_plan.py --render`.",
        "",
        f"**Milestone:** {s['milestone']} · **Gate status:** {s['gate_status']} · "
        f"**Parent cards:** {len(s['tasks'])} · **Dispatchable units:** "
        f"{sum(len(t.get('work_packages', [])) or 1 for t in s['tasks'])}",
        "",
        f"**Sprint outcome:** {s['outcome']}",
        "",
        f"**Exit gate:** {s['gate']}",
        "",
        "Timebox is a planning assumption, not a deadline. Earlier sprint gate acceptance, explicit "
        "task dependency evidence, approved decisions and sole-writer designation are prerequisites. "
        "Use [dispatch template](dispatch-template.md) and [verification loops](verification.md). "
        "See [full delivery plan](../sprint-plan.md) and [agent workflow](../agent-workflow.md).",
        "",
    ]
    if s.get("gate_evidence"):
        lines.extend([f"**Gate evidence:** {s['gate_evidence']}", ""])
    for t in s["tasks"]:
        deps = ", ".join(t["dependencies"]) or "None (prior gates still apply)"
        refs = ", ".join(f"[{Path(ref).name}](../../../{ref})" for ref in t["references"])
        reviewers = ", ".join(ROLE_LABEL[r] for r in t["reviewers"])
        lines.extend([
            f"## {t['id']} — {t['title']}",
            "",
            f"- **Epic:** {t['epic']} · **Size:** {t['size']} · **Status:** {t['status']}",
            f"- **Dependencies:** {deps}",
            f"- **Writer:** {ROLE_LABEL[t['writer']]}",
            f"- **Read-only reviewers:** {reviewers}",
            f"- **References:** {refs}",
            f"- **Suggested write boundary:** {t['write_boundary']}",
            "",
            f"**Scope:** {t['scope']}",
            "",
            f"**Acceptance criteria:** {t['acceptance']}",
            "",
            f"**Verification:** {t['verification']}",
            "",
        ])
        if t.get("evidence"):
            lines.extend([f"**Evidence:** {t['evidence']}", ""])
        if t.get("work_packages"):
            lines.extend(["**Rollup — do not assign parent as one implementation task.** Dispatch packages "
                          "in order; use parent role, references and scope limits. Parent is done only "
                          "after all packages and parent acceptance.", ""])
            for p in t["work_packages"]:
                pdeps = ", ".join(p["dependencies"]) or "None"
                lines.extend([
                    f"### {p['id']} — {p['title']}", "",
                    f"- Status: {p['status']}; dependencies: {pdeps}.",
                    f"- Deliverable: {p['scope']}",
                    f"- Acceptance/check: {p['verification']}",
                ])
                if p.get("evidence"):
                    lines.append(f"- Evidence: {p['evidence']}")
                lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--render", action="store_true", help="Regenerate human-readable views")
    group.add_argument("--check", action="store_true", help="Validate graph and check generated views")
    args = parser.parse_args()
    try:
        plan = json.loads(PLAN_FILE.read_text(encoding="utf-8"))
        stats = validate(plan)
        if args.render:
            for s in plan["sprints"]:
                (PLAN_DIR / f"{s['id']}.md").write_text(render_sprint(plan, s), encoding="utf-8")
        expected = {s["id"] + ".md" for s in plan["sprints"]}
        actual = {p.name for p in PLAN_DIR.glob("S[0-9][0-9].md")}
        require(actual == expected, f"Sprint views differ: missing={expected-actual}, extra={actual-expected}")
        for s in plan["sprints"]:
            target = PLAN_DIR / f"{s['id']}.md"
            require(target.read_text(encoding="utf-8") == render_sprint(plan, s),
                    f"Stale generated view {target.name}; run --render")
        print("Sprint plan valid:", ", ".join(f"{k}={v}" for k, v in stats.items()))
        print("Manifest/graph/task references/generated Markdown checks PASS; gameplay not tested.")
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f"Plan validation failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
