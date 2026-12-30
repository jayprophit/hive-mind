"""The 19 planned Hive Mind UI/UX workspaces with honest status labels."""

WORKSPACES = [
    ("mission_control", "Mission Control", "available", "/"),
    ("hive_network", "Hive Network", "partial", "/api/collective"),
    ("agent_organisation", "Agent Organisation", "partial", "/api/collective"),
    ("collective_reasoning", "Collective Reasoning", "partial", "/api/collective"),
    ("collective_memory", "Collective Memory", "partial", "/api/collective"),
    ("research_laboratory", "Research Laboratory", "partial", "/api/research"),
    ("inspiration_atlas", "Inspiration Atlas", "available", "/api/atlas"),
    ("innovation_centre", "Innovation Centre", "partial", "/api/research"),
    ("task_management", "Task Management", "partial", "/api/research"),
    ("compute_mesh", "Compute Mesh", "partial", "/api/mesh"),
    ("resource_telemetry", "Resource Telemetry", "partial", "/api/mesh"),
    ("integration_centre", "Integration Centre", "partial", "/api/bridge"),
    ("communications", "Communications", "contract_only", "/api/bridge"),
    ("governance", "Governance", "partial", "/api/governance"),
    ("budget_management", "Budget Management", "partial", "/api/governance"),
    ("independent_verification", "Independent Verification", "planned"),
    ("benchmark_laboratory", "Benchmark Laboratory", "partial", "/api/benchmark"),
    ("evidence_audit", "Evidence and Audit", "partial", "/api/governance"),
    ("system_settings", "System Settings", "partial", "/api/health"),
]


def workspace_status() -> dict:
    items = []
    for wid, title, status, *rest in WORKSPACES:
        items.append({"id": wid, "title": title, "status": status,
                      "endpoint": rest[0] if rest else None})
    return {
        "schema": "hive.workspaces/v1",
        "planned_count": len(items),
        "status_note": "available/partial endpoints are read-only; write paths require auth/threat model; planned views are explicitly unavailable.",
        "workspaces": items,
    }
