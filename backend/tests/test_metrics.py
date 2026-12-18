import pytest

from backend.src.pilot.metrics import report


def test_metrics():
    sample = {
        "case": "demo",
        "date": "2026-01-01",
        "route": "test",
        "complexity": "one SKU",
        "shipments": "2",
        "corrected": "0",
        "released": "0",
        "passed": "9",
        "reviewed": "10",
    }
    before = sample | {"cohort": "baseline", "quote_minutes": "50"}
    after = sample | {"cohort": "pilot", "quote_minutes": "35"}
    r = report([before, after])["comparisons"][0]
    assert r["extend"] and r["reductions"]["quote_minutes"] == pytest.approx(0.30)
    assert r["pilot"]["escaped"]["rate"] is None
    assert r["pilot"]["first_pass"]["rate"] == 0.9
    assert r["pilot"]["document_minutes"]["missing"] == 1
    with pytest.raises(ValueError):
        report([before, before])
    with pytest.raises(ValueError):
        report([before | {"passed": "11"}])
