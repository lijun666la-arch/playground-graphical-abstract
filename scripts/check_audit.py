"""Check the five-interface audit at intake or after rendering."""
import argparse
import json
from pathlib import Path

from compose import Evidence, require

INTERFACES = ("story", "entities", "data", "layout", "export")
STATES = {
    "intake": {"ready", "blocked", "not_applicable"},
    "final": {"passed", "partial", "blocked", "not_applicable"},
}
NEEDS_EVIDENCE = {"ready", "passed", "partial"}


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def check(audit, phase, evidence, selected=None):
    require(nonempty(audit.get("case_id")), "Provide the original case_id")
    interfaces = audit["interfaces"]
    require(isinstance(interfaces, dict), "interfaces must map IDs to records")
    require(not (interfaces.keys() - set(INTERFACES)), "Unknown interface ID")
    scope = (selected,) if selected else INTERFACES
    states = {}
    for key in scope:
        require(key in interfaces, f"{key}: missing interface")
        record = interfaces[key]
        intake = record["intake"]
        if phase == "final":
            require(intake.get("status") in STATES["intake"], f"{key}: intake decision missing or invalid")
        item = record[phase]
        status = item["status"]
        require(status in STATES[phase], f"{key}: invalid {phase} status: {status}")
        require(nonempty(item.get("finding")), f"{key}: supply a specific finding or reason")
        paths = item.get("evidence", [])
        require(isinstance(paths, list), f"{key}: evidence must be a list")
        require(status not in NEEDS_EVIDENCE or paths, f"{key}: {status} needs evidence")
        for index, source in enumerate(paths, 1):
            evidence.add(f"{key}-{index}", phase, source)
        states[key] = status
    return {"case_id": audit["case_id"], "phase": phase, "interfaces": states,
            "evidence_sha256": evidence.inputs,
            "open_interfaces": [key for key, status in states.items() if status in {"blocked", "partial"}]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=STATES)
    parser.add_argument("audit", type=Path)
    parser.add_argument("--root", type=Path, required=True, help="base for all evidence.file paths")
    parser.add_argument("--interface", choices=INTERFACES)
    args = parser.parse_args()
    try:
        audit = json.loads(args.audit.read_text(encoding="utf-8"))
        report = check(audit, args.phase, Evidence(args.root), args.interface)
        print(json.dumps(report, indent=2, ensure_ascii=False))
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        parser.exit(2, f"audit: {exc}\n")


if __name__ == "__main__":
    main()
