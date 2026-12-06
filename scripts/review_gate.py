"""Check a research decision record and compute its internal stage decision."""
import argparse
import json
import sys
from pathlib import Path

DIMENSIONS = tuple(f"D{n:02d}" for n in range(1, 15))
STAGES = {
    "screen": ("D01", "D02", "D03", "D11"),
    "protocol": ("D04", "D05", "D06", "D07", "D12", "D13"),
    "evidence": ("D09", "D10"),
    "submission": ("D14",),
}
TYPES = {"empirical", "systems", "theoretical", "mechanistic", "qualitative", "synthesis"}
KINDS = {"primary_source", "observation", "proof", "artifact", "replication", "expert_review", "plan"}
STATUSES = {"pass", "insufficient", "fail", "not_applicable"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def has_text(value):
    return isinstance(value, str) and bool(value.strip())


def review(record):
    """Use declared findings to evaluate stage completeness. Evidence is adjudicated upstream."""
    require(isinstance(record, dict), "Record must be an object")
    for name in ("project", "claim", "scope"):
        require(has_text(record.get(name)), f"Missing {name}")
    stage = record.get("stage")
    require(isinstance(stage, str) and stage in STAGES, "Unknown stage")
    if stage == "submission":
        require(has_text(record.get("venue")), "Submission review requires a named venue")
    types = record.get("claim_types")
    require(isinstance(types, list) and types and all(isinstance(t, str) and t in TYPES for t in types),
            "Specify recognized claim_types")
    entries = record.get("dimensions")
    require(isinstance(entries, dict) and set(entries) == set(DIMENSIONS), "Use all IDs D01 through D14")
    mandatory = set()
    for phase, checks in STAGES.items():
        mandatory.update(checks)
        if phase == stage:
            break
    if stage != "screen" and set(types) & {"theoretical", "mechanistic"}:
        mandatory.add("D08")

    blockers = []
    for key in DIMENSIONS:
        entry = entries[key]
        require(isinstance(entry, dict), f"{key} must be an object")
        status, required = entry.get("status"), entry.get("required")
        require(isinstance(status, str) and status in STATUSES and type(required) is bool,
                f"{key}: invalid status or required flag")
        if key in mandatory:
            require(required, f"{key}: compulsory at stage {stage}")
        require(has_text(entry.get("criterion")), f"{key}: state the applicable standard and threshold")
        if status == "not_applicable":
            require(not required and has_text(entry.get("reason")), f"{key}: nonapplicability needs a reason")
            continue

        evidence = entry.get("evidence", [])
        require(isinstance(evidence, list), f"{key}: evidence must be an array")
        for item in evidence:
            require(isinstance(item, dict) and isinstance(item.get("kind"), str) and item["kind"] in KINDS
                    and has_text(item.get("anchor")) and has_text(item.get("finding")),
                    f"{key}: use evidence kind, anchor, and finding")
        if status in {"pass", "fail"}:
            require(evidence, f"{key}: {status} requires located evidence")
        if status == "pass" and stage in {"evidence", "submission"}:
            require(any(item["kind"] != "plan" for item in evidence), f"{key}: a plan alone cannot pass {stage}")
        if status == "pass" and key == "D09" and stage in {"evidence", "submission"}:
            require(any(item["kind"] in {"observation", "proof", "replication"} for item in evidence),
                    "D09: substantive results require an observation, proof, or replication")
        if status in {"insufficient", "fail"}:
            require(has_text(entry.get("next_action")), f"{key}: specify a next action")
            if required:
                blockers.append({"dimension": key, "status": status, "next_action": entry["next_action"]})

    decision = "proceed"
    if blockers:
        decision = "revise_or_pivot" if any(row["status"] == "fail" for row in blockers) else "gather_evidence"
    return {"stage": stage, "decision": decision, "required_count": sum(item["required"] for item in entries.values()),
            "blockers": blockers}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path, help="UTF-8 JSON decision record")
    args = parser.parse_args()
    try:
        result = review(json.loads(args.record.read_text(encoding="utf-8")))
    except (ValueError, OSError) as error:
        print(f"Invalid record: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result["decision"] != "proceed")


if __name__ == "__main__":
    raise SystemExit(main())
