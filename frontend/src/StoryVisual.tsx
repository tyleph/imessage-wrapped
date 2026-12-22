import { num, type Data } from "./api";
import type { Slide } from "./stories";
import { MonthBars } from "./MonthBars";

export function StoryVisual({
  visual,
  d,
}: {
  visual: NonNullable<Slide["visual"]>;
  d: Data;
}) {
  switch (visual) {
    case "split":
      return (
        <div className="bubble-pair">
          <span>{num(d.count - d.sent)} received</span>
          <span>{num(d.sent)} sent</span>
        </div>
      );
    case "months": {
      const peak = Math.max(...d.months.map((m) => m.count));
      return (
        <MonthBars
          months={d.months}
          selected={d.months.findIndex((m) => m.count === peak)}
        />
      );
    }
    case "emoji":
      if (d.emoji.length < 2) return null;
      return (
        <ol className="emoji-podium" aria-label="Top emojis">
          {d.emoji.slice(0, 3).map(([glyph, n]) => (
            <li key={glyph}>
              <span>{glyph}</span>
              <b style={{ height: 30 + (48 * n) / d.emoji[0][1] }}>{num(n)}</b>
            </li>
          ))}
        </ol>
      );
  }
}

export function Starburst() {
  return (
    <div className="starburst" aria-hidden="true">
      {Array.from({ length: 16 }, (_, i) => (
        <span key={i} style={{ transform: "rotate(" + i * 22.5 + "deg)" }}>
          <i style={{ animationDelay: (i % 3) * 55 + "ms" }}>
            {i % 2 ? "✦" : "●"}
          </i>
        </span>
      ))}
    </div>
  );
}
