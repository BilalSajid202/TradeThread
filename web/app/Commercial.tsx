import type { PanelProps } from "./Actions";
export function Commercial({ role, order: o, form }: PanelProps) {
  const q = o.quote;
  const change = o.amendment;
  return (
    <>
      <h3>Commercial review</h3>
      {change && (
        <blockquote>
          <strong>Buyer request · {change.source}</strong>
          {change.products ? (
            <p>
              Review the buyer request against each SKU before changing the
              agreement.
            </p>
          ) : (
            <>
              <p>
                {change.original} → {change.requested} pieces ·{" "}
                {change.originalMode} → {change.mode}
              </p>
              <p>
                At 20 pieces per carton (demo assumption) ·{" "}
                {Math.ceil(change.original / 20)} →{" "}
                {Math.ceil(change.requested / 20)} cartons
              </p>
              <p>
                Shortage at request · {change.shortage ?? "Recheck supplier"}
              </p>
              {change.termConflict && (
                <p role="alert">Sea-only term incompatible with air</p>
              )}
            </>
          )}
          {role === "Sales" &&
            change.canWithdraw &&
            form("Record buyer withdrawal", "withdraw-request", [
              ["source", [change.source]],
              "evidence",
            ])}
        </blockquote>
      )}
      {!o.products && (
        <p>
          Classification ·{" "}
          {o.classification?.reviewed ? "Reviewed" : "Unresolved"}
        </p>
      )}
      {role === "Reviewer" &&
        form("Classification", "classification", [
          ...(o.products
            ? [["sku", Object.keys(o.products)] as [string, string[]]]
            : []),
          "hs",
          "pct",
          "destination_code",
          "edition",
          "source",
          "material",
          "function",
          "construction",
          "use",
          ["decision", ["unresolved", "approve"]],
        ])}
      {role === "Finance" && (
        <>
          <p>
            Enter charges in PKR, margin as a percentage and the PKR rate per
            USD. Use ISO dates.
          </p>
          {form("Calculate USD scenario", "scenarios", [
            "packaging",
            "transport",
            "freight",
            "insurance",
            "fees",
            "zero_reason",
            "margin",
            "rate",
            "rate_source",
            "rate_until",
            ["term", ["FCA", "CIF", "FOB", "DDP"]],
            ["mode", ["Sea", "Air"]],
            "place",
            "risk",
            "responsibility",
            "import_review",
            "expires",
            "recipient",
          ])}
        </>
      )}
      {o.scenarios?.map((s: any) => (
        <p key={s.id}>
          v{s.revision} · USD {s.sale} ·{" "}
          {s.lines
            ? Object.keys(s.lines).length + " products"
            : s.quantity + " pieces"}{" "}
          · {s.term} {s.place} · {s.mode}
        </p>
      ))}
      {role === "Sales" &&
        o.candidate &&
        form("Submit quotation", "submit", [])}
      {o.review && (
        <p role="alert">
          {o.review.owner} · {o.review.reason} · Check{" "}
          {o.review.affected.join(", ")}
        </p>
      )}
      {q && (
        <>
          <h3>Quotation · {q.stale ? "Stale" : q.status}</h3>
          <p>
            USD {q.sale} · {q.recipient} · expires {q.expires}
          </p>
          {q.documents.map((doc: any) => (
            <p key={doc.id}>
              <a
                target="_blank"
                rel="noreferrer"
                href={"/api/v1/artifacts/" + doc.id}
              >
                {doc.kind}
              </a>
              <small>{doc.sha}</small>
            </p>
          ))}
          {o.differences &&
            Object.entries(o.differences).map(([field, v]: [string, any]) => (
              <p key={field}>
                {field} · Offer {JSON.stringify(v.offer)} → Buyer{" "}
                {JSON.stringify(v.buyer)}
              </p>
            ))}
          {!q.stale &&
            role === "Manager" &&
            q.status === "Submitted" &&
            form("Review quote", "approve", [
              ["hash", [q.hash]],
              ["decision", ["reject", "approve"]],
            ])}
          {!q.stale &&
            role === "Sales" &&
            q.status === "Approved" &&
            form("Simulate issue", "issue", ["recipient", "reference"])}
          {!q.stale &&
            role === "Sales" &&
            q.status === "Issued" &&
            form("Compare purchase order and accept match", "accept", [
              ...(q.lines ? [] : ["quantity"]),
              "sale",
              "currency",
              "mode",
              "term",
              "place",
              "evidence",
            ])}
        </>
      )}
    </>
  );
}
