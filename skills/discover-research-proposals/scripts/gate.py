"""D15 ledger. check is legacy structure only. audit and compare never grant approval."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import sys

D = [f"D{i:02}" for i in range(1, 16)]
C = [f"C{i:02}" for i in range(1, 6)]
LIMITABLE = {"D02", "D07", "D08", "D10", "D14"}
KINDS = {"observation", "analysis", "replication", "artifact", "proof",
         "expert_review", "primary_source"}
BASE = "question scope pilot falsifier negative journal".split()
PROTOCOL = "snapshot timing unit endpoint budget threshold stop_rule exclusions quality_gate".split()
CHALLENGE = "nearest simple_baseline strongest_baseline fairness delta counterexample basis locator".split()
RULES = ["references/rubric.md", "references/tiers.md", "references/review.md", "scripts/gate.py"]


def fingerprint():
    h = sha256()
    for name in RULES:
        data = (Path(__file__).resolve().parents[1] / name).read_bytes()
        h.update(name.encode() + b'\0' + sha256(data).digest())
    return h.hexdigest()


def template():
    return dict(**dict.fromkeys(BASE, ""), schema="D15-R2", rules_sha256=fingerprint(),
                project="", claim_version="", stage="proposal",
                protocol=dict.fromkeys(PROTOCOL, ""),
                challenge=dict(**dict.fromkeys(CHALLENGE, ""), route="", increment="unresolved",
                               result_type="exploratory"),
                review=dict(state="pending", reviewer="", evidence=[], disposition=""),
                gates={k: dict(status="unknown", criterion="", kind="", reason="", evidence=[],
                               boundary="", retained="") for k in D+C})


def unique(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError(f"duplicate key {k}")
        result[k] = v
    return result


def read(path):
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    if not isinstance(data, dict) or not isinstance(data.get("gates"), dict) or set(data["gates"]) != set(D+C):
        raise ValueError("Expected D01-D15 and C01-C05")
    return data


def filled(x):
    return isinstance(x, str) and bool(x.strip())


def digest(path):
    h = sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def audit(path, strict=True):
    d = read(path)
    files, statuses, errors, review_files = {}, {}, {}, {}
    base = path.parent.resolve()

    def flag(name, why):
        errors.setdefault(name, []).append(why)

    def required(name, obj, keys):
        for k in keys:
            if not filled(obj.get(k)):
                flag(name, "missing " + k)

    def inspect_refs(name, refs):
        if not isinstance(refs, list) or not refs:
            flag(name, "missing evidence")
            return
        for ref in refs:
            if not filled(ref) or Path(ref).is_absolute():
                flag(name, "invalid path")
                continue
            f = (base/ref).resolve()
            if (not f.is_relative_to(base) or not f.is_file() or f.samefile(path)
                    or not f.stat().st_size):
                flag(name, "missing, external, empty or self reference: " + ref)
            elif ref not in files:
                files[ref] = digest(f)

    for key in BASE:
        if not filled(d.get(key)):
            flag(key, "missing")
    for k in D+C:
        a = d["gates"][k]
        if not isinstance(a, dict):
            raise ValueError(k + " must be an object")
        status = statuses[k] = a.get("status")
        required(k, a, ["reason"])
        if k in C and status == "na":
            continue
        if status == "bounded" and k in LIMITABLE:
            required(k, a, ["boundary"])
            if strict:
                required(k, a, ["retained"])
        elif status != "pass":
            flag(k, "not satisfied or invalid status")
        if strict:
            required(k, a, ["criterion"])
            if a.get("kind") not in KINDS:
                flag(k, "unchecked evidence kind")
        inspect_refs(k, a.get("evidence"))
    if strict:
        required("identity", d, ["project", "claim_version"])
        if d.get("schema") != "D15-R2" or d.get("rules_sha256") != fingerprint():
            flag("identity", "different rules or schema, re-review required")
        if d.get("stage") not in ("experiment", "proposal"):
            flag("identity", "invalid stage")
        protocol, ch, rev = [d.get(k, {}) for k in ("protocol", "challenge", "review")]
        if not all(isinstance(a, dict) for a in (protocol, ch, rev)):
            raise ValueError("protocol, challenge and review must be objects")
        required("protocol", protocol, PROTOCOL)
        required("D02", ch, ["nearest", "delta", "counterexample", "locator"])
        required("D05", ch, ["simple_baseline", "strongest_baseline", "fairness"])
        required("D09", ch, ["basis"])
        if ch.get("route") not in ("empirical", "theory", "negative", "measurement"):
            flag("D02", "missing contribution type")
        if ch.get("increment") != "supported":
            flag("D02", "increment not supported")
        if ch.get("result_type") not in ("independent", "finite", "proof", "exploratory"):
            flag("protocol", "invalid result type")
        if d.get("stage") == "experiment" and ch.get("result_type") == "exploratory":
            flag("stage", "exploration alone cannot clear experiment review")
        if ch.get("result_type") == "proof" and not any(d["gates"][k].get("kind") == "proof" for k in D):
            flag("stage", "proof claimed without a proof record")
        if rev.get("state") != "resolved":
            flag("review", "pending or conflicted")
        required("review", rev, ["reviewer", "disposition"])
        shared = set(files)
        inspect_refs("review", rev.get("evidence"))
        for ref in set(files) - shared:
            review_files[ref] = files.pop(ref)
        if not set(review_files.values()).difference(files.values()):
            flag("review", "supply a distinct second-review artifact")
    bounded = [k for k in D if k not in errors and statuses[k] == "bounded"]
    return dict(mode="audit" if strict else "legacy_check", blocked=list(errors), details=errors,
                bounded=bounded, recorded_status=statuses, sha256=files, review_sha256=review_files,
                rules_sha256=fingerprint() if strict else None,
                meaning="Record checks only. No scientific, journal or writing approval.")


def compare(a, b):
    left, right = read(a), read(b)
    x, y = audit(a), audit(b)
    keys = ["rules_sha256", "project", "claim_version", "stage", "protocol", "challenge", *BASE]
    changes = [k for k in keys if left.get(k) != right.get(k)]
    for k in D+C:
        if left["gates"][k] != right["gates"][k]:
            changes.append(k)
    different = [k for k in sorted(set(x["sha256"]) | set(y["sha256"]))
                 if x["sha256"].get(k) != y["sha256"].get(k)]
    return dict(differences=changes, different_files=different,
                review_differs=left.get("review") != right.get("review") or x["review_sha256"] != y["review_sha256"],
                left=x["blocked"],
                right=y["blocked"], blocked=bool(changes or different or x["blocked"] or y["blocked"]))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["init", "check", "audit", "compare"])
    p.add_argument("file", type=Path)
    p.add_argument("other", type=Path, nargs="?")
    args = p.parse_args()
    if (args.command == "compare") != bool(args.other):
        p.error("Only compare takes two inputs")
    if args.command == "init":
        args.file.parent.mkdir(exist_ok=True, parents=True)
        with args.file.open("x", encoding="utf-8") as f:
            json.dump(template(), f, indent=2, ensure_ascii=False)
        return 0
    result = compare(args.file, args.other) if args.other else audit(args.file, args.command == "audit")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return int(bool(result["blocked"]))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, TypeError, RuntimeError) as e:
        print(str(e), file=sys.stderr)
        sys.exit(2)
