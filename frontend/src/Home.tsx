import React, { useState } from "react";
import { num, type Actions } from "./api";
export function Home({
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
          <div className="chat">
            <span>•</span>
            <span>•</span>
            <span>•</span>
          </div>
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
        ].map(([k, v]) => (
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
            <span className="inner-rank">
              <b>{f.name}</b>
              <span
                aria-hidden="true"
                style={{
                  width: (100 * f.count) / d.friends[0].count + "%",
                  background: avatarColors[i],
                }}
              />
            </span>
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
const avatarColors = ["#c6f678", "#aba0fe", "#ffa4cb", "#95dbea", "#ffbe74"];
function Avatar({ name, i }: { name: string; i: number }) {
  return (
    <i
      className="avatar"
      style={{
        background: avatarColors[i % avatarColors.length],
      }}
    >
      {Array.from(name)[0]}
    </i>
  );
}
