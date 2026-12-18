import base64
import hashlib
from datetime import date
from uuid import uuid4

from fastapi import HTTPException

from worker.extract import extract, patterns, proposals
from worker.scan import scan

from ..core.config import hosted
from ..database.db import run


def check(value, detail):
    if not value:
        raise HTTPException(422, detail)


def attach(state, source):
    pending = state.setdefault("proposals", [])
    for item in proposals(source["text"]):
        item.update(id=str(uuid4()), source=source["id"], status="pending")
        for prior in pending:
            if prior["field"] == item["field"] and prior["value"] != item["value"]:
                item["conflict"] = prior["conflict"] = True
        pending.append(item)


def intake(db, actor, oid, action, b, state, at):
    key = str(uuid4())
    params = dict(**actor, oid=oid, at=at, key=key)
    if action == "imports":
        raw = base64.b64decode(b["file"], validate=True)
        sha = hashlib.sha256(raw).hexdigest()
        if any(s["hash"] == sha for s in state["sources"]):
            raise HTTPException(409, "Duplicate source")
        if hosted:
            scan(raw)
        ext = b["name"].lower().split(".")[-1]
        try:
            fragments = []
            length = 0
            for fragment in extract(raw, ext):
                length += len(fragment[1])
                if length > 500000 or len(fragments) >= 5000:
                    raise ValueError("Too much extracted text")
                fragments.append(fragment)
        except Exception as exc:
            raise HTTPException(422, "Invalid or unsupported file") from exc
        run(
            db,
            "INSERT INTO evidence VALUES (:tenant,:key,:oid,:sha,:ext,:content,:id,:at)",
            **params,
            sha=sha,
            ext=ext,
            content=b["file"],
        )
        for loc, text, boxes in fragments or [("file", "", [])]:
            source = {
                "id": key + " " + loc,
                "text": text,
                "hash": sha,
                "author": actor.id,
                "boxes": boxes,
                "manual": not text.strip(),
            }
            state["sources"].append(source)
            attach(state, source)
    elif action in {"fields", "decisions"}:
        if action == "fields":
            check(
                b["field"] in patterns
                and any(s["id"] == b["source"] for s in state["sources"]),
                "Choose a field and source",
            )
            item = {
                "id": key,
                "source": b["source"],
                "field": b["field"],
                "value": b["value"],
                "status": "pending",
            }
            state.setdefault("proposals", []).append(item)
        else:
            item = next(
                (i for i in state["proposals"] if i["id"] == b["proposal"]), None
            )
            check(
                item and item["status"] == "pending",
                "Proposal already resolved or missing",
            )
        decision = b["decision"]
        check(
            decision in {"accept", "correct", "reject"} and b["reason"].strip(),
            "Decision and reason required",
        )
        item.update(status=decision, by=actor.id, at=at, reason=b["reason"])
        if decision != "reject":
            value = b["value"] if decision == "correct" else item["value"]
            check(value.strip(), "Enter a value")
            if item["field"] == "quantity":
                value = int(value.replace(",", ""))
                check(value > 0, "Positive pieces required")
            if item["field"] == "date":
                date.fromisoformat(value)
            state.setdefault("fields", {})[item["field"]] = {
                "value": value,
                "proposal": item["id"],
            }
            item["confirmed"] = value
        if not state.get("agreement"):
            state["stage"] = "Reviewing"
    elif action == "clarifications":
        unresolved = sorted(
            {p["field"] for p in state.get("proposals", []) if p["status"] == "pending"}
            | (set(patterns) - state.get("fields", {}).keys())
        )
        check(unresolved, "No unresolved fields")
        state["clarification"] = {
            "text": "Please confirm " + ", ".join(unresolved) + ".",
            "status": "Awaiting approval",
            "by": actor.id,
        }
    elif action == "contacts":
        check(
            b["contact"].strip() and b["address"].strip(),
            "Contact and address required",
        )
        state["contact"] = {"name": b["contact"], "address": b["address"]}
