import { useState } from "react";
import {
  api,
  type Actions,
  type Yearbook,
  type Friend,
  type FriendStory,
  type Line,
  type PickKind,
} from "./api";
export function Portrait({ book }: { book: Yearbook }) {
  return (
    <section className="yearbook">
      <small>✦　AI PERSONALITY</small>
      <h2>{book.personality}</h2>
      <p>{book.description}</p>
      <blockquote>{book.roast}</blockquote>
    </section>
  );
}
export function Friendship({
  story,
  friend,
  slot,
  replay,
  year,
  sid,
}: {
  year: number;
  sid: string;
  story: FriendStory;
  slot: number;
  replay: Actions["replay"];
  friend: Friend;
}) {
  const months = friend.monthly;
  return (
    <section className="yearbook duo">
      <small>✦　AI FRIENDSHIP STORY</small>
      <h2>{story.title}</h2>
      <p>{story.story}</p>

      {months && (
        <div className="timeline">
          {months.map((n, i) => {
            const label =
              new Date(2000, i, 1).toLocaleString("en-US", { month: "short" }) +
              " · " +
              n +
              " texts";
            return (
              <div key={i} title={label} aria-label={label}>
                <div
                  style={{
                    height:
                      Math.round((62 * n) / Math.max(1, ...months)) + "px",
                  }}
                />
                {"JFMAMJJASOND"[i]}
              </div>
            );
          })}
        </div>
      )}
      {story.dynamic && (
        <>
          <small>Your dynamic</small>
          <p>{story.dynamic}</p>
        </>
      )}
      {story.yourPersonality && (
        <div className="duo-profiles">
          <div>
            <small>You</small>
            <p>{story.yourPersonality}</p>
          </div>
          <div>
            <small>{friend.name}</small>
            <p>{story.theirPersonality}</p>
          </div>
        </div>
      )}
      <small>Duo roast</small>
      <blockquote>{story.roast}</blockquote>
      {story.sources &&
        sections.map(([title, category]) => {
          const keys = ([category, `${category}2`] as const).filter(
            (key) => story[key] && story.sources?.[key],
          );
          if (!keys.length && !story.yourPersonality) return null;
          return (
            <div className="duo-moment" key={category}>
              <small>✦ {title}</small>
              {!keys.length && (
                <p className="no-match">No matching exchange in this sample.</p>
              )}
              {keys.map((key) => {
                const source = story.sources![key];
                const id = "ai-" + slot + "-" + key;
                return (
                  <div key={key} className="duo-pick">
                    <p>
                      {category === "quote"
                        ? source.mine
                          ? "You"
                          : friend.name
                        : story[key]}
                    </p>
                    {(category === "quote" || category === "controversial") && (
                      <OriginalLine
                        path={`years/${year}/${sid}/replays/${id}`}
                        focus={source.focus}
                      />
                    )}
                    <button
                      className="soft"
                      onClick={() => replay(id, friend.name, source.focus)}
                    >
                      ▶ Related exchange · {source.date}
                      {source.time ? " · " + source.time : ""}
                    </button>
                  </div>
                );
              })}
            </div>
          );
        })}
      {story.yourPersonality && !story.sources && (
        <p>Include conversations in My AI yearbook for moments and quotes.</p>
      )}
    </section>
  );
}

const sections: [string, PickKind][] = [
  ["Recurring inside jokes", "insideJoke"],
  ["Funniest exchanges", "funniest"],
  ["Most unhinged moments", "unhinged"],
  ["Most controversial statements", "controversial"],
  ["Memorable quotes", "quote"],
];

function OriginalLine({ path, focus }: { path: string; focus: number }) {
  const [line, setLine] = useState<Line>();
  const [busy, wait] = useState(false);
  const [failed, fail] = useState(false);
  async function reveal() {
    if (line) {
      setLine(undefined);
      return;
    }
    wait(true);
    fail(false);
    try {
      const rows = await api<Line[]>(path);
      if (!rows[focus]) throw Error();
      setLine(rows[focus]);
    } catch {
      fail(true);
    } finally {
      wait(false);
    }
  }
  return (
    <>
      {line && (
        <div className="original-text">
          <b>{line.who}</b>
          <div>{line.text}</div>
        </div>
      )}
      {failed && <p>Original message unavailable.</p>}
      <button className="soft" disabled={busy} onClick={reveal}>
        {line ? "Hide original" : busy ? "Loading…" : "Show original"}
      </button>{" "}
    </>
  );
}
