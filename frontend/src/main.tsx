import { Insights } from "./Insights";
import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  api,
  num,
  pages,
  type Info,
  type Page,
  type Actions,
  type Card,
} from "./api";
import "./style.css";
import { Explore } from "./Explore";
import { Story } from "./Story";
import { Modal, Replay, Share } from "./Media";

const paths = [
  "M3 10L12 3 21 10V21H15V14H9V21H3Z",
  "M16 21V19a7 6 0 00-14 0v2M9 3a4 4 0 100 8 4 4 0 000-8M16 4q7 4 0 7M18 14q4 1 4 6",
  "M3 4H21V17H10L4 21V17H3ZM7 10H7.2M12 10H12.2M17 10H17.2",
  "M4 20V11M10 20V4M16 20V8M22 20V14",
  "M3 7H8M13 7H21M3 17H12M17 17H21M8 4H13V10H8ZM12 14H17V20H12Z",
];
function Icon({ i }: { i: number }) {
  return (
    <svg
      viewBox="0 0 24 24"
      width="21"
      height="21"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.9"
      strokeLinejoin="round"
      strokeLinecap="round"
    >
      <path d={paths[i]} />
    </svg>
  );
}
const current = new Date().getFullYear();
function App() {
  const [year, Y] = useState(current),
    [info, I] = useState<Info>(),
    [err, E] = useState(""),
    [busy, B] = useState(false),
    [page, P] = useState<Page>("Home"),
    [index, X] = useState(0),
    [story, S] = useState(false),
    [card, C] = useState<Card>(),
    [clip, R] = useState<{ key: string; name: string; focus?: number }>();
  async function sync(method = "GET") {
    B(true);
    E("");
    try {
      let path = "years/" + year;
      if (method === "POST") await api(path + "/refresh", "POST");
      if (
        method === "DELETE" &&
        confirm(
          "Delete the saved statistics for " +
            year +
            "? Messages will stay intact.",
        )
      )
        await api(path, "DELETE");
      I(await api<Info>(path));
    } catch (e) {
      E((e as Error).message);
    } finally {
      B(false);
    }
  }
  useEffect(() => {
    I(undefined);
    sync();
  }, [year]);
  function go(p: Page, i = 0) {
    P(p);
    X(i);
    window.scrollTo(0, 0);
  }
  const d = info?.data;
  const actions = d
    ? {
        d,
        go,
        share: C,
        replay: (key: string, name: string, focus?: number) =>
          R({ key, name, focus }),
      }
    : null;
  const insights = info && d && (
    <Insights
      settings={page === "Settings"}
      openSettings={() => go("Settings")}
      openFriend={(slot) => go("People", slot)}
      changed={(yearbook) =>
        I((prev) =>
          prev?.data?.id === d.id
            ? { ...prev, data: { ...prev.data, yearbook } }
            : prev,
        )
      }
      key={d.id}
      d={d}
      demo={info.demo}
    />
  );
  return (
    <div className="shell">
      <nav>
        <div className="brand">
          <i>•••</i>Left on Read
        </div>
        {pages.map((p, i) => (
          <button key={p} aria-current={page === p} onClick={() => go(p)}>
            <Icon i={i} />
            {p}
          </button>
        ))}
        <small>{info?.demo ? "Fictional demo" : "Private • Local"}</small>
      </nav>
      <main>
        <header>
          <h2>{page === "Home" ? "Your recap" : page}</h2>
          <div className="flex gap-3 items-center">
            <small>{info?.demo ? "Demo" : "On this Mac"}</small>
            <select
              aria-label="Year"
              disabled={busy}
              value={year}
              onChange={(e) => {
                go("Home");
                Y(Number(e.target.value));
              }}
            >
              {Array.from({ length: current - 2006 }, (_, i) => (
                <option key={i}>{current - i}</option>
              ))}
            </select>
          </div>
        </header>
        {err && (
          <div role="alert">
            {err} <button onClick={() => sync()}>Retry</button>
          </div>
        )}
        {d && !d.firstReply && (
          <p>
            New personalities and moments available. Refresh Wrapped in Settings
            on your Mac.
          </p>
        )}{" "}
        {busy && <p role="status">Gathering your year…</p>}
        {(page === "Settings" || !d) && info && (
          <section>
            <h2>{d ? "Saved recap" : "Make your recap"}</h2>
            <p>
              {d
                ? "Updated " + d.updated + " · " + d.coverage
                : "Choose a year and generate your recap on the Mac."}
            </p>
            <button
              className="primary"
              disabled={busy}
              onClick={() => sync("POST")}
            >
              {d ? "Refresh Wrapped" : "Generate Wrapped"}
            </button>{" "}
            {d && !info.demo && (
              <button disabled={busy} onClick={() => sync("DELETE")}>
                Delete snapshot
              </button>
            )}
            <p>
              Snapshots contain names and statistics. Replay text loads only
              when you open it.
            </p>
          </section>
        )}
        {d && actions && page !== "Settings" && (
          <>
            {page === "Home" ? (
              <Home key={d.id} {...actions} play={() => S(true)}>
                {insights}
              </Home>
            ) : (
              <Explore {...actions} page={page} index={index} />
            )}
          </>
        )}
        {d && actions && (
          <>
            {story && (
              <Story
                {...actions}
                exit={() => S(false)}
                blocked={!!card || !!clip}
              />
            )}
            {card && (
              <Modal close={() => C(undefined)}>
                <Share card={card} year={year} />
              </Modal>
            )}
            {clip && (
              <Modal close={() => R(undefined)}>
                <Replay d={d} clip={clip} />
              </Modal>
            )}
          </>
        )}
        {page === "Settings" && insights}
      </main>
    </div>
  );
}
function Home({
  d,
  go,
  play,
  share,
  children,
}: Actions & { play: () => void; children: React.ReactNode }) {
  const [expanded, setExpanded] = useState<boolean>();
  return (
    <>
      <div className="hero">
        <div className="art" aria-hidden="true">
          <div className="rings">
            {Array.from({ length: 18 }, (_, i) => (
              <i key={i} style={{ transform: "rotate(" + i * 8 + "deg)" }} />
            ))}
          </div>
          <div className="chat">•••</div>
          <div className="heart">♥</div>
          <strong>✦</strong>
        </div>
        <div className="relative">
          <div className="kicker">iMESSAGE　 /　 {d.year}</div>
          <h1>
            Your year
            <br />
            in <em>texts.</em>
          </h1>
          <p>{num(d.count)} messages. One wild scroll.</p>
          <div className="flex flex-wrap gap-3">
            <button className="primary" onClick={play}>
              ▶　Play Wrapped
            </button>
            <button
              className="primary yearbook-toggle"
              aria-expanded={!!expanded}
              aria-controls="home-yearbook"
              onClick={() => setExpanded(!expanded)}
            >
              <span aria-hidden="true">✦ </span>
              {d.yearbook ? "View AI Yearbook" : "AI Yearbook"}
            </button>
          </div>
        </div>
      </div>
      <div id="home-yearbook" hidden={!expanded}>
        {expanded !== undefined && children}
      </div>
      <div className="heading">
        <h2>At a glance</h2>
        <small>{d.coverage}</small>
      </div>
      <div className="grid3">
        {[
          ["Sent", num(d.sent)],
          ["Received", num(d.count - d.sent)],
          [
            d.firstReply ? "First reply" : "Median reply",
            d.firstReply ?? d.reply,
          ],
        ].map(([k, v], i) => (
          <button className="stat" key={k} onClick={() => go("Activity")}>
            <small>
              {k} <span>↗</span>
            </small>
            <b>{v}</b>
          </button>
        ))}
      </div>
      <div className="heading">
        <h2>Your inner circle</h2>
        <button onClick={() => go("People")}>All people →</button>
      </div>
      <section>
        {d.friends.slice(0, 5).map((f, i) => (
          <button className="row" key={i} onClick={() => go("People", i)}>
            <small>0{i + 1}</small>
            <Avatar name={f.name} i={i} />
            <b>{f.name}</b>
            <small>{num(f.count)} texts　›</small>
          </button>
        ))}
      </section>
      <button
        className="soft mt-4"
        onClick={() =>
          share({
            title: d.title,
            value: num(d.count),
            caption: "messages · " + d.days + " active days",
          })
        }
      >
        Share my recap ↗
      </button>
    </>
  );
}
export function Avatar({ name, i }: { name: string; i: number }) {
  return (
    <i
      className="avatar"
      style={{
        background: ["#c6f678", "#aba0fe", "#ffa4cb", "#95dbea", "#ffbe74"][
          i % 5
        ],
      }}
    >
      {Array.from(name)[0]}
    </i>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
