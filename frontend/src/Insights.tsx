import { useState, useEffect } from "react";
import { api, type Data } from "./api";

type Result = { text: string; inputs: number; outputs: number; cost: number };
type Status = {
  configured: boolean;
  spent: number;
  reserve: number;
  limit: number;
  result: Result | null;
};
type Preview = {
  approval: string;
  messages: { role: string; content: string }[];
  cached: boolean;
};

export function Insights({ d, demo }: { d: Data; demo: boolean }) {
  const path = "years/" + d.year + "/" + d.id + "/ai";
  const [status, setStatus] = useState<Status>(),
    [preview, setPreview] = useState<Preview>(),
    [selected, select] = useState<string[]>([]),
    [busy, wait] = useState(false),
    [err, error] = useState("");
  async function load() {
    setStatus(await api<Status>(path));
  }
  useEffect(() => {
    load().catch((e) => error(e.message));
  }, [path]);
  async function run(action: "preview" | "generate" | "delete" | "check") {
    wait(true);
    error("");
    try {
      if (action === "preview")
        setPreview(
          await api<Preview>(
            path + "/preview",
            "POST",
            JSON.stringify({ clips: selected }),
          ),
        );
      if (action === "generate" && preview) {
        setPreview(undefined);
        await api(
          path + "/generate",
          "POST",
          JSON.stringify({
            clips: selected,
            approval: preview.approval,
            confirmed: true,
          }),
        );
      }
      if (action === "delete") {
        await api(path, "DELETE");
        setPreview(undefined);
      }
    } catch (e) {
      error((e as Error).message);
    } finally {
      try {
        await load();
      } catch (e) {
        error((e as Error).message);
      }
      wait(false);
    }
  }
  const blocked = status && status.spent + status.reserve > status.limit;
  return (
    <section className="insights">
      <small>OPTIONAL　 /　 FIREWORKS AI</small>
      <h2>Roast my year</h2>
      <p>
        Nemotron Lightning · {demo ? "Fictional data" : "Personal recap"} · Mac
        only
      </p>
      {status && (
        <>
          {status.result && (
            <article>
              <h3>Your year in review</h3>
              <p className="whitespace-pre-wrap wrap-anywhere">
                {status.result.text}
              </p>
              <small>
                {status.result.inputs.toLocaleString()} input ·{" "}
                {status.result.outputs.toLocaleString()} output tokens · ~$
                {status.result.cost.toFixed(6)}
              </small>
              <div>
                <button disabled={busy} onClick={() => run("delete")}>
                  Delete insight
                </button>
              </div>
            </article>
          )}
          <p>
            Used or reserved{" "}
            <b>
              ${status.spent.toFixed(5)} of ${status.limit}
            </b>{" "}
            for {d.year}. Up to ${status.reserve.toFixed(5)} reserved per
            request at published rates. Unconfirmed requests keep their
            reservation.
          </p>
          {!status.configured && (
            <p>
              Run <code>.venv/bin/python setup_fireworks.py</code> in the
              project folder.{" "}
              <button className="soft" onClick={() => run("check")}>
                Check key
              </button>
            </p>
          )}
        </>
      )}
      <p>
        Start with stats only or add private moments. Selected clips can include
        names, times and up to 200 messages each. Fireworks may cache prompts
        for up to 24 hours. Only include conversations you have permission to
        share.
      </p>
      <fieldset disabled={busy}>
        <details>
          <summary>Choose moments · {selected.length} selected</summary>
          {d.moments?.map((m) => (
            <label key={m.id}>
              <input
                type="checkbox"
                checked={selected.includes(m.id)}
                onChange={(e) => {
                  setPreview(undefined);
                  select(
                    e.target.checked
                      ? [...selected, m.id]
                      : selected.filter((k) => k !== m.id),
                  );
                }}
              />{" "}
              {m.kind} · {m.chat} · {m.date}
            </label>
          ))}
          {!d.moments?.length && <p>No highlights in this snapshot.</p>}
        </details>
        {!preview ? (
          <button className="soft" onClick={() => run("preview")}>
            Preview locally
          </button>
        ) : (
          <>
            <h3>Review the exact prompt</h3>
            <pre>
              {preview.messages
                .map((m) => m.role.toUpperCase() + "\n" + m.content)
                .join("\n\n")}
            </pre>
            {blocked && !preview.cached && (
              <p>There isn’t enough budget left for another request.</p>
            )}
            <button
              className="primary"
              disabled={!preview.cached && (!status?.configured || blocked)}
              onClick={() => run("generate")}
            >
              {preview.cached
                ? "Use saved result · free"
                : "Send to Fireworks & generate"}
            </button>
            <button className="soft" onClick={() => setPreview(undefined)}>
              Cancel
            </button>
          </>
        )}
      </fieldset>
      {busy && <p role="status">Working…</p>}
      {err && <p role="alert">{err}</p>}
    </section>
  );
}
