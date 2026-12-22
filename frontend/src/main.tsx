import { Insights } from "./Insights";
import { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  api,
  pages,
  type Info,
  type Yearbook,
  type Page,
  type Actions,
  type Card,
} from "./api";
import "./style.css";
import "./reveals.css";
import { Home } from "./Home";
import { Activity } from "./Activity";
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
  const [year, setYear] = useState(current),
    [info, setInfo] = useState<Info>(),
    [err, setError] = useState(""),
    [busy, setBusy] = useState(false),
    [page, setPage] = useState<Page>("Home"),
    [index, setIndex] = useState(0),
    [story, setStory] = useState(false),
    [card, setCard] = useState<Card>(),
    [clip, setClip] = useState<{ key: string; name: string; focus?: number }>();
  async function sync(method = "GET") {
    setBusy(true);
    setError("");
    try {
      const path = "years/" + year;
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
      setInfo(await api<Info>(path));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  useEffect(() => {
    setInfo(undefined);
    sync();
  }, [year]);
  function go(p: Page, i = 0) {
    setPage(p);
    setIndex(i);
    window.scrollTo(0, 0);
  }
  const d = info?.data;
  const actions: Actions | null = d
    ? {
        d,
        go,
        share: setCard,
        replay: (key: string, name: string, focus?: number) =>
          setClip({ key, name, focus }),
      }
    : null;
  function updateYearbook(yearbook: Yearbook | null) {
    setInfo((prev) =>
      prev?.data && prev.data.id === d?.id
        ? { ...prev, data: { ...prev.data, yearbook } }
        : prev,
    );
  }
  const insights = info && d && (
    <Insights
      settings={page === "Settings"}
      openSettings={() => go("Settings")}
      openFriend={(slot) => go("People", slot)}
      changed={updateYearbook}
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
                setYear(Number(e.target.value));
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
              Snapshots contain names and statistics. Message text loads only
              when you open it.
            </p>
          </section>
        )}
        {actions && page === "Home" && (
          <Home key={actions.d.id} {...actions} play={() => setStory(true)}>
            {insights}
          </Home>
        )}
        {actions && page === "Activity" && (
          <Activity key={actions.d.id} {...actions} />
        )}
        {actions && (page === "People" || page === "Groups") && (
          <Explore
            changed={updateYearbook}
            {...actions}
            page={page}
            index={index}
          />
        )}
        {d && actions && (
          <>
            {story && (
              <Story
                {...actions}
                exit={() => setStory(false)}
                blocked={!!card || !!clip}
              />
            )}
            {card && (
              <Modal close={() => setCard(undefined)}>
                <Share card={card} year={year} />
              </Modal>
            )}
            {clip && (
              <Modal close={() => setClip(undefined)}>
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
createRoot(document.getElementById("root")!).render(<App />);
