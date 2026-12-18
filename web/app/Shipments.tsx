import type { PanelProps } from "./Actions";
export function Shipments({ role, order: o, form }: PanelProps) {
  if (!o.agreement) return null;
  const entries = Object.entries(o.shipments ?? {});
  const keys = Object.keys(o.shipments ?? {});
  return (
    <>
      <h3>Shipments</h3>
      {entries.map(([ref, item]: [string, any]) => (
        <blockquote key={ref}>
          <strong>
            {ref} · {item.status}
          </strong>
          <p>
            {item.carrier} · {item.booking} · {item.departure}
          </p>
          <p>
            {item.lines
              ? Object.entries(item.lines)
                  .map(
                    ([sku, line]: [string, any]) =>
                      sku + " × " + line.packed + " " + line.unit,
                  )
                  .join(", ")
              : item.packed + " pieces"}{" "}
            in {Object.keys(item.cartons).length} cartons · USD {item.total}
          </p>
          {item.findings.map((f: any) => (
            <p role="alert" key={f.sku ?? f.owner}>
              {f.owner} · {f.sku} Invoice {f.invoice} vs packing list{" "}
              {f.packing_list} · Difference {f.difference}
            </p>
          ))}
          {item.correction && <small>Correction of {item.correction}</small>}
          {item.docs?.map((d: any) => (
            <p key={d.id}>
              <a
                target="_blank"
                rel="noreferrer"
                href={"/api/v1/artifacts/" + d.id}
              >
                {d.kind}
              </a>
              <small>{d.sha}</small>
            </p>
          ))}
          {role === "Manager" &&
            item.status === "Checked" &&
            form("Simulate release " + ref, "release", [
              ["shipment", [ref]],
              ["hash", [item.hash]],
            ])}
        </blockquote>
      ))}
      {role === "Documentation" && (
        <>
          <small>
            Reuse the shipment ID to amend a booking. Enter piece counts, pieces
            per carton, kg and ISO dates.
          </small>
          {form("Plan or correct shipment", "shipments", [
            "shipment",
            ...(o.products
              ? []
              : [
                  "invoice",
                  "packed",
                  "capacity",
                  "gross",
                  "net",
                  "dimensions",
                ]),
            "carrier",
            "booking",
            "cutoff",
            "departure",
            "arrival",
            "recipient",
          ])}
          {!!keys.length && (
            <>
              {form("Check pack", "validate", [["shipment", keys]])}
              {form("Record presentation", "presentation", [
                ["shipment", keys],
                "recipient",
                "channel",
                "presented",
                "acknowledgement",
                "discrepancy",
                "reference",
              ])}
              {form("Record dispatch", "dispatch", [
                ["shipment", keys],
                "actual",
                "evidence",
              ])}
            </>
          )}
        </>
      )}
      {Object.entries(o.bundles ?? {}).map(([id, b]: [string, any]) => (
        <details key={id}>
          <summary>
            Bundle {b.shipment} · {b.at}
          </summary>
          <small>
            {id} · {b.hash}
          </small>
          {b.docs.map((d: any) => (
            <p key={d.id}>
              <a href={"/api/v1/artifacts/" + d.id}>{d.kind}</a>
            </p>
          ))}
        </details>
      ))}
    </>
  );
}
