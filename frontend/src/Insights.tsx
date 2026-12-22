import { useState, useEffect } from "react";
import { api, type Data, type Yearbook } from "./api";

type Result = {
  text?: string;
  yearbook?: Yearbook;
  inputs: number;
  outputs: number;
  cost: number;
};
type Status = {
  configured: boolean;
  spent: number;
  reserve: number;
  limit: number;
  result: Result | null;
};
type Preview = {
  approval: string;
  samples: Record<string, { excerpts: number; messages: number }>;
  messages: { role: string; content: string }[];
  cached: boolean;
};

export function Insights({
  d,
  demo,
  changed,
}: {
  d: Data;
  demo: boolean;
  changed: (book: Yearbook | null) => void;
}) {
  const path = "years/" + d.year + "/" + d.id + "/ai";
  const [status, setStatus] = useState<Status>(),
    [preview, setPreview] = useState<Preview>(),
    [includeDMs, include] = useState(true),
    [selected, select] = useState<string[]>([]),
    [friends, pick] = useState<number[]>(() =>
      d.friends.slice(0, 5).map((_, i) => i),
    ),
    [busy, wait] = useState(false),
    [err, error] = useState("");
  const conversations =
    !!d.conversationSamples && includeDMs && friends.length > 0;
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
            JSON.stringify({ clips: selected, friends, conversations }),
          ),
        );
      if (action === "generate" && preview) {
        setPreview(undefined);
        const result = await api<Result>(
          path + "/generate",
          "POST",
          JSON.stringify({
            clips: selected,
            approval: preview.approval,
            friends,
            confirmed: true,
            conversations,
          }),
        );
        changed(result.yearbook ?? null);
      }
      if (action === "delete") {
        await api(path, "DELETE");
        changed(null);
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
      <h2>My AI yearbook</h2>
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
                {status.result.yearbook?.roast ?? status.result.text}
              </p>
              <small>
                {status.result.inputs.toLocaleString()} input ·{" "}
                {status.result.outputs.toLocaleString()} output tokens · ~$
                {status.result.cost.toFixed(6)}
              </small>
              <div>
                <button disabled={busy} onClick={() => run("delete")}>
                  Delete AI results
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
        Generate your texting personality, a roast and stories for selected
        friends. Find them in Wrapped, Activity and People. A new generation
        replaces the previous set. Friend slots are numbered. Conversation
        samples include unredacted text, timestamps and reactions. Extra moments
        can also include chat and sender names. Fireworks may cache prompts for
        up to 24 hours. Only include conversations you have permission to share.
      </p>
      <fieldset disabled={busy}>
        {friends.length > 0 &&
          (d.conversationSamples ? (
            <>
              <label>
                <input
                  type="checkbox"
                  checked={includeDMs}
                  onChange={(e) => {
                    setPreview(undefined);
                    include(e.target.checked);
                  }}
                />{" "}
                Include conversations with selected friends
              </label>
              <p>
                {conversations
                  ? "Up to 1,000 messages across 12 DM excerpts per friend. Long messages are shortened. Preview the exact text locally before sending."
                  : "Only statistics for friends. Extra moments below still include text."}
              </p>
            </>
          ) : (
            <p>
              Refresh Wrapped in Settings to sample conversations. This snapshot
              supports friend statistics only.
            </p>
          ))}
        {d.friends.length > 0 && (
          <details>
            <summary>Friendship stories · {friends.length} selected</summary>
            <button
              type="button"
              className="soft"
              onClick={() => {
                setPreview(undefined);
                pick(
                  friends.length === d.friends.length
                    ? []
                    : d.friends.map((_, i) => i),
                );
              }}
            >
              {friends.length === d.friends.length
                ? "Clear selection"
                : "Select all"}
            </button>
            {d.friends.map((f, i) => (
              <label key={i}>
                <input
                  type="checkbox"
                  checked={friends.includes(i)}
                  onChange={(e) => {
                    setPreview(undefined);
                    pick(
                      e.target.checked
                        ? [...friends, i]
                        : friends.filter((x) => x !== i),
                    );
                  }}
                />{" "}
                {f.name}
              </label>
            ))}
            {!d.friends[0].monthly && (
              <p>
                Refresh Wrapped for month-by-month timelines. Refreshing hides
                the previous AI result.
              </p>
            )}
          </details>
        )}
        <details>
          <summary>Choose extra moments · {selected.length} selected</summary>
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
            {conversations && (
              <>
                <h3>Conversation samples</h3>
                <ul>
                  {Object.entries(preview.samples).map(([slot, counts]) => (
                    <li key={slot}>
                      {d.friends[Number(slot)].name} · slot {slot} ·{" "}
                      {counts.messages
                        ? counts.excerpts +
                          " excerpts · " +
                          counts.messages +
                          " messages"
                        : "No additional text available"}
                    </li>
                  ))}
                </ul>
              </>
            )}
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
      {busy && (
        <p role="status">
          Working… Longer recaps can take a couple of minutes.
        </p>
      )}
      {err && <p role="alert">{err}</p>}
    </section>
  );
}
