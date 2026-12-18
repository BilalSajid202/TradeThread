import type { PanelProps } from "./Actions";
import { useState } from "react";

export function Collections() {
  const [data, set] = useState<{
    total: string;
    asOf: string;
    rows: string[][];
  }>();
  const [problem, error] = useState("");
  return (
    <details>
      <summary>Overdue collections</summary>
      <button
        onClick={async () => {
          try {
            const res = await fetch("/api/v1/collections", {
              cache: "no-store",
            });
            if (!res.ok) throw Error("Report unavailable");
            set(await res.json());
            error("");
          } catch (e) {
            error(String(e));
          }
        }}
      >
        Refresh report
      </button>
      {problem && <p>{problem}</p>}
      {data && (
        <section>
          <strong>USD {data.total}</strong> · {data.asOf}
          {data.rows.map(([id, buyer, ref, due, amount]) => (
            <p key={id + ref}>
              {buyer} · {ref} · Due {due} · USD {amount}
            </p>
          ))}
          <a href="/api/v1/collections?export=true">
            Export current overdue CSV
          </a>
        </section>
      )}
    </details>
  );
}

export function Settlement({ role, order: o, form }: PanelProps) {
  if (!o.agreement) return null;
  const invoices = Object.keys(o.invoices ?? {}),
    payments = Object.keys(o.payments ?? {}),
    shipments = Object.keys(o.shipments ?? {});
  const allocations = Object.keys(o.allocations ?? {}).filter(
    (id) => !o.allocations[id].reversed,
  );
  return (
    <>
      <h3>Outstanding · USD {o.balance ?? "—"}</h3>
      {invoices.map((id) => (
        <p key={id}>
          {id} · {o.invoices[id].balance} due {o.invoices[id].due ?? "Unknown"}{" "}
          · {o.invoices[id].dispute || "No dispute"}
        </p>
      ))}
      {role === "Finance" && (
        <>
          {payments.map((id) => (
            <p key={id}>
              {id} · USD {o.payments[id].unused} unapplied
            </p>
          ))}
          {!!shipments.length &&
            form("Record invoice", "invoice", [
              ["shipment", shipments],
              "due",
              "basis",
            ])}
          {form("Record receipt", "receipt", [
            "reference",
            "amount",
            "fee",
            ["currency", ["USD"]],
          ])}
          {!!payments.length &&
            !!invoices.length &&
            form("Allocate receipt", "allocate", [
              ["receipt", payments],
              ["shipment", invoices],
              "amount",
            ])}
          {allocations.map((id) => (
            <small key={id}>
              {id} · {o.allocations[id].shipment} · USD{" "}
              {o.allocations[id].amount}
            </small>
          ))}
          {!!allocations.length &&
            form("Reverse allocation", "reverse", [
              ["allocation", allocations],
              "reason",
            ])}
          {!!invoices.length && (
            <>
              {form("Update dispute", "dispute", [
                ["shipment", invoices],
                ["status", ["open", "resolved"]],
                "reason",
              ])}
              {form("Draft reminder", "reminder", [["shipment", invoices]])}
              {o.reminder && (
                <blockquote>Awaiting review · {o.reminder.text}</blockquote>
              )}
              {form("Close order", "close", ["reconciliation"])}
            </>
          )}
        </>
      )}
    </>
  );
}
