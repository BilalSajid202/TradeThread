from decimal import Decimal

from ..core.common import now


def assess(state):
    today = now()[:10]
    tasks = []

    def task(owner, reason, level=0, due=None):
        tasks.append({"owner": owner, "reason": reason, "level": level, "due": due})

    case = state.get("amendment")
    if case and case["canWithdraw"] and "products" not in case:
        if case["shortage"] is None:
            task("Procurement", "Recheck available stock")
        elif case["shortage"] > 0:
            task("Procurement", f"Verify {case['shortage']} additional pieces")
        if case["mode"] != case["originalMode"]:
            task("Documentation", "Recheck freight and booking")
    if state.get("review"):
        task(state["review"]["owner"], state["review"]["reason"])
    rules = state.get("checklist", [])
    if state.get("agreement") and not rules:
        task("Reviewer", "Unassessed route")
    for item in rules:
        if not item["valid"]:
            task(
                "Documentation" if item["current"] else "Reviewer", item["rule"]["name"]
            )
    for p in state.get("proposals", []):
        if p["status"] == "pending":
            task("Sales", "Review " + p["field"] + " from " + p["source"])
    for q in state.get("questions", {}):
        task("Reviewer", q, 2)
    for incident in state.get("incidents", []):
        task("Manager", incident["reason"])
    for key, item in state.get("shipments", {}).items():
        if item["findings"]:
            task("Documentation", "Correct quantities for " + key)
        if not item.get("dispatch"):
            task(
                "Documentation",
                "Dispatch " + key,
                1 if item["cutoff"][:10] <= today else 2,
                item["cutoff"],
            )
        elif key not in state.get("invoices", {}):
            task("Finance", "Record invoice for " + key)
    for ref, inv in state.get("invoices", {}).items():
        if inv["dispute"]:
            task("Finance", "Resolve dispute " + ref)
        if Decimal(inv["balance"]) > 0:
            if not inv["due"]:
                task("Finance", "Verify due basis " + ref)
            else:
                task(
                    "Finance",
                    "Collect USD " + inv["balance"],
                    1 if inv["due"] < today else 2,
                    inv["due"],
                )
    for payment in state.get("payments", {}).values():
        if Decimal(payment["unused"]) > 0:
            task("Finance", "Allocate USD " + payment["unused"])
    tasks.sort(key=lambda t: (t["level"], t["due"] or "9999", t["reason"]))
    verified = sum(1 for r in rules if r["valid"])
    return {
        "tasks": tasks,
        "coverage": f"{verified}/{len(rules)} · {verified / len(rules):.0%}"
        if rules
        else "Unassessed",
        "blocked": not rules or any(t["level"] == 0 for t in tasks),
    }
