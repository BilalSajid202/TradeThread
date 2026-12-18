import re

from ..core.common import require


def classification(b, actor):
    require(
        re.fullmatch("[0-9]{6}", b["hs"])
        and re.fullmatch("[0-9]{8}", b["pct"])
        and b["pct"].startswith(b["hs"]),
        "Check HS and PCT digits",
    )
    fields = (
        "hs",
        "pct",
        "destination_code",
        "edition",
        "source",
        "material",
        "function",
        "construction",
        "use",
        "decision",
    )
    require(all(b[k].strip() for k in fields), "Complete the classification evidence")
    return {
        **{k: b[k] for k in fields},
        "reviewer": actor.id,
        "reviewed": b["decision"] == "approve",
    }


def terms(b):
    require(
        b["term"] in ("FCA", "CIF", "FOB", "DDP") and b["place"].strip(),
        "Select a term and named place",
    )
    require(b["mode"] in ("Sea", "Air", "Inland waterway"), "Unknown mode")
    require(
        not (b["mode"] == "Air" and b["term"] in ("CIF", "FOB")),
        "Sea-only term incompatible with air",
    )
    require(
        b["term"] != "DDP" or b.get("import_review"),
        "Review import feasibility, duties and taxes",
    )
    require(
        b["risk"].strip() and b["responsibility"].strip(),
        "Record risk transfer and cost responsibility",
    )
