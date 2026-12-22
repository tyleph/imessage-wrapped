import React, { useState } from "react";
import { type Actions, type Pair, type Page, num } from "./api";
import { Portrait, Friendship } from "./Yearbook";
import { Traits, Moments } from "./Signals";
function List({ pairs }: { pairs: Pair[] }) {
  return (
    <>
      {pairs.map(([k, v], i) => (
        <div className="row" key={i}>
          <b>{k}</b>
          <small>{num(v)}</small>
        </div>
      ))}
    </>
  );
}
function EmojiRotation({ pairs }: { pairs: Pair[] }) {
  if (!pairs.length) return null;
  const peak = pairs[0][1];
  return (
    <div>
      <h3>Emoji rotation</h3>
      <ol
        className="rotation"
        aria-label="Most used emojis"
        style={{
          gridTemplateColumns:
            "repeat(" + Math.min(5, pairs.length) + ",minmax(0,1fr))",
        }}
      >
        {pairs.map(([emoji, count]) => (
          <li key={emoji} data-top={count === peak}>
            <span>{emoji}</span>
            <b>
              {count === peak && <span className="sr-only">Most used · </span>}
              {num(count)}
            </b>
            <div aria-hidden="true">
              <i style={{ width: (100 * count) / peak + "%" }} />
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}
function Vocabulary({ pairs }: { pairs?: Pair[] }) {
  const [picked, pick] = useState("");
  if (!pairs)
    return <p>Choose Refresh Wrapped in Settings to see your vocabulary.</p>;
  if (!pairs.length)
    return <p>No words or phrases repeated on different days yet.</p>;
  const [term, count] = pairs.find(([word]) => word === picked) ?? pairs[0];
  const low = Math.sqrt(pairs[pairs.length - 1][1]);
  const range = Math.sqrt(pairs[0][1]) - low;
  return (
    <>
      <small>
        Repeated across days · Larger words appeared in more of your texts.
      </small>
      <div className="vocabulary" role="group" aria-label="Top vocabulary">
        {pairs.map(([word, n]) => {
          const weight = range ? (Math.sqrt(n) - low) / range : 0.55;
          return (
            <button
              key={word}
              aria-pressed={term === word}
              onClick={() => pick(word)}
              style={{
                fontSize: `clamp(1rem, ${4 + weight * 6}cqi, ${1 + weight * 1.7}rem)`,
              }}
            >
              {word}
            </button>
          );
        })}
      </div>
      <div className="text-center wrap-anywhere" aria-live="polite">
        <b>“{term}”</b> <small>in {num(count)} sent messages</small>
      </div>
    </>
  );
}
function Stats({ items }: { items: (string | number)[][] }) {
  return (
    <div className="metrics">
      {items.map(([k, v]) => (
        <div key={k}>
          <small>{k}</small>
          <h3>{v}</h3>
        </div>
      ))}
    </div>
  );
}
export function Explore({
  d,
  page,
  index,
  go,
  replay,
  share,
}: Actions & { page: Page; index: number }) {
  const [cell, pick] = useState(() =>
    d.cells.reduce((a, b, i) => (d.cells[a].n > b.n ? a : i), 0),
  );
  const [month, M] = useState(() =>
    d.months.reduce((a, b, i) => (d.months[a].count > b.count ? a : i), 0),
  );
  const max = Math.max(1, ...d.cells.map((x) => x.n)),
    sel = d.cells[cell];
  const peakMonth = Math.max(1, ...d.months.map((m) => m.count));
  if (page === "Activity")
    return (
      <div className="activity">
        {d.yearbook && <Portrait book={d.yearbook} />}
        <section>
          <h2>{d.title}</h2>
          {d.firstReply && (
            <>
              <Stats
                items={[
                  ["Median first reply", d.firstReply],
                  ["During active DMs", d.reply],
                ]}
              />
              <details>
                <summary>How reply times work</summary>
                <p>
                  After six quiet hours, the clock starts at their first text.
                  Rapid responder takes at least 10 answered restarts, with half
                  or more answered in under a minute.
                </p>
              </details>
            </>
          )}
          <Traits traits={d.traits} />
          <p>
            50 marks each habit’s benchmark. Higher means it shows up more
            often. These scores are for fun.
          </p>
        </section>
        <section>
          <h2>Your habits</h2>
          <Stats
            items={[
              ["Days active", d.days],
              ["After midnight", num(d.late)],
              ["Double texts", num(d.doubles)],
              ["Median reply", d.reply],
            ]}
          />
          <div className="habit-pair">
            <EmojiRotation pairs={d.emoji} />
            <div>
              <h3>Top vocabulary</h3>
              <Vocabulary pairs={d.vocabulary} />
            </div>
          </div>
        </section>
        {d.moments?.length ? (
          <section>
            <Moments items={d.moments} replay={replay} all />
          </section>
        ) : null}
        <section>
          <small>Busiest day</small>
          <h2>{d.day || "No sent messages"}</h2>
          <p>
            {num(d.recipients.reduce((s, p) => s + p[1], 0))} sent across{" "}
            {num(d.recipients.length)}{" "}
            {d.recipients.length === 1 ? "chat" : "chats"}
          </p>
          <List pairs={d.recipients.slice(0, 3)} />
          {d.recipients.length > 3 && (
            <details>
              <summary>Other chats ({d.recipients.length - 3})</summary>
              <List pairs={d.recipients.slice(3)} />
            </details>
          )}
        </section>
        <section>
          <h2>Your week by hour</h2>
          <p>
            Tap an hour to see the top three chats for that slot across the
            year.
          </p>
          <div className="overflow-auto">
            <div className="heat">
              <i />
              {Array.from({ length: 24 }, (_, i) => (
                <small key={i}>{i}</small>
              ))}
              {d.cells.map((c, i) => (
                <React.Fragment key={i}>
                  {i % 24 === 0 && <small>{"MTWTFSS"[i / 24]}</small>}
                  <button
                    aria-label={
                      [
                        "Monday",
                        "Tuesday",
                        "Wednesday",
                        "Thursday",
                        "Friday",
                        "Saturday",
                        "Sunday",
                      ][Math.floor(i / 24)] +
                      " " +
                      (i % 24) +
                      ":00 · " +
                      c.n +
                      " sent"
                    }
                    aria-pressed={cell === i}
                    onClick={() => pick(i)}
                    style={{
                      background:
                        "rgba(180,250,110," + (0.08 + (0.92 * c.n) / max) + ")",
                    }}
                  />
                </React.Fragment>
              ))}
            </div>
          </div>
          <h3>
            {
              ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][
                Math.floor(cell / 24)
              ]
            }{" "}
            {cell % 24}:00 · {sel.n} sent
          </h3>
          <List pairs={sel.top} />
        </section>
        <section>
          <h2>By month</h2>
          <div className="month-chart">
            {d.months.map((m, i) => (
              <button
                key={i}
                aria-pressed={month === i}
                aria-label={m.name + " · " + num(m.count) + " messages"}
                onClick={() => M(i)}
              >
                <i
                  style={{
                    height: m.count
                      ? Math.max(2, Math.round((68 * m.count) / peakMonth))
                      : 0,
                  }}
                />
                {m.name}
              </button>
            ))}
          </div>
          <h3>
            {d.months[month].name} · {num(d.months[month].count)} messages
          </h3>
          {d.months[month].top.length > 0 && <small>Top DMs</small>}
          <List pairs={d.months[month].top} />
        </section>
      </div>
    );
  const people = page === "People",
    list = people ? d.friends : d.groups;
  if (!list.length) return <section>No chats for this year.</section>;
  const f = d.friends[index],
    g = d.groups[index],
    item = list[index];
  return (
    <div className="split">
      <section>
        {list.map((m, i) => (
          <button
            aria-current={index === i}
            key={i}
            className="row"
            onClick={() => go(page, i)}
          >
            <small>{i + 1}</small>
            <b>
              {m.name}
              {people && d.yearbook?.friendships[i] ? " ✦" : ""}
            </b>
            <small>{num(m.count)}</small>
          </button>
        ))}
      </section>
      <section>
        <select
          className="picker"
          aria-label="Conversation"
          value={index}
          onChange={(e) => go(page, +e.target.value)}
        >
          {list.map((v, i) => (
            <option value={i} key={i}>
              {i + 1}. {v.name}
              {people && d.yearbook?.friendships[i] ? " ✦" : ""} ·{" "}
              {num(v.count)}
            </option>
          ))}
        </select>
        <h2>{item.name}</h2>
        <p>{num(item.count)} messages exchanged</p>
        {people && d.yearbook?.friendships[index] && (
          <Friendship
            year={d.year}
            sid={d.id}
            key={d.id + ":" + index}
            slot={index}
            replay={replay}
            friend={f}
            story={d.yearbook.friendships[index]}
          />
        )}
        {people ? (
          <>
            <Stats
              items={[
                ["Sent / received", f.sent + " / " + (f.count - f.sent)],
                ["Day streak", f.streak],
                ["You started", f.starts],
                ["Longest silence", f.gap],
                ["Your first reply", f.firstReply ?? "—"],
                ["Your active reply", f.reply],
                ["Their reply", f.their],
                ["After midnight", f.night],
                ["Your follow-ups", f.doubles],
              ]}
            />
            <p>
              Starts follow six hours of silence. Replies measure speaker
              changes within six hours. Night counts run from midnight to 5 AM.
            </p>
          </>
        ) : (
          <>
            {g.members.map((m, i) => (
              <div className="member" key={i}>
                <h3>
                  {m.name} · {num(m.count)} (
                  {Math.round((m.count / g.count) * 100)}%)
                </h3>
                <b>{m.roles.join(" · ")}</b>
                <Traits traits={m.traits} />
                <p>
                  {m.laughs} laughs　{m.starts} starts　{m.ghost} ghosted
                </p>
              </div>
            ))}
            <p>
              Role scores compare each person with this group. 50 is average.
              Small samples count less. Chat killer marks an unusually long
              pause after a busy exchange. Ghosted counts questions before six
              hours of silence. Possible debates use reactions and follow-ups as
              clues.
            </p>
            <div className="flex flex-wrap gap-2 mb-4">
              {g.highlights.map((h) => (
                <button
                  className="soft"
                  onClick={() => replay(h.id, g.name)}
                  key={h.id}
                >
                  Reveal · {h.label}
                </button>
              ))}
            </div>
          </>
        )}
        <Moments items={item.moments} replay={replay} />
        <button
          className="soft"
          onClick={() =>
            share({
              title: people ? "Our year" : "Our group",
              name: item.name,
              value: num(item.count),
              caption: people
                ? "messages · " + f.streak + " day streak"
                : "messages · " + g.members.length + " contributors",
            })
          }
        >
          Share summary ↗
        </button>
      </section>
    </div>
  );
}
