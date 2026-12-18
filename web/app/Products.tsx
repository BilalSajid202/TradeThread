import { useState } from "react";
import type { PanelProps } from "./Actions";
type Product = {
  sku: string;
  description: string;
  unit: string;
  quantity: number;
  sale?: string;
};
export type Products = Record<string, Product>;
export function ProductList({ order, form, role }: PanelProps) {
  const lines: Products = order.products ?? {};
  const codes = Object.keys(lines);
  return (
    <>
      <h3>Product lines</h3>
      {codes.map((sku) => (
        <blockquote key={sku}>
          <strong>
            {sku} · {lines[sku].quantity} {lines[sku].unit}
          </strong>
          <p>{lines[sku].description}</p>
          <small>
            Classification ·{" "}
            {order.classifications?.[sku]?.reviewed ? "Reviewed" : "Pending"}
          </small>
          {order.quote?.lines?.[sku] && (
            <p>Quoted USD {order.quote.lines[sku].sale}</p>
          )}
        </blockquote>
      ))}
      {role === "Sales" && !order.agreement && (
        <>
          <small>
            Use a distinct SKU for each specification. Reusing a code updates
            its line and reopens review.
          </small>
          {form("Add or revise product", "product", [
            "sku",
            "description",
            "quantity",
            "unit",
            ["source", order.sources.map((s) => s.id)],
          ])}
          {!!codes.length &&
            form("Remove product", "remove-product", [["sku", codes]])}
        </>
      )}
    </>
  );
}
export function ProductInputs({
  lines,
  packing,
}: {
  lines: Products;
  packing: boolean;
}) {
  const [boxes, change] = useState([1]);
  const products = Object.values(lines);
  return (
    <>
      {products.map((p) => (
        <fieldset key={p.sku}>
          <legend>
            {p.sku} · {p.description}
          </legend>
          <label>
            {packing ? "Invoice" : "Purchase order"} quantity ({p.unit})
            <input
              name={"qty:" + p.sku}
              required
              type="number"
              min={packing ? 0 : 1}
            />
          </label>
          {!packing && (
            <>
              <label>
                Unit
                <input required name={"unit:" + p.sku} />
              </label>
              <label>
                Line total in USD
                <input required name={"sale:" + p.sku} />
              </label>
            </>
          )}
        </fieldset>
      ))}
      {packing && (
        <>
          {boxes.map((n) => (
            <fieldset key={n}>
              <legend>Carton {n}</legend>
              {["id", "net", "gross", "dimensions"].map((field) => (
                <label key={field}>
                  {field}
                  <input
                    required
                    name={n + ":" + field}
                    defaultValue={field === "id" ? "CT-" + n : ""}
                  />
                </label>
              ))}
              {products.map((p) => (
                <label key={p.sku}>
                  {p.sku} ({p.unit})
                  <input
                    type="number"
                    min="0"
                    defaultValue="0"
                    name={n + ":qty:" + p.sku}
                  />
                </label>
              ))}
              {boxes.length > 1 && (
                <button
                  type="button"
                  onClick={() => change(boxes.filter((x) => x !== n))}
                >
                  Remove carton
                </button>
              )}
            </fieldset>
          ))}
          <button
            type="button"
            onClick={() => change([...boxes, Math.max(...boxes) + 1])}
          >
            Add carton
          </button>
        </>
      )}
    </>
  );
}
export function productData(data: FormData) {
  const fields = Object.fromEntries(data);
  const codes = Object.keys(fields)
    .filter((k) => k.startsWith("qty:"))
    .map((k) => k.slice(4));
  if (!codes.length) return fields;
  const boxes = Object.keys(fields)
    .filter((k) => /^\d+:id$/.test(k))
    .map((k) => k.split(":")[0]);
  const quantities = (prefix: string) =>
    Object.fromEntries(
      codes
        .filter((s) => Number(fields[prefix + "qty:" + s]) > 0)
        .map((s) => [s, fields[prefix + "qty:" + s]]),
    );
  const common = Object.fromEntries(
    Object.entries(fields).filter(([k]) => !k.includes(":")),
  );
  if (!boxes.length)
    return {
      ...common,
      lines: Object.fromEntries(
        codes.map((s) => [
          s,
          {
            quantity: fields["qty:" + s],
            unit: fields["unit:" + s],
            sale: fields["sale:" + s],
          },
        ]),
      ),
    };
  return {
    ...common,
    invoice_lines: quantities(""),
    cartons: boxes.map((n) => ({
      id: fields[n + ":id"],
      net: fields[n + ":net"],
      gross: fields[n + ":gross"],
      dimensions: fields[n + ":dimensions"],
      contents: quantities(n + ":"),
    })),
  };
}
