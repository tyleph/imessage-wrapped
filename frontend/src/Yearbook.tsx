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
      {book.roast && <blockquote>{book.roast}</blockquote>}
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
      {story.story && <p>{story.story}</p>}
      {(!story.story ||
        !story.roast ||
        (story.sources &&
          (!story.yourPersonality ||
            !story.theirPersonality ||
            !story.dynamic))) && (
        <p>
          This saved report is incomplete. Regenerate the AI Yearbook on Home to
          replace it.
        </p>
      )}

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
      {(story.yourPersonality || story.theirPersonality) && (
        <div className="duo-profiles">
          {story.yourPersonality && (
            <div>
              <small>You</small>
              <p>{story.yourPersonality}</p>
            </div>
          )}
          {story.theirPersonality && (
            <div>
              <small>{friend.name}</small>
              <p>{story.theirPersonality}</p>
            </div>
          )}
        </div>
      )}
      {story.roast && (
        <blockquote className="duo-roast">
          <small>🔥 Duo roast</small>
          {story.roast}
        </blockquote>
      )}
      <div className="duo-highlights">
        {story.sources &&
          sections.map(([title, category]) => {
            const keys = ([category, `${category}2`] as const).filter(
              (key) => story[key] && story.sources?.[key],
            );
            if (!keys.length) return null;
            return (
              <div className="duo-moment" key={category}>
                <h3>{title}</h3>
                {keys.map((key) => {
                  const source = story.sources![key];
                  const id = "ai-" + slot + "-" + key;
                  return (
                    <div key={key} className="duo-pick">
                      <p>{story[key]}</p>
                      {category === "controversial" && (
                        <OriginalLine
                          path={`years/${year}/${sid}/replays/${id}`}
                          focus={source.focus}
                        />
                      )}
                      <button
                        className="soft"
                        onClick={() => replay(id, friend.name, source.focus)}
                      >
                        View exchange
                      </button>
                    </div>
                  );
                })}
              </div>
            );
          })}
        {Object.entries(story.sources ?? {}).map(([key, source]) =>
          source.localTitle ? (
            <div className="duo-moment" key={key}>
              <h3>{source.localTitle}</h3>
              <small className="moment-caption">{source.localCaption}</small>
              <p>
                {source.date} · {source.time}
              </p>
              <button
                className="soft"
                onClick={() =>
                  replay("ai-" + slot + "-" + key, friend.name, source.focus)
                }
              >
                View exchange
              </button>
            </div>
          ) : null,
        )}
      </div>
      {story.sources && Object.keys(story.sources).length === 0 && (
        <p>No highlights could be verified against the sampled messages.</p>
      )}
      {!story.sources && (
        <p>
          Include conversations in Home → AI Yearbook for personalized moments.
        </p>
      )}
    </section>
  );
}

const sections: [string, PickKind][] = [
  ["🤝 Inside jokes", "insideJoke"],
  ["😂 Funniest exchanges", "funniest"],
  ["🌀 Unhinged moments", "unhinged"],
  ["🌶️ Controversial statements", "controversial"],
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
      const original = rows.find((row) => row.focus) ?? rows[focus];
      if (!original) throw Error();
      setLine(original);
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
