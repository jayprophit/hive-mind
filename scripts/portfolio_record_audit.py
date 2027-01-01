"""Read-only audit of portable portfolio work records; no execution or mutation."""
import argparse
import json
from collections import Counter
from pathlib import Path

SCHEMA = Path(__file__).resolve().parents[1] / "docs/PORTFOLIO-WORK-RECORD.schema.json"
MAX_BYTES = 1024 * 1024

class AuditError(ValueError):
    pass

def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise AuditError("duplicate JSON key")
        result[key] = value
    return result

def _constant(_value):
    raise AuditError("non-finite JSON constant")

def read_record(path):
    with Path(path).open("rb") as handle:
        data = handle.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise AuditError("record exceeds size limit")
    return json.loads(data.decode("utf-8"), object_pairs_hook=_object,
                      parse_constant=_constant)

def _validate_links(attempts):
    done = set()
    for start in attempts:
        chain = set()
        current = start
        while current is not None and current not in done:
            if current not in attempts:
                raise AuditError("retry references missing attempt")
            if current in chain:
                raise AuditError("retry cycle")
            chain.add(current)
            current = attempts[current].get("supersedes")
        done.update(chain)

def audit(records):
    from jsonschema import Draft202012Validator, FormatChecker
    schema = read_record(SCHEMA)
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    ids, scopes, outcomes, modes = {}, {}, Counter(), Counter()
    synthetic_outcomes, non_synthetic_outcomes = Counter(), Counter()
    replays = synthetic = 0
    for record in records:
        if not validator.is_valid(record):
            raise AuditError("record does not satisfy v1 schema")
        work_id = record["work_id"]
        canonical = json.dumps(record, sort_keys=True, separators=(",", ":"))
        if work_id in ids:
            if ids[work_id] != canonical:
                raise AuditError("conflicting snapshots for work ID")
            replays += 1
            continue
        key = (record["repository"].casefold(), record["requirement_id"],
               record["scope_id"])
        if key in scopes:
            raise AuditError("duplicate repository/requirement/scope under different IDs")
        _validate_links(record["attempts"])
        if record["work_state"] == "closed" and not any(
            attempt["outcome"] == "pass" and attempt["mode"] != "synthetic"
            and attempt["revision"] == record["result_revision"]
            for attempt in record["attempts"].values()
        ):
            raise AuditError("closed record requires a non-synthetic passing attempt at result revision")
        ids[work_id] = canonical
        scopes[key] = work_id
        synthetic += int(record["synthetic"])
        for attempt in record["attempts"].values():
            outcomes[attempt["outcome"]] += 1
            category = (synthetic_outcomes if record["synthetic"] or attempt["mode"] == "synthetic"
                        else non_synthetic_outcomes)
            category[attempt["outcome"]] += 1
            modes[attempt["mode"]] += 1
    return {"records": len(ids), "identical_replays": replays,
            "synthetic_records": synthetic, "attempts": sum(outcomes.values()),
            "outcomes": dict(sorted(outcomes.items())),
            "modes": dict(sorted(modes.items())),
            "synthetic_outcomes": dict(sorted(synthetic_outcomes.items())),
            "non_synthetic_outcomes": dict(sorted(non_synthetic_outcomes.items())),
            "qualification_claimed": False}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", nargs="+", type=Path)
    args = parser.parse_args()
    try:
        result = audit(read_record(path) for path in args.records)
    except ImportError:
        parser.exit(2, "audit requires jsonschema; no records changed\n")
    except AuditError as exc:
        parser.exit(1, f"audit refused: {exc}\n")
    except (OSError, UnicodeError, ValueError):
        parser.exit(1, "audit refused: invalid or unreadable input\n")
    print(json.dumps(result, sort_keys=True, indent=2))

if __name__ == "__main__":
    main()
