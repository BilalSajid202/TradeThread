import type { PanelProps } from "./Actions";
import { useState } from "react";
export function Trade({ role, order: o, form }: PanelProps) {
  const [query, setQuery] = useState("");
  const rules = o.checklist ?? [];
  return (
    <>
      <h3>Evidence search</h3>
      <input
        aria-label="Search source text"
        placeholder="Find a phrase in this order"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
      />
      {query &&
        o.sources
          .filter((s) => s.text.toLowerCase().includes(query.toLowerCase()))
          .map((s) => (
            <blockquote key={s.id}>
              {s.text}
              <small>{s.id}</small>
            </blockquote>
          ))}
      {role === "Sales" &&
        form("Ask a reviewed question", "question", ["query"])}
      {o.answer && (
        <blockquote>
          {o.answer.text}
          <small>
            {o.answer.locator} {o.answer.edition}
          </small>
        </blockquote>
      )}
      {o.agreement && (
        <>
          <h3>Route checklist</h3>
          {!rules.length && <p>Unassessed · Release blocked</p>}
          {rules.map((i: any) => (
            <p key={i.id ?? i.sku}>
              {i.sku} · {i.id}
              {i.rule.name} · {i.valid ? "Verified" : "Blocked"}
              <small>
                {i.rule.locator} · Required through {i.rule.required_until}
              </small>
            </p>
          ))}
          {role === "Documentation" && (
            <>
              {form("Preview rule", "preview-rule", [
                ...(o.products
                  ? [["sku", Object.keys(o.products)] as [string, string[]]]
                  : []),
                "name",
                "jurisdiction",
                "event",
                "effective",
                "until",
                "required_until",
                "locator",
                "question",
                "answer",
              ])}
              {!!rules.length &&
                form("Certificate", "certificate", [
                  [
                    "rule",
                    rules.filter((i: any) => i.id).map((i: any) => i.id),
                  ],
                  "issuer",
                  "reference",
                  "issued",
                  "expires",
                  ["attachment", o.sources.map((s) => s.id)],
                ])}
              {form("Create invoice and packing samples", "samples", [])}
            </>
          )}
          {o.preview && <pre>{JSON.stringify(o.preview, null, 2)}</pre>}
          {role === "Reviewer" &&
            o.preview &&
            form("Publish synthetic rule", "publish-rule", [
              ["preview", [o.preview.id]],
            ])}
          {role === "Reviewer" &&
            !!rules.length &&
            form("Verify certificate", "verify-certificate", [
              ["rule", rules.filter((i: any) => i.id).map((i: any) => i.id)],
            ])}
          {role === "Reviewer" && !!rules.length && (
            <>
              {form("Withdraw edition", "withdraw-rule", [
                ["rule", rules.filter((i: any) => i.id).map((i: any) => i.id)],
                "reason",
              ])}
              {form("Restore as new edition", "restore-rule", [
                ["rule", rules.filter((i: any) => i.id).map((i: any) => i.id)],
                "reason",
              ])}
            </>
          )}
          {o.samples?.map((d: any) => (
            <p key={d.id}>
              <a href={"/api/v1/artifacts/" + d.id}>{d.kind}</a>
            </p>
          ))}
        </>
      )}
    </>
  );
}
