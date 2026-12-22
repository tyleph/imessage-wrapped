import { useState } from "react";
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
  const [expanded, setExpanded] = useState(false);
  if (!items?.length) return null;
  return (
    <div className="moments" data-reel={all}>
      <h3>{all ? "Your highlight reel" : "Standout moments"}</h3>
      <p>
        {all
          ? "Records use rolling 10-minute windows across all chats. After midnight counts messages from midnight to 5 AM. Reactions count taps on messages sent in the window."
          : "Open an exchange to see the highlighted message in context."}
      </p>
      {(all && !expanded ? items.slice(0, 3) : items).map((h, i) => (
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
          <span>›</span>
        </button>
      ))}
      {all && items.length > 3 && (
        <button
          className="reel-toggle"
          aria-expanded={expanded}
          onClick={() => setExpanded(!expanded)}
        >
          {expanded
            ? "Show fewer moments"
            : "Show " + (items.length - 3) + " more moments"}
        </button>
      )}
    </div>
  );
}
