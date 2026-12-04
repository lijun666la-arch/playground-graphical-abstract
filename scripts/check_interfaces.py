"""Run separate source, diagram, data, and layout checks for a composer scene."""
import argparse
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from compose import Evidence, layout, render_panel_body, require, token

CORE_ROLES = ("question", "method", "result", "conclusion")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_story(spec, evidence, plan, ledger, required_roles=CORE_ROLES):
    require(spec["case_id"] == plan["case_id"], "Story and scene case IDs differ")
    targets = {f"panel-{token(p['id'])}": p["role"] for p in spec["panels"]}
    targets["takeaway"] = "conclusion"
    rows = []
    covered = set()
    pending = []
    for index, item in enumerate(plan["items"], 1):
        role, destination = item["role"], item["destination"]
        require(role in CORE_ROLES or role == "context", f"Item {index}: unknown role")
        require(destination in {"figure", "caption", "omit", "unresolved"}, f"Item {index}: unknown destination")
        require(isinstance(item["statement"], str) and item["statement"].strip(), f"Item {index}: empty statement")
        identifier = token(item["id"])
        if destination == "unresolved":
            require(item.get("reason"), f"{identifier}: give reason for unresolved item")
            pending.append(identifier)
            covered.add(role)
        else:
            evidence.add(identifier, "claim", item["source"])
        if destination == "figure":
            target = item["target"]
            require(targets.get(target) == role, f"{identifier}: figure target does not match its role")
            if ledger is not None:
                require(target in ledger["elements"], f"{identifier}: target is missing from generated ledger")
            covered.add(role)
        else:
            require(not item.get("target"), f"{identifier}: use a figure target only for on-figure claims")
            if destination == "omit":
                require(item.get("reason"), f"{identifier}: explain why to omit this claim")
        rows.append(item)
    require(len({row["id"] for row in rows}) == len(rows), "Duplicate story item ID")
    absent = [role for role in required_roles if role not in covered]
    require(not absent, f"Story lacks on-figure or explicitly unresolved coverage: {', '.join(absent)}")
    return {"items": rows, "unresolved": pending, "status": "partial" if pending else "checked"}


def check_panels(spec, evidence, stage):
    panels = []
    kinds = {"diagram"} if stage == "entities" else {"bar", "line"}
    for panel in spec["panels"]:
        if panel["kind"] not in kinds:
            continue
        pid = "panel-" + token(panel["id"])
        evidence.add(pid, "panel", panel["source"])
        body = ET.Element("g")
        render_panel_body(body, panel, evidence, pid)
        if stage == "entities":
            rows = {key: panel.get(key, []) for key in ("nodes", "regions", "edges")}
        else:
            rows = {key: panel[key] for key in ("csv", "x_column", "x_label", "y_label", "series")}
            rows["y_unit"] = panel.get("y_unit")
        panels.append({"id": pid, "kind": panel["kind"], **rows})
    return {"panels": panels, "elements": evidence.elements,
            "status": "checked" if panels else "not_applicable"}


def check_layout(spec, width, height, direction):
    declared = spec["panels"]
    visual = sorted(declared, key=lambda p: (p["box"][1],
                    p["box"][0] if direction == "ltr" else -sum(p["box"][::2])))
    role_order = {role: index for index, role in enumerate(CORE_ROLES)}
    ranks = [role_order[p["role"]] for p in visual if p["role"] in role_order]
    warnings = []
    if ranks != sorted(ranks):
        warnings.append("Spatial scan reverses a core role. Check actual reading cues against the work order.")
    if [p["id"] for p in visual] != [p["id"] for p in declared]:
        warnings.append("Layer order differs from the approximate top-to-bottom spatial scan.")
    return {"canvas_css_px": [width, height], "status": "needs_review" if warnings else "checked",
            "declared_panel_order": [p["id"] for p in declared] + ["takeaway"],
            "approximate_visual_order": [p["id"] for p in visual] + ["takeaway"],
            "panels": [{key: p[key] for key in ("id", "role", "box")} for p in declared],
            "warnings": warnings, "pending": ["rendered text, focus, contrast and target-size visual review"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("story", "entities", "data", "layout"))
    parser.add_argument("scene", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--source-root", type=Path)
    parser.add_argument("--plan", type=Path, help="required for story")
    parser.add_argument("--ledger", type=Path, help="optional generated ledger for story")
    parser.add_argument("--required-role", action="append", choices=CORE_ROLES,
                        help="story only; repeat for roles explicitly required by a scoped work order")
    parser.add_argument("--reading-direction", choices=("ltr", "rtl"), default="ltr")
    args = parser.parse_args()
    try:
        input_paths = (args.scene, args.plan, args.ledger)
        require(all(path is None or args.report.resolve() != path.resolve() for path in input_paths),
                "Report must use a separate path")
        raw = args.scene.read_bytes()
        spec = json.loads(raw)
        evidence = Evidence(args.source_root or args.scene.parent)
        require(args.stage == "story" or not args.required_role, "--required-role applies only to story")
        if args.stage == "story":
            require(args.plan is not None, "--plan is required for story")
            ledger = read_json(args.ledger) if args.ledger else None
            if ledger is not None:
                require(ledger["case_id"] == spec["case_id"] and
                        ledger["spec_sha256"] == hashlib.sha256(raw).hexdigest(), "Ledger does not match this scene")
            roles = tuple(dict.fromkeys(args.required_role)) if args.required_role else CORE_ROLES
            report = check_story(spec, evidence, read_json(args.plan), ledger, roles)
            if args.required_role:
                report["required_roles"] = list(roles)
        elif args.stage == "layout":
            report = check_layout(spec, *layout(spec), args.reading_direction)
        else:
            report = check_panels(spec, evidence, args.stage)
        args.report.write_text(json.dumps(
            {"stage": args.stage, "case_id": spec["case_id"], "source_sha256": evidence.inputs, **report},
            ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError) as exc:
        parser.exit(2, f"{args.stage}: {exc}\n")


if __name__ == "__main__":
    main()
