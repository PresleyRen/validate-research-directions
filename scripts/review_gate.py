"""Validate an internal research proposal review and compute the disposition."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

DIMENSIONS = tuple(f"D{n:02d}" for n in range(1, 16))
CONDITIONS = ("C01", "C02", "C03", "C04", "C05")
TYPES = {"empirical", "systems", "theoretical", "mechanistic", "qualitative", "synthesis"}
KINDS = {"primary_source", "observation", "proof", "artifact", "replication", "expert_review", "analysis", "plan"}
STATUSES = {"pass", "partial", "insufficient", "fail"}
DIRECT = {"observation", "artifact", "replication", "proof"}
PROTOCOL_FIELDS = ("question", "audience", "budget", "anchor", "endpoint", "comparator",
                   "unit", "threshold", "exclusions", "stop_rule", "quality_gate")
EVIDENCE_REQUIREMENTS = {
    "D01": {"primary_source", "observation", "replication", "proof"},
    "D02": {"primary_source"},
    "D06": DIRECT,
    "D11": DIRECT,
    "D12": DIRECT,
    "D13": {"primary_source", "artifact"},
    "D14": {"primary_source", "expert_review", "observation"},
    "D15": DIRECT,
    "C01": {"primary_source", "artifact"},
    "C02": DIRECT,
    "C04": {"primary_source", "artifact"},
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def has_text(value):
    return isinstance(value, str) and bool(value.strip())


def evidence_kinds(entries, dimension):
    require(isinstance(entries, list), f"{dimension}: evidence must be an array")
    kinds = set()
    for item in entries:
        require(isinstance(item, dict) and isinstance(item.get("kind"), str) and item["kind"] in KINDS
                and has_text(item.get("anchor")) and has_text(item.get("finding")),
                f"{dimension}: document evidence kind, anchor, and finding")
        kinds.add(item["kind"])
    return kinds - {"plan"}


def evaluate_repair(entry, dimension):
    repair = entry.get("repair")
    require(isinstance(repair, dict), f"{dimension}: assess repair feasibility before proceeding")
    require(type(repair.get("feasible")) is bool, f"{dimension}: set repair.feasible true or false")
    fields = ["reason", "next_action"]
    if repair["feasible"]:
        fields.extend(("cost", "success_check", "stop_rule"))
    for field in fields:
        require(has_text(repair.get(field)), f"{dimension}: specify repair.{field}")
    return repair


def review(record):
    """Evaluate the declared findings. Evidence itself is checked by the reviewer."""
    require(isinstance(record, dict), "Record must be an object")
    for name in ("project", "claim", "scope"):
        require(has_text(record.get(name)), f"Missing {name}")
    stage = record.get("stage")
    require(stage in ("screen", "protocol"), "Use screen for pre-screening or protocol for formal proposal review")
    types = record.get("claim_types")
    require(isinstance(types, list) and types and all(isinstance(t, str) and t in TYPES for t in types),
            "Specify recognized claim_types")
    entries = record.get("dimensions")
    require(isinstance(entries, dict) and set(entries) == set(DIMENSIONS), "Review every core dimension D01 through D15")
    conditions = record.get("conditions")
    require(isinstance(conditions, dict) and set(conditions) == set(CONDITIONS),
            "Screen every conditional check C01 through C05")

    if stage == "protocol":
        protocol = record.get("protocol")
        require(isinstance(protocol, dict), "Formal proposal review needs a frozen protocol record")
        for field in PROTOCOL_FIELDS:
            require(has_text(protocol.get(field)), f"Specify protocol.{field}")

    blockers = []
    required_count = len(DIMENSIONS)
    for key, entry in {**entries, **conditions}.items():
        require(isinstance(entry, dict), f"{key} must be an object")
        if key in CONDITIONS:
            applies = entry.get("applicability")
            require(applies in ("applicable", "not_applicable", "undetermined")
                    and has_text(entry.get("reason")), f"{key}: document applicability and its reason")
            if applies == "not_applicable":
                require("status" not in entry, f"{key}: an inapplicable check should not have a decision status")
                continue
            if applies == "undetermined":
                require(entry.get("status") == "insufficient", f"{key}: undetermined applicability blocks approval")
            required_count += 1
        require("required" not in entry or entry["required"] is True, f"{key}: every dimension is mandatory")
        status = entry.get("status")
        require(isinstance(status, str) and status in STATUSES, f"{key}: invalid status")
        require(has_text(entry.get("criterion")), f"{key}: specify the applicable approval criterion")
        checked = evidence_kinds(entry.get("evidence", []), key)
        if status in {"pass", "partial", "fail"}:
            require(checked, f"{key}: {status} needs checked evidence beyond a plan")
        if status == "pass" and key in EVIDENCE_REQUIREMENTS:
            kinds = EVIDENCE_REQUIREMENTS[key]
            require(checked.intersection(kinds), f"{key}: pass requires one of {', '.join(sorted(kinds))}")
        if stage == "protocol" and key == "D12" and status == "pass":
            require(any(item["kind"] == "artifact" and item["anchor"] == protocol["anchor"]
                        for item in entry["evidence"]), "D12: include the inspected frozen protocol as an artifact")
        if status != "pass":
            repair = evaluate_repair(entry, key)
            blockers.append({"dimension": key, "status": status, "repair": repair})

    if any(not item["repair"]["feasible"] for item in blockers):
        decision = "pivot"
    elif blockers:
        decision = "repair"
    else:
        decision = "approve" if stage == "protocol" else "pre_screened"
    return {"stage": stage, "decision": decision,
            "not_applicable": {k: conditions[k]["reason"] for k in CONDITIONS
                               if conditions[k]["applicability"] == "not_applicable"},
            "passed_count": required_count - len(blockers),
            "required_count": required_count, "blockers": blockers}


def unique_object(pairs):
    """Check each JSON object before duplicate fields can overwrite a decision."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def local_file(root, name):
    path = Path(name)
    require(path.parts and not path.is_absolute() and ".." not in path.parts,
            f"Expected a project-relative file: {name}")
    current = root
    for part in path.parts:
        current = current / part
        require(not current.is_symlink(), f"Refusing symlink: {name}")
    require(current.is_file(), f"Missing frozen file: {name}")
    return current


def check_freeze(record, root, manifest, expected_hash=None):
    """Verify declared bytes, including the exact D12 protocol path."""
    require(record["stage"] == "protocol", "Frozen files require a protocol record")
    root = root.resolve(strict=True)
    data = local_file(root, manifest).read_bytes()
    fingerprint = hashlib.sha256(data).hexdigest()
    if expected_hash is not None:
        require(fingerprint == expected_hash.lower(), "Freeze manifest hash mismatch")
    entries = {}
    for line in data.decode("utf-8-sig").splitlines():
        if not line.strip():
            continue
        match = re.fullmatch(r"([0-9a-fA-F]{64}) [ *](.+)", line)
        require(match, "Expected SHA-256, two spaces and a relative path")
        digest, name = match.groups()
        path = local_file(root, name)
        require(path not in entries, f"Duplicate frozen file: {name}")
        entries[path] = digest.lower()
    anchor = local_file(root, record["protocol"]["anchor"])
    require(anchor in entries, "D12 protocol missing from freeze manifest")
    for path, expected in entries.items():
        actual = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                actual.update(block)
        require(actual.hexdigest() == expected, f"Frozen hash mismatch: {path.relative_to(root)}")
    return {"checked_files": len(entries), "manifest_sha256": fingerprint,
            "manifest_pinned": expected_hash is not None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path, help="UTF-8 JSON decision record")
    parser.add_argument("--root", type=Path, help="Root for all frozen paths")
    parser.add_argument("--freeze", help="SHA-256 manifest relative to --root")
    parser.add_argument("--freeze-sha256", help="Manifest SHA-256 from a separate receipt")
    args = parser.parse_args()
    try:
        record = json.loads(args.record.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)
        result = review(record)
        if any(value is not None for value in (args.root, args.freeze, args.freeze_sha256)):
            require(args.root and args.freeze, "Use --root and --freeze together")
            result["freeze"] = check_freeze(record, args.root, args.freeze, args.freeze_sha256)
    except (ValueError, OSError) as error:
        print(f"Invalid record: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(bool(result["blockers"]))


if __name__ == "__main__":
    raise SystemExit(main())
