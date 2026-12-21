import type { Actions, Highlight, Trait } from "./api";

export function Traits({ traits }: { traits?: Trait[] }) {
  if (!traits?.length) return null;
  return (
    <div className="signals">
      {traits.map((t) => (
        <div key={t.name}>
          <div className="flex justify-between">
            <b>{t.name}</b>
            <small>{t.score} / 100</small>
          </div>
          <div className="meter">
            <div style={{ width: t.score + "%" }} />
          </div>
          <small>{t.reason}</small>
        </div>
      ))}
    </div>
  );
}
export function Moments({
  items,
  replay,
  all = false,
}: {
  items?: Highlight[];
  replay: Actions["replay"];
  all?: boolean;
}) {
  if (!items?.length) return null;
  return (
    <div className="moments">
      <h3>{all ? "Your highlight reel" : "Standout moments"}</h3>
      <p>
        Open a moment to read the surrounding texts. The highlighted message is
        the one that caught our eye.
      </p>
      {items.map((h, i) => (
        <button key={h.id} onClick={() => replay(h.id, h.chat, h.focus)}>
          <span>{String(i + 1).padStart(2, "0")}</span>
          <div>
            <b>{h.kind}</b>
            <small>
              {all ? h.chat + " · " : ""}
              {h.date}
            </small>
            <div>{h.reason}</div>
          </div>
          <span>▶</span>
        </button>
      ))}
    </div>
  );
}
