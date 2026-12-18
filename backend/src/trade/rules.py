import json
from datetime import date

from ..auth.session import allowed
from ..core.common import now, require, uid
from ..database.db import run
from ..documents.pdf import render
from ..orders.products import public_lines

permissions = {
    "withdraw-rule": "classify",
    "restore-rule": "classify",
    "preview-rule": "prepare",
    "publish-rule": "classify",
    "certificate": "prepare",
    "verify-certificate": "classify",
    "question": "edit",
    "samples": "prepare",
}


def scopes(s):
    q = s.get("agreement")
    if not q:
        return {}
    skus = q["lines"].keys() if "lines" in q else [json.loads(q["pool"])[1]]
    return {sku: json.dumps([sku, q["mode"], q["place"], q["term"]]) for sku in skus}


def checklist(db, actor, s, required=None):
    result = []
    for sku, lane in scopes(s).items():
        rows = for_scope(db, actor, s, lane, required)
        if not rows and "lines" in s["agreement"]:
            rows = [
                {
                    "id": None,
                    "current": False,
                    "valid": False,
                    "rule": {"name": "Review required"},
                }
            ]
        result.extend(dict(**row, sku=sku) for row in rows)
    return result


def for_scope(db, actor, s, lane, required):
    items = []
    today = now()[:10]
    editions = {}
    for row in run(
        db,
        "SELECT id,payload FROM rule_editions WHERE tenant=:tenant AND scope=:scope ORDER BY created,id",
        **actor,
        scope=lane,
    ):
        rule = json.loads(row.payload)
        if rule["effective"] <= today:
            editions[rule["name"]] = (row.id, rule)
    for key, r in editions.values():
        cert = s.get("certificates", {}).get(key, {})
        current = r["until"] >= today and not r.get("withdrawn")
        valid = bool(
            current
            and cert.get("verified")
            and cert["issued"] <= today
            and cert["expires"] >= max(today, required or today, r["required_until"])
        )
        items.append(
            {
                "id": key,
                "rule": r,
                "valid": valid,
                "current": current,
                "certificate": cert,
            }
        )
    return items


def process(db, actor, oid, action, b, s):
    allowed(db, actor, permissions[action])
    if action == "question":
        query = b["query"].strip().casefold()
        require(query, "Enter a question")
        matches = [
            i
            for i in checklist(db, actor, s)
            if i["current"] and i["rule"]["question"].casefold() == query
        ]
        if len(matches) == 1:
            r = matches[0]["rule"]
            s["answer"] = {
                "text": r["answer"],
                "locator": r["locator"],
                "edition": matches[0]["id"],
            }
        else:
            s["answer"] = {
                "text": "Unresolved. Trade reviewer required.",
                "owner": "Reviewer",
            }
            s.setdefault("questions", {})[query] = "Reviewer"
        return
    lanes = scopes(s)
    sku = b.get("sku") or s.get("preview", {}).get("sku") or next(iter(lanes), None)
    lane = lanes.get(sku)
    require(lane, "A confirmed agreement is required")
    if action in {"withdraw-rule", "restore-rule"}:
        current = next(
            (i for i in checklist(db, actor, s) if i["id"] == b["rule"]), None
        )
        require(
            current and b["reason"].strip(),
            "Select current edition and record a reason",
        )
        require(current["id"], "Select a published edition")
        lane = lanes[current["sku"]]
        rule = current["rule"].copy()
        rule.update(
            previous=current["id"],
            withdrawn=action == "withdraw-rule",
            reason=b["reason"],
            effective=now()[:10],
        )
        run(
            db,
            "INSERT INTO rule_editions VALUES (:tenant,:key,:scope,:id,:at,:payload)",
            **actor,
            key=uid(),
            scope=lane,
            at=now(),
            payload=json.dumps(rule),
        )
    elif action == "preview-rule":
        keys = (
            "name",
            "jurisdiction",
            "event",
            "effective",
            "until",
            "required_until",
            "locator",
            "question",
            "answer",
        )
        require(all(b[k].strip() for k in keys), "Complete the rule and citation")
        rule = {k: b[k].strip() for k in keys}
        for field in ("effective", "until", "required_until"):
            date.fromisoformat(rule[field])
        require(rule["effective"] <= rule["until"], "Invalid effective interval")
        affected = [
            r.id
            for r in run(
                db,
                "SELECT o.id,r.payload FROM orders o JOIN revisions r ON o.id=r.id AND o.tenant=r.tenant AND o.version=r.version WHERE o.tenant=:tenant",
                **actor,
            )
            if lane in scopes(json.loads(r.payload)).values()
        ]
        s["preview"] = {
            "rule": rule,
            "sku": sku,
            "orders": affected,
            "author": actor.id,
            "scope": lane,
            "id": uid(),
        }
    elif action == "publish-rule":
        p = s["preview"]
        require(
            p["author"] != actor.id and p["id"] == b["preview"] and lane == p["scope"],
            "Review current preview independently",
        )
        run(
            db,
            "INSERT INTO rule_editions VALUES (:tenant,:key,:scope,:id,:at,:payload)",
            **actor,
            key=p["id"],
            scope=lane,
            at=now(),
            payload=json.dumps(p["rule"]),
        )
        s.pop("preview")
    elif action == "samples":
        q = s["agreement"]
        fields = {
            "buyer": s["buyer"],
            **(
                {"Products": public_lines(q)}
                if "lines" in q
                else {"quantity": q["quantity"]}
            ),
            "reference": q["id"],
            "term": q["term"],
            "place": q["place"],
        }
        s["samples"] = [
            render(
                db,
                actor,
                oid,
                "Commercial invoice",
                dict(**fields, currency=q["currency"], total=q["sale"]),
            ),
            render(
                db,
                actor,
                oid,
                "Packing list",
                dict(**fields, cartons="Pending actual packing"),
            ),
        ]
    else:
        key = b["rule"]
        require(
            any(i["id"] == key and i["current"] for i in checklist(db, actor, s)),
            "Rule unavailable",
        )
        if action == "certificate":
            require(
                any(src["id"] == b["attachment"] for src in s["sources"]),
                "Link supporting evidence",
            )
            require(
                date.fromisoformat(b["issued"]) <= date.fromisoformat(b["expires"])
                and b["issuer"].strip()
                and b["reference"].strip(),
                "Check certificate metadata",
            )
            s.setdefault("certificates", {})[key] = dict(
                author=actor.id,
                verified=False,
                **{
                    k: b[k]
                    for k in ("issued", "expires", "issuer", "reference", "attachment")
                },
            )
        else:
            cert = s["certificates"][key]
            require(cert["author"] != actor.id, "Independent verification required")
            cert.update(verified=True, reviewer=actor.id)
