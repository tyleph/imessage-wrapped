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
  if (page === "Activity")
    return (
      <>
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
              <p>
                After six quiet hours, the clock starts at their first text.
                Rapid responder takes at least 10 answered restarts, with half
                or more answered in under a minute.
              </p>
            </>
          )}
          <Traits traits={d.traits} />
          <p>
            50 marks each habit’s benchmark. Higher means it shows up more
            often. These scores are for fun.
          </p>
        </section>
        {d.moments?.length ? (
          <section>
            <Moments items={d.moments} replay={replay} all />
          </section>
        ) : null}
        <section>
          <h2>{d.day || "No sent messages"}</h2>
          <p>
            Busiest day · {num(d.recipients.reduce((s, p) => s + p[1], 0))} sent
          </p>
          <List pairs={d.recipients} />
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
                    aria-label={"Slot " + i + " sent " + c.n}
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
          <div className="flex flex-wrap gap-1 my-4">
            {d.months.map((m, i) => (
              <button
                key={i}
                className={month === i ? "primary" : "soft"}
                onClick={() => M(i)}
              >
                {m.name}
              </button>
            ))}
          </div>
          <h3>{num(d.months[month].count)} messages · top DMs</h3>
          <List pairs={d.months[month].top} />
        </section>
        <section>
          <h2>Your habits</h2>
          <Stats
            items={[
              ["Days active", d.days],
              ["After midnight", d.late],
              ["Double texts", d.doubles],
              ["Median reply", d.reply],
            ]}
          />
          <h3>Emoji rotation</h3>
          <List pairs={d.emoji} />
          <h3>Three words at a time</h3>
          <List pairs={d.phrases} />
        </section>
      </>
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
            <b>{m.name}</b>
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
              {i + 1}. {v.name} · {num(v.count)}
            </option>
          ))}
        </select>
        <h2>{item.name}</h2>
        <p>{num(item.count)} messages exchanged</p>
        {people && d.yearbook?.friendships[index] && (
          <Friendship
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
            <article>
              <small>PEAK MOMENT</small>
              <h2>
                {f.peak.count} texts in {f.peak.minutes} minutes
              </h2>
              <p>{f.peak.date}</p>
              <button
                className="primary"
                onClick={() => replay(f.peak.id, f.name)}
              >
                ▶ Replay moment
              </button>
            </article>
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
