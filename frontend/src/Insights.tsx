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
  sponsor?: string;
  spent: number;
  runLimit: number;
  hasCache: boolean;
  limit: number;
  result: Result | null;
};
type Preview = {
  approval: string;
  samples: Record<
    string,
    { excerpts: number; messages: number; cached: boolean }
  >;
  reserve: number;
  blocked: boolean;
  requests: { label: string; messages: { role: string; content: string }[] }[];
  cached: boolean;
};

export function Insights({
  d,
  demo,
  changed,
  openFriend,
  settings,
  openSettings,
}: {
  settings: boolean;
  openSettings: () => void;
  openFriend: (slot: number) => void;
  d: Data;
  demo: boolean;
  changed: (book: Yearbook | null) => void;
}) {
  const path = "years/" + d.year + "/" + d.id + "/ai";
  const [editing, setEditing] = useState(false);
  const [status, setStatus] = useState<Status>(),
    [balance, setBalance] = useState<{
      spent: number;
      limit: number;
      reserve: number;
    }>(),
    [preview, setPreview] = useState<Preview>(),
    [includeDMs, include] = useState(true),
    [friends, pick] = useState<number[]>(() =>
      d.friends.slice(0, 5).map((_, i) => i),
    ),
    [busy, wait] = useState(false),
    [err, error] = useState("");
  const conversations = !!d.sampleLimit && includeDMs && friends.length > 0;
  async function load() {
    setStatus(await api<Status>(path));
  }
  useEffect(() => {
    load().catch((e) => error(e.message));
  }, [path]);
  async function run(
    action: "preview" | "generate" | "delete" | "check" | "balance",
  ) {
    wait(true);
    error("");
    try {
      if (action === "balance")
        setBalance(
          await api<{ spent: number; limit: number; reserve: number }>(
            path + "/balance",
            "POST",
            "{}",
          ),
        );
      if (action === "preview")
        setPreview(
          await api<Preview>(
            path + "/preview",
            "POST",
            JSON.stringify({ friends, conversations }),
          ),
        );
      if (action === "generate" && preview) {
        setBalance(undefined);
        setPreview(undefined);
        const result = await api<Result>(
          path + "/generate",
          "POST",
          JSON.stringify({
            approval: preview.approval,
            friends,
            confirmed: true,
            conversations,
          }),
        );
        setEditing(false);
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
  const form = !settings && status && (!status.result || editing);
  const blocked = preview?.blocked;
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
          {!settings && !editing && status.result && (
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
              {Object.values(status.result.yearbook?.friendships ?? {}).some(
                (f) => !f.yourPersonality,
              ) && (
                <p>
                  This saved yearbook uses the previous format. Generate again
                  for expanded friendship reports.
                </p>
              )}
              <div className="flex flex-wrap gap-2 my-3">
                {Object.keys(status.result.yearbook?.friendships ?? {})
                  .slice(0, 5)
                  .map((slot) => (
                    <button
                      className="soft"
                      key={slot}
                      onClick={() => openFriend(Number(slot))}
                    >
                      View {d.friends[Number(slot)].name} →
                    </button>
                  ))}
              </div>
              <button
                className="soft"
                disabled={busy}
                onClick={() => setEditing(true)}
              >
                Regenerate
              </button>
            </article>
          )}
          {status.sponsor && (settings || form) && (
            <article>
              <h3>Sponsored yearbook</h3>
              <p>
                Approved prompts and results pass through{" "}
                <b>{status.sponsor}</b>. Its operator can read them. Only send
                conversations you trust this sponsor to handle.
              </p>
              {settings && (
                <>
                  <p>
                    Your invite has $0.10 total across devices and years. Each
                    call needs about $0.01372 available before it starts.
                  </p>
                  <button
                    className="soft"
                    disabled={busy}
                    onClick={() => run("balance")}
                  >
                    Check invite balance
                  </button>
                  {balance && (
                    <p>
                      ${Math.max(0, balance.limit - balance.spent).toFixed(5)}{" "}
                      available · ${balance.spent.toFixed(5)} used or reserved
                    </p>
                  )}
                </>
              )}
            </article>
          )}
          {settings && (
            <>
              {status.result && (
                <button disabled={busy} onClick={() => run("delete")}>
                  Delete AI results and cache
                </button>
              )}
              <p>
                Local usage including reservations{" "}
                <b>
                  ${status.spent.toFixed(5)} of ${status.limit}
                </b>{" "}
                for {d.year}. Each run is capped at ${status.runLimit} in
                estimated costs. Unconfirmed requests keep their reservation.
              </p>
              {status.hasCache && !status.result && (
                <button
                  className="soft"
                  disabled={busy}
                  onClick={() => run("delete")}
                >
                  Clear saved analyses
                </button>
              )}
              {!status.configured && (
                <p>
                  With an invite run{" "}
                  <code>.venv/bin/python setup_invite.py</code>. For your own
                  key run <code>.venv/bin/python setup_fireworks.py</code> in
                  the project folder.{" "}
                  <button className="soft" onClick={() => run("check")}>
                    Check key
                  </button>
                </p>
              )}
            </>
          )}
        </>
      )}
      {form && (
        <>
          {editing && (
            <button
              className="soft"
              disabled={busy}
              onClick={() => {
                setPreview(undefined);
                setEditing(false);
              }}
            >
              Back to results
            </button>
          )}
          {!status.configured && (
            <p>
              Preview locally for free. To generate,{" "}
              <button className="underline" onClick={openSettings}>
                set up AI in Settings
              </button>
              .
            </p>
          )}
          <p>
            Choose up to five friends. Uncheck one to swap in someone else. Each
            friend’s request includes their display name, even with
            conversations off. The final call receives all selected names,
            friendship summaries and your stats. Unchanged analyses are reused.
            Look for moments in People and your portrait in Activity. DM samples
            contain unredacted text, timestamps and reactions. Fireworks may
            cache prompts for up to 24 hours. Only include conversations you
            have permission to share.
          </p>
          <fieldset disabled={busy}>
            {friends.length > 0 &&
              (d.sampleLimit ? (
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
                      ? "Up to 2,000 texts per friend, including the full year for shorter chats when space allows. Long messages may be shortened."
                      : "Only statistics for friends. Text-based moments are off."}
                  </p>
                </>
              ) : (
                <p>
                  Refresh Wrapped in Settings for 2,000-message samples and new
                  DM highlights. This snapshot supports friend statistics only.
                </p>
              ))}
            {d.friends.length > 0 && (
              <details>
                <summary>
                  Friendship stories · {friends.length} of 5 selected
                </summary>
                <button
                  type="button"
                  className="soft"
                  onClick={() => {
                    setPreview(undefined);
                    pick(
                      friends.length
                        ? []
                        : d.friends.slice(0, 5).map((_, i) => i),
                    );
                  }}
                >
                  {friends.length ? "Clear selection" : "Select top five"}
                </button>
                {d.friends.map((f, i) => (
                  <label key={i}>
                    <input
                      type="checkbox"
                      checked={friends.includes(i)}
                      disabled={friends.length >= 5 && !friends.includes(i)}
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
                    Refresh Wrapped for month-by-month timelines. Refreshing
                    hides the previous AI result.
                  </p>
                )}
              </details>
            )}
            {!preview ? (
              <button className="soft" onClick={() => run("preview")}>
                Preview locally
              </button>
            ) : (
              <>
                <h3>
                  {preview.requests.length} new calls · up to $
                  {preview.reserve.toFixed(5)}
                </h3>
                <ul>
                  {Object.entries(preview.samples).map(([slot, counts]) => (
                    <li key={slot}>
                      <b>{d.friends[Number(slot)].name}</b> ·{" "}
                      {counts.cached ? "Saved" : "New"} ·{" "}
                      {counts.messages
                        ? counts.messages.toLocaleString() +
                          " messages in " +
                          counts.excerpts +
                          " excerpts"
                        : "Stats only"}
                    </li>
                  ))}
                </ul>
                {!preview.cached && (
                  <p>
                    Review the requests below. The final prompt will replace
                    pending summaries with the new titles, stories, personality
                    profiles, dynamics and roasts.
                  </p>
                )}
                {preview.requests.map(({ label, messages }) => (
                  <details key={label}>
                    <summary>
                      {label.startsWith("Friend ")
                        ? d.friends[Number(label.slice(7))].name
                        : label}{" "}
                      · View prompt
                    </summary>
                    <pre>
                      {messages
                        .map(
                          (m) =>
                            m.role.toUpperCase() +
                            "\n" +
                            (m.role === "user"
                              ? JSON.stringify(JSON.parse(m.content), null, 2)
                              : m.content),
                        )
                        .join("\n\n")}
                    </pre>
                  </details>
                ))}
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
                    : status?.sponsor
                      ? "Send via sponsor & generate"
                      : "Send to Fireworks & generate"}
                </button>
                <button className="soft" onClick={() => setPreview(undefined)}>
                  Cancel
                </button>
              </>
            )}
          </fieldset>
        </>
      )}
      {busy && (
        <p role="status">
          Working… Completed analyses are saved as we go. Large selections can
          take a few minutes.
        </p>
      )}
      {err && <p role="alert">{err}</p>}
    </section>
  );
}
