import { useState, useEffect, useRef } from "react";
import {
  api,
  generateYearbook,
  type Data,
  type Yearbook,
  type YearbookStatus,
  type InviteBalance,
  type YearbookSelection,
} from "./api";
function topFive(d: Data) {
  return d.friends.slice(0, 5).map((_, i) => i);
}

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
  const [selection, setSelection] = useState<YearbookSelection>(() => {
    const previous = d.yearbook?.friendships;
    return {
      friends: previous ? Object.keys(previous).map(Number) : topFive(d),
      conversations:
        !!d.sampleLimit &&
        (!previous || Object.values(previous).some((f) => !!f.sources)),
    };
  });
  const [editing, setEditing] = useState(false);
  const [status, setStatus] = useState<YearbookStatus>(),
    [balance, setBalance] = useState<InviteBalance>(),
    [busy, setBusy] = useState(false),
    [err, setError] = useState("");
  const alert = useRef<HTMLParagraphElement>(null);
  useEffect(() => {
    if (err) alert.current?.scrollIntoView({ block: "nearest" });
  }, [err]);
  async function load() {
    setStatus(await api<YearbookStatus>(path));
  }
  useEffect(() => {
    load().catch((e) => setError(e.message));
  }, [path]);
  async function run(action: "delete" | "check" | "balance" | "generate") {
    setBusy(true);
    setError("");
    try {
      if (action === "balance")
        setBalance(await api<InviteBalance>(path + "/balance", "POST", "{}"));
      if (action === "generate" && status) {
        const result = await generateYearbook(path, status, {
          friends: selection.friends,
          conversations:
            selection.conversations && selection.friends.length > 0,
        });
        setEditing(false);
        changed(result.yearbook ?? null);
      }
      if (action === "delete") {
        await api(path, "DELETE");
        changed(null);
      }
    } catch (e) {
      setError((e as Error).message);
    } finally {
      try {
        await load();
      } catch (e) {
        setError((e as Error).message);
      }
      setBusy(false);
    }
  }
  const showForm = !settings && (!status?.result || editing);

  return (
    <section className="insights">
      <small>OPTIONAL　 /　 FIREWORKS AI</small>
      <h2>My AI yearbook</h2>
      <p>
        {settings && "Nemotron Lightning · "}
        {demo ? "Fictional data" : "Personal recap"} · Mac only
      </p>
      {status && (
        <>
          {!settings && !editing && status.result && (
            <article>
              <h3>Your year in review</h3>
              <p className="whitespace-pre-wrap wrap-anywhere">
                {status.result.yearbook?.roast ||
                  status.result.yearbook?.description ||
                  status.result.text}
              </p>
              {Object.values(status.result.yearbook?.friendships ?? {}).some(
                (f) => f.yourPersonality === undefined,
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
          {status.sponsor && (settings || showForm) && (
            <article>
              <h3>Sponsored yearbook</h3>
              <p>
                Your requests and results pass through <b>{status.sponsor}</b>.
                Its operator can read them. Only send conversations you trust
                this sponsor to handle.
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
      {showForm && status && (
        <>
          {editing && (
            <button
              className="soft"
              disabled={busy}
              onClick={() => {
                setEditing(false);
              }}
            >
              Back to results
            </button>
          )}
          {!status.configured && (
            <p>
              To generate a new yearbook,{" "}
              <button className="underline" onClick={openSettings}>
                set up AI in Settings
              </button>
              .
            </p>
          )}
          <YearbookForm
            d={d}
            busy={busy}
            available={status.configured || status.hasCache}
            selection={selection}
            onChange={setSelection}
            onGenerate={() => run("generate")}
          />
        </>
      )}
      {busy && (
        <p role="status">
          {settings
            ? "Working…"
            : "Saving each friendship as it finishes. This can take a few minutes."}
        </p>
      )}
      {err && (
        <p
          ref={alert}
          role="alert"
          className="rounded-xl bg-red-950 p-3 text-red-100"
        >
          {err}
        </p>
      )}
    </section>
  );
}

function YearbookForm({
  d,
  busy,
  available,
  selection,
  onChange,
  onGenerate,
}: {
  d: Data;
  busy: boolean;
  available: boolean;
  selection: YearbookSelection;
  onChange: (selection: YearbookSelection) => void;
  onGenerate: () => void;
}) {
  const { friends, conversations } = selection;
  function setFriends(friends: number[]) {
    onChange({ ...selection, friends });
  }
  return (
    <>
      <p>
        Choose up to five friends. Generating sends selected names, statistics
        and friendship summaries to Fireworks. Saved analyses are reused.
      </p>
      <fieldset disabled={busy}>
        {friends.length > 0 &&
          (d.sampleLimit ? (
            <>
              <label>
                <input
                  type="checkbox"
                  checked={conversations}
                  onChange={(e) => {
                    onChange({ ...selection, conversations: e.target.checked });
                  }}
                />{" "}
                Include conversations with selected friends
              </label>
              <p>
                {conversations
                  ? "Fireworks also receives up to 2,000 unredacted texts per friend, including timestamps and reactions. Only share conversations with permission."
                  : "Only statistics for friends. Text-based moments are off."}
              </p>
            </>
          ) : (
            <p>
              Refresh Wrapped in Settings for 2,000-message samples and new DM
              highlights. This snapshot supports friend statistics only.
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
                setFriends(friends.length ? [] : topFive(d));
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
                    setFriends(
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
        <p>Fireworks may cache requests for up to 24 hours.</p>
        <button className="primary" onClick={onGenerate} disabled={!available}>
          {busy ? "Generating…" : "Generate AI Yearbook"}
        </button>
      </fieldset>
    </>
  );
}
