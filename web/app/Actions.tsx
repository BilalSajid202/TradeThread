"use client";
import { ProductList, ProductInputs, type Products } from "./Products";
import { Shipments } from "./Shipments";
import { Settlement } from "./Settlement";
import { Trade } from "./Trade";
import { Commercial } from "./Commercial";
import type { Order } from "./page";
import { useState } from "react";

type Proposal = {
  id: string;
  field: string;
  value: string;
  source: string;
  status: string;
  conflict: boolean;
  ambiguous: boolean;
};
type Workspace = Order & {
  proposals?: Proposal[];
  fields?: Record<string, { value: string }>;
  clarification?: { text: string };
  availability?: number;
  products?: Products;
};
type Field = string | [string, string[]];
export type PanelProps = {
  role: string;
  order: Workspace & Record<string, any>;
  form: (title: string, action: string, fields: Field[]) => React.ReactNode;
};
export function Actions({
  order,
  role,
  save,
}: {
  order: Workspace;
  role: string;
  save: (action: string, body: FormData) => Promise<void>;
}) {
  const [busy, setBusy] = useState(false);
  function form(title: string, action: string, fields: Field[], p?: Proposal) {
    return (
      <details key={p?.id || action}>
        <summary>{title}</summary>
        <form
          onChange={(e) => {
            e.currentTarget.dataset.started ??= String(order.version);
          }}
          onSubmit={async (e) => {
            e.preventDefault();
            const element = e.currentTarget;
            if (
              element.dataset.started &&
              element.dataset.started !== String(order.version)
            ) {
              if (
                !confirm(
                  "This order changed. Review the new version before submitting. Keep these inputs for the current version?",
                )
              )
                return;
              element.dataset.started = String(order.version);
              return;
            }
            const data = new FormData(element);
            if (p) data.set("proposal", p.id);
            setBusy(true);
            try {
              await save(action, data);
              delete element.dataset.started;
            } finally {
              setBusy(false);
            }
          }}
        >
          {p && (
            <blockquote>
              {order.sources.find((s) => s.id === p.source)?.text}
              <small>{p.source}</small>
            </blockquote>
          )}
          {order.products &&
            (action === "accept" || action === "shipments") && (
              <ProductInputs
                lines={order.products}
                packing={action === "shipments"}
              />
            )}
          {fields.map((field) => {
            const name = typeof field === "string" ? field : field[0];
            return (
              <label key={name}>
                {name === "cost"
                  ? "Unit cost (PKR)"
                  : name.replaceAll("_", " ")}
                {typeof field === "string" ? (
                  <input
                    name={name}
                    required={name !== "value" || !p}
                    defaultValue={name === "value" ? p?.value : undefined}
                    type={
                      name === "file"
                        ? "file"
                        : name === "expires"
                          ? "date"
                          : "text"
                    }
                  />
                ) : (
                  <select required name={name}>
                    {field[1].map((option) => (
                      <option key={option}>{option}</option>
                    ))}
                  </select>
                )}
              </label>
            );
          })}
          <button disabled={busy}>{busy ? "Saving…" : "Save " + title}</button>
        </form>
      </details>
    );
  }
  const stock: Field[] = ["supplier", "sku", "unit", "quantity"];
  return (
    <div className="actions">
      <h3>Route coverage · {order.risk?.coverage}</h3>
      {order.risk?.tasks.map((t: any, i: number) => (
        <p key={i}>
          {t.level === 0 ? "Blocked" : t.level === 1 ? "High" : "Follow up"} ·{" "}
          {t.owner} · {t.reason} {t.due}
        </p>
      ))}
      {order.fields && (
        <>
          <h3>Reviewed fields</h3>
          {Object.entries(order.fields).map(([key, v]) => (
            <p key={key}>
              {key} · {v.value}
            </p>
          ))}
        </>
      )}
      {role === "Sales" && (
        <>
          <h3>Enquiry review</h3>
          {form("Add message", "sources", ["source"])}
          {form("Import synthetic file", "files", ["file"])}
          {form("Buyer contact", "contacts", ["contact", "address"])}
          {order.proposals
            ?.filter((p) => p.status === "pending")
            .map((p) =>
              form(
                p.field +
                  " · " +
                  p.value +
                  (p.ambiguous ? " · Ambiguous" : "") +
                  (p.conflict ? " · Conflict" : ""),
                "decisions",
                [
                  ["decision", ["accept", "correct", "reject"]],
                  "value",
                  "reason",
                ],
                p,
              ),
            )}
          {form("Manual field", "fields", [
            ["source", order.sources.map((s) => s.id)],
            [
              "field",
              [
                "buyer",
                "product",
                "specification",
                "quantity",
                "unit",
                "date",
                "mode",
                "term",
                "currency",
                "target",
                "destination",
                "payment",
              ],
            ],
            "value",
            ["decision", ["accept"]],
            "reason",
          ])}
          {form("Draft clarification", "clarifications", [])}
          {order.clarification && (
            <blockquote>
              Awaiting approval · {order.clarification.text}
            </blockquote>
          )}
        </>
      )}
      {role === "Procurement" && (
        <>
          <h3>Supply</h3>
          <p>Available at last check · {order.availability ?? "Unknown"}</p>
          {form("Supplier check", "supplier-checks", [
            ...stock,
            "minimum",
            "cost",
            "lead",
            "expires",
            "evidence",
            ["confirmed", ["no", "yes"]],
          ])}
          {!order.products &&
            form("Stock movement", "reservations", [
              ...stock,
              ["kind", ["reserve", "release", "fulfil"]],
            ])}
        </>
      )}
      <ProductList order={order} role={role} form={form} />
      <Trade role={role} order={order} form={form} />
      <Shipments role={role} order={order} form={form} />
      <Settlement role={role} order={order} form={form} />
      <Commercial role={role} order={order} form={form} />
    </div>
  );
}
