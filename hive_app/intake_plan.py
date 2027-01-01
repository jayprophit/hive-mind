"""Preview the research backlog with python -m hive_app.intake_plan.

Use an isolated TaskBoard for ordering only. No live dispatch, approval or writes.
"""
import json
from pathlib import Path

from core.research_intake import IntakeError, ResearchIntake
from .collective import TaskBoard
from .research import generate_proposal

SEED = Path(__file__).resolve().parents[1] / "core" / "research_intake_seed.json"
CRITERIA = {
    "RI-0001": "Restart after an interrupted attempt and reproduce the task history exactly.",
    "RI-0002": "Round-trip a typed handoff and refuse a missing capability grant.",
    "RI-0003": "Match an artefact to its revision and command and reject a changed digest.",
    "RI-0004": "Merge concurrent updates in both orders and retain both verification attempts.",
    "RI-0005": "Trace each acceptance record to its test, artefact and source revision.",
    "RI-0006": "Keep a P0 task blocked when approval is absent and retain the failed check.",
    "RI-0009": "Replay two equal IDs from distinct sources and one retry. Retain two events.",
    "RI-0010": "Group two translated errors by type URI and separate an unrelated type.",
}
RELATED = {"RI-0001": ["RI-0009"], "RI-0002": ["RI-0010"], "RI-0003": ["RI-0005"]}
STATUS = {"standard": "standard_or_framework", "paper": "research_paper",
          "docs": "documented_observation", "history": "historical_record"}


def preview(entries):
    register = ResearchIntake(entries)
    register.validate()
    board = TaskBoard()
    proposals, held = {}, []
    for entry in json.loads(register.serialise())["entries"]:
        key = entry["id"]
        kind = entry["source_type"]
        if (key not in CRITERIA or kind not in STATUS
                or entry["reliability"] not in {"high", "medium"}
                or entry["decision"] not in {"experiment", "adopt_pattern"}):
            held.append({"id": key, "decision": entry["decision"],
                         "source_ref": entry["source_ref"], "mechanism": entry["mechanism"]})
            continue
        signal = {k: entry[k] for k in ("id", "title", "source_ref")}
        signal.update(epistemic_status=STATUS[kind], domain="orchestration",
                      hive_mind_application=entry["mechanism"])
        proposal = generate_proposal(signal)
        proposal["experiment_plan"]["success_criteria"] = CRITERIA[key]
        proposal["decision"] = entry["decision"]
        proposal["license_review"] = entry["license_review"]
        proposal["work_package_id"] = "WP-" + key
        proposals[key] = proposal
        board.add("WP-" + key, priority=round(1000 * register.score(key)),
                  estimated_units=entry.get("effort", 3))
    for key, proposal in proposals.items():
        proposal["related_signals"] = [r for r in RELATED.get(key, []) if r in proposals]
    order = board.schedule()["ordered"]
    return {"schema": "hive-mind.intake-plan.v1", "preview_only": True,
            "packages": [proposals[task[3:]] for task in order], "held": held}


def seed_plan():
    data = json.loads(SEED.read_text(encoding="utf-8"))
    if data.get("schema") != "hive-mind.research-intake-seed.v1":
        raise IntakeError("unsupported seed schema")
    return preview(data["entries"])


if __name__ == "__main__":
    print(json.dumps(seed_plan(), indent=2, sort_keys=True))
