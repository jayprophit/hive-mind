"""Validate a read-only portfolio planning snapshot; never dispatch or qualify work."""
from collections import Counter
import json
from pathlib import Path, PurePosixPath
import re

ROOT = Path(__file__).resolve().parents[1] / "docs" / "portfolio"
HEX = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?\Z")
ROW_FIELDS = ["source_id", "record_kind", "source_index_zero_based", "locator",
              "reported_source_state", "reported_owner"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def validate(road, index, maps):
    require(road["schema"] == "hive.portfolio-roadmap-candidate/v1", "roadmap schema")
    require(index["schema"] == "hive.portfolio-source-index/v1", "index schema")
    require(index["status"] == "candidate_source_index_not_acceptance", "index status")
    for field in ("scope_complete", "history_backfill_complete",
                  "independent_acceptance_claimed"):
        require(index[field] is False, f"unsupported scope or acceptance claim: {field}")
    projects = {p["id"]: p for p in road["projects"]}
    require(len(projects) == len(road["projects"]), "duplicate project")
    require(set(projects) == set(maps) == set(road["priorities"]), "project coverage mismatch")
    require(len(road["priorities"]) == len(projects), "duplicate priority")

    milestones = {m["id"]: m for m in road["milestones"]}
    require(len(milestones) == len(road["milestones"]), "duplicate milestone")
    subs = set()
    for mid, m in milestones.items():
        require(m["project"] in projects or m["project"] == "PORT", "unknown milestone project")
        require(m["status"] == "unassessed", "roadmap milestone not unassessed")
        for sub in m["subwork"]:
            sid = sub["id"]
            require(sid.startswith(mid + ".") and sid not in subs and sid not in milestones,
                    f"duplicate or misplaced sub-work {sid}")
            require(sub["status"] == "unassessed", "roadmap sub-work not unassessed")
            subs.add(sid)
        require(len(set(m["depends_on"])) == len(m["depends_on"]), "duplicate dependency")
        require(set(m["depends_on"]) <= milestones.keys(), f"unknown dependency in {mid}")
    done, visiting = set(), set()
    def visit(mid):
        require(mid not in visiting, f"dependency cycle at {mid}")
        if mid not in done:
            visiting.add(mid)
            for dep in milestones[mid]["depends_on"]:
                visit(dep)
            visiting.remove(mid)
            done.add(mid)
    for mid in milestones:
        visit(mid)
    require(road["counts"] == {"projects": len(projects), "milestones": len(milestones),
                              "subwork_items": len(subs), "unassessed_milestones": len(milestones)},
            "roadmap counts mismatch")

    summaries = {p["project_id"]: p for p in index["projects"]}
    require(len(summaries) == len(index["projects"]) == len(projects)
            and set(summaries) == set(projects), "index project coverage mismatch")
    total = Counter()
    expected_links = {}
    for code, mp in maps.items():
        project = projects[code]
        require(mp["schema"] == "hive.portfolio-source-map/v1" and mp["project_id"] == code,
                f"{code}: map identity")
        for key, expected in (("repository", project["repository"]),
                              ("github_repository_id", project["github_repository_id"]),
                              ("default_branch", project["default_branch"])):
            require(mp[key] == expected, f"{code}: {key} mismatch")
        require(isinstance(mp["source_revision"], str) and HEX.fullmatch(mp["source_revision"]),
                f"{code}: invalid source revision")
        ids = [mid for mid, m in milestones.items() if m["project"] == code]
        require(mp["milestone_ids"] == ids, f"{code}: milestone coverage mismatch")
        require(mp["row_fields"] == ROW_FIELDS, f"{code}: row schema")

        source_paths = set()
        sources = mp["sources"]
        for i, source in enumerate(sources):
            path = source["path"]
            require(isinstance(path, str) and path and not PurePosixPath(path).is_absolute()
                    and ".." not in PurePosixPath(path).parts and "\\" not in path,
                    f"{code}: invalid source path")
            require(path not in source_paths, f"{code}: duplicate source path")
            source_paths.add(path)
            require(source["read_status"] in ("read", "unavailable"), f"{code}: unknown source state")
            if source["read_status"] == "read":
                require(isinstance(source["blob_sha"], str) and HEX.fullmatch(source["blob_sha"]),
                        f"{code}: missing blob SHA")
            groups = source["provisional_milestone_groups"]
            require(len(groups) == len(set(groups)) and set(groups) <= set(ids),
                    f"{code}: foreign or duplicate milestone group")
            for mid in groups:
                expected_links.setdefault(mid, []).append(i)

        record_counts, kinds, keys, positions = Counter(), Counter(), set(), set()
        for row in mp["records"]:
            require(isinstance(row, list) and len(row) == len(ROW_FIELDS), f"{code}: row shape")
            ident, kind, si, locator, state, owner = row
            require(all(isinstance(v, str) and v.strip() for v in (ident, kind, locator)),
                    f"{code}: missing record identity")
            require(type(si) is int and 0 <= si < len(sources), f"{code}: invalid source index")
            require(sources[si]["read_status"] == "read", f"{code}: observation from unavailable source")
            require(locator.startswith("/") or re.fullmatch(r"line:[1-9][0-9]*", locator),
                    f"{code}: invalid locator")
            require(state is None or isinstance(state, str), f"{code}: invalid reported state")
            require(owner is None or isinstance(owner, str), f"{code}: invalid reported owner")
            position = (si, locator, kind, ident)
            require(position not in positions, f"{code}: duplicate exact observation")
            positions.add(position)
            keys.add((kind, ident))
            kinds[kind] += 1
            record_counts[si] += 1
        for si, source in enumerate(sources):
            require(source["observations"] == record_counts[si], f"{code}: source row count")
        counts = {"source_files": len(sources),
                  "available_source_files": sum(s["read_status"] == "read" for s in sources),
                  "observations": len(positions), "distinct_kind_and_id": len(keys),
                  "repeated_kind_and_id": len(positions) - len(keys), "by_kind": dict(kinds)}
        require(mp["counts"] == counts, f"{code}: map count mismatch")
        expected = {"project_id": code, "repository": mp["repository"],
                    "default_branch": mp["default_branch"], "source_revision": mp["source_revision"],
                    "source_map": f"source-maps/{code}.json", **counts,
                    "milestones": len(ids), "subwork": sum(len(milestones[mid]["subwork"]) for mid in ids)}
        require(summaries[code] == expected, f"{code}: project summary mismatch")
        for k in ("source_files", "observations", "distinct_kind_and_id", "repeated_kind_and_id"):
            total[k] += counts[k]

    links = {x["milestone_id"]: x for x in index["milestone_sources"]}
    require(len(links) == len(index["milestone_sources"]) == len(milestones)
            and set(links) == set(milestones), "missing or duplicate milestone source link")
    for mid, m in milestones.items():
        require(links[mid] == {"milestone_id": mid, "project_id": m["project"],
                               "depends_on": m["depends_on"],
                               "candidate_source_indices": expected_links.get(mid, []),
                               "atomic_mapping_status": "unassessed"},
                f"{mid}: source link mismatch or unsupported acceptance")
    expected_total = {"projects": len(projects), "roadmap_milestones": len(milestones),
                      "roadmap_subwork": len(subs), "source_files": total["source_files"],
                      "source_observations": total["observations"],
                      "distinct_repo_kind_id": total["distinct_kind_and_id"],
                      "repeated_repo_kind_id": total["repeated_kind_and_id"],
                      "atomic_mappings_accepted": 0}
    require(index["counts"] == expected_total, "portfolio total mismatch")
    return expected_total


def load_snapshot(root=ROOT):
    road = read_json(root / "master-roadmap.json")
    index = read_json(root / "index.json")
    maps = {p.stem: read_json(p) for p in (root / "source-maps").glob("*.json")}
    return road, index, maps


if __name__ == "__main__":
    counts = validate(*load_snapshot())
    print(json.dumps({"structural_validation": "pass", "qualification_claimed": False,
                      "counts": counts}, sort_keys=True))
