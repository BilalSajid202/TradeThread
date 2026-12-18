from uuid import uuid4

import pytest
from test_shipments import bundle, pack, reviewed

from backend.src.pilot.reconcile import compare


@pytest.mark.parametrize("first", range(100, 600, 50))
def test_shadow(first):
    _, save = reviewed()
    for ref, count in (("A", first), ("B", 1000 - first)):
        details = pack | {"shipment": ref, "invoice": count, "packed": count}
        bundle(save, details)
        if ref == "A":
            bundle(save, details | {"booking": "Corrected"})
        save(
            "zain", "dispatch", shipment=ref, actual="2030-01-03", evidence="Synthetic"
        )
        save("farah", "invoice", shipment=ref, due="2030-02-01", basis="Fixture")
        for value in (count, 3 * count):
            state = save(
                "farah",
                "receipt",
                amount=str(value),
                reference=str(uuid4()),
                fee="0",
                currency="USD",
            )
            save(
                "farah",
                "allocate",
                receipt=list(state["payments"])[-1],
                shipment=ref,
                amount=str(value),
            )
    s = save("farah", "close", reconciliation="Synthetic")
    assert s["stage"] == "Closed" and len(s["bundles"]) == 3
    common = {
        "order_ref": f"TT-{first}",
        "buyer_id": "Demo",
        "sku": "Ball",
        "unit": "piece",
        "source": "fixture",
        "currency": "USD",
    }
    expected = common | {"lines": 2, "total": "4000", "balance": "0"}
    actual = common | {
        "lines": len(s["invoices"]),
        "total": s["agreement"]["sale"],
        "balance": s["balance"],
    }
    assert not compare([expected], [actual])["differences"]
    assert compare([expected], [actual | {"balance": "1"}])["differences"]
    with pytest.raises(ValueError):
        compare([expected, expected], [actual])
