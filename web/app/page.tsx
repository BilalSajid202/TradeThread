"use client";
import { productData } from "./Products";
import { Collections } from "./Settlement";
import { Actions } from "./Actions";
import { useEffect, useState } from "react";
type User = { id: string; role: string };
export type Order = {
  risk?: { coverage: string; tasks: { owner: string; reason: string }[] };
  id: string;
  buyer: string;
  stage: string;
  version: number;
  note: string;
  sources: {
    manual?: boolean;
    boxes?: unknown[];
    id: string;
    text: string;
    hash: string;
    author: string;
  }[];
};
async function api(path: string, body?: object, key = crypto.randomUUID()) {
  const response = await fetch(
    "/api/v1/" + path,
    body
      ? {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "Idempotency-Key": key,
          },
          body: JSON.stringify(body),
        }
      : { cache: "no-store" },
  );
  if (!response.ok) throw Error((await response.json()).detail);
  return response.json();
}
export default function Home() {
  const [user, login] = useState<User>();
  const [orders, setOrders] = useState<Order[]>([]);
  const [filter, filterBy] = useState("");
  const [mine, onlyMine] = useState(false);
  const [selected, select] = useState("");
  const [status, report] = useState("");
  const [sync, setSync] = useState("Loading…");
  const [draft, edit] = useState<{ note: string; version: number }>();
  const [history, show] = useState<any[]>([]);
  const current = orders.find((o) => o.id === selected);
  function choose(id: string) {
    select(id);
    edit(undefined);
    show([]);
    report("");
  }
  useEffect(() => {
    if (!user) return;
    let active = true,
      sequence = 0;
    async function refresh() {
      const n = ++sequence;
      try {
        const data = await api("orders");
        if (active && n === sequence) {
          setOrders(data);
          setSync(
            "Synced " +
              new Date().toLocaleTimeString("en-GB", {
                timeZone: "Asia/Karachi",
              }) +
              " PKT",
          );
        }
      } catch (e) {
        if (active) setSync("Offline · " + String(e));
      }
    }
    const stream = new EventSource("/api/v1/events");
    stream.onmessage = refresh;
    stream.onerror = () => setSync("Reconnecting · checking every 30s");
    refresh();
    const timer = setInterval(refresh, 30000);
    return () => {
      active = false;
      clearInterval(timer);
      stream.close();
    };
  }, [user]);
  async function attempt(fn: () => Promise<void>) {
    try {
      report("Saving…");
      await fn();
    } catch (e) {
      report(String(e));
    }
  }
  const canEdit = user?.role === "Sales";
  return (
    <>
      <header>
        <b>◈ &nbsp; TradeThread</b>
        <span>Synthetic only</span>
        {user && (
          <button
            onClick={() =>
              attempt(async () => {
                await api("logout", {});
                login(undefined);
                setOrders([]);
                choose("");
              })
            }
          >
            Sign out
          </button>
        )}
      </header>
      <main>
        <p role="status">{status}</p>
        {!user ? (
          <form
            className="login"
            onSubmit={(e) => {
              e.preventDefault();
              const data = Object.fromEntries(new FormData(e.currentTarget));
              attempt(async () => {
                login(await api("login", data));
                report("");
              });
            }}
          >
            <small>EXPORT OPERATIONS</small>
            <h1>Sign in to your desk</h1>
            <label>
              Staff ID
              <input name="member" required defaultValue="sialkot-sara" />
            </label>
            <label>
              Password
              <input name="password" required type="password" />
            </label>
            <label>
              Authenticator code (staging)
              <input
                name="otp"
                inputMode="numeric"
                autoComplete="one-time-code"
                pattern="[0-9]{6}"
                maxLength={6}
              />
            </label>
            <button>Sign in</button>
          </form>
        ) : (
          <>
            <div className="row">
              <h1>Order desk</h1>
              <span>
                {user.id} · {user.role} · {sync}
              </span>
            </div>
            {user.role === "Finance" && <Collections />}
            <div className="grid">
              <aside>
                <label>
                  Find orders
                  <input
                    placeholder="Buyer, stage or ID"
                    value={filter}
                    onChange={(e) => filterBy(e.target.value)}
                  />
                </label>
                <label>
                  <input
                    type="checkbox"
                    style={{ display: "inline", width: "auto" }}
                    checked={mine}
                    onChange={(e) => onlyMine(e.target.checked)}
                  />{" "}
                  My tasks
                </label>
                {canEdit && (
                  <button onClick={() => choose("")}>＋ New enquiry</button>
                )}
                {!orders.length && <p>No enquiries yet</p>}
                {orders
                  .filter(
                    (o) =>
                      [o.id, o.buyer, o.stage]
                        .join(" ")
                        .toLowerCase()
                        .includes(filter.toLowerCase()) &&
                      (!mine ||
                        o.risk?.tasks.some((t) => t.owner === user.role)),
                  )
                  .map((o) => (
                    <button
                      key={o.id}
                      className={selected === o.id ? "active" : "item"}
                      onClick={() => {
                        if (!draft || confirm("Discard your note draft?"))
                          choose(o.id);
                      }}
                    >
                      {o.buyer}
                      <small>
                        {o.stage} · v{o.version}
                      </small>
                      <small>{o.risk?.tasks[0]?.owner}</small>
                    </button>
                  ))}
              </aside>
              {!current ? (
                canEdit ? (
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      const data = Object.fromEntries(
                        new FormData(e.currentTarget),
                      );
                      attempt(async () => {
                        const o = await api("enquiries", {
                          ...data,
                          version: 0,
                        });
                        setOrders((old) => [
                          o,
                          ...old.filter((i) => i.id !== o.id),
                        ]);
                        choose(o.id);
                        report("Enquiry saved");
                      });
                    }}
                  >
                    <h2>New enquiry</h2>
                    <label>
                      Buyer
                      <input required name="buyer" />
                    </label>
                    <label>
                      Original message
                      <textarea required name="source" />
                    </label>
                    <label>
                      Order note
                      <input required name="note" />
                    </label>
                    <button>Save enquiry</button>
                  </form>
                ) : (
                  <section>Select an enquiry</section>
                )
              ) : (
                <section>
                  <small>
                    {current.id} · v{current.version}
                  </small>
                  <h2>{current.buyer}</h2>
                  <label>
                    Order note
                    <textarea
                      readOnly={!canEdit}
                      value={draft?.note ?? current.note}
                      onChange={(e) =>
                        edit({
                          note: e.target.value,
                          version: draft?.version ?? current.version,
                        })
                      }
                    />
                  </label>
                  {draft && draft.version !== current.version && (
                    <p role="alert">
                      Newer revision available. Your draft is preserved. Latest
                      note — {current.note}
                    </p>
                  )}
                  {draft && (
                    <>
                      <button
                        onClick={() =>
                          attempt(async () => {
                            const saved = await api(
                              "orders/" + current.id + "/revisions",
                              draft,
                            );
                            setOrders((old) =>
                              old.map((o) => (o.id === saved.id ? saved : o)),
                            );
                            edit(undefined);
                            show([]);
                            report("Revision saved");
                          })
                        }
                      >
                        Save revision
                      </button>{" "}
                      <button onClick={() => edit(undefined)}>
                        Discard draft
                      </button>
                    </>
                  )}
                  <h3>Source evidence</h3>
                  {current.sources.map((s) => (
                    <blockquote key={s.id}>
                      {s.manual
                        ? "No readable text · Transcribe this source using Manual field."
                        : s.text}
                      {!!s.boxes?.length && (
                        <small>
                          OCR · {s.boxes.length} words · Review against the
                          original
                        </small>
                      )}
                      <small>
                        {s.author} · SHA-256 {s.hash}
                      </small>
                    </blockquote>
                  ))}
                  <button
                    onClick={() =>
                      attempt(async () => {
                        show(await api("orders/" + current.id + "/history"));
                        report("");
                      })
                    }
                  >
                    View history
                  </button>
                  {history.map((h) => (
                    <details key={h.version}>
                      <summary>
                        v{h.version} · {h.creator} · {h.created}
                      </summary>
                      <pre>
                        {JSON.stringify(JSON.parse(h.payload), null, 2)}
                      </pre>
                    </details>
                  ))}
                  <Actions
                    key={current.id}
                    order={current}
                    role={user.role}
                    save={(action, data) =>
                      attempt(async () => {
                        const path = "orders/" + current.id + "/" + action;
                        let saved: Order;
                        if (action === "files") {
                          data.set("version", String(current.version));
                          const res = await fetch("/api/v1/" + path, {
                            method: "POST",
                            body: data,
                            headers: { "Idempotency-Key": crypto.randomUUID() },
                          });
                          if (!res.ok) throw Error((await res.json()).detail);
                          saved = await res.json();
                        } else {
                          saved = await api(path, {
                            ...productData(data),
                            version: current.version,
                            confirmed: data.get("confirmed") === "yes",
                          });
                        }
                        setOrders((old) =>
                          old.map((o) => (o.id === saved.id ? saved : o)),
                        );
                        show([]);
                        report("Saved revision " + saved.version);
                      })
                    }
                  />
                </section>
              )}
            </div>
          </>
        )}
      </main>
    </>
  );
}
