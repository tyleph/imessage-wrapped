import { type Actions, type Yearbook, num } from "./api";
import { Friendship } from "./Yearbook";
import { Stats } from "./Stats";
import { Traits, Moments } from "./Signals";
export function Explore({
  d,
  page,
  index,
  go,
  replay,
  share,
  changed,
}: Actions & {
  changed: (book: Yearbook) => void;
  page: "People" | "Groups";
  index: number;
}) {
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
        <div className="conversation-detail" key={page + index}>
          <h2>{item.name}</h2>
          <p>{num(item.count)} messages exchanged</p>
          {people && d.yearbook?.friendships[index] && (
            <Friendship
              changed={changed}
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
                changes within six hours. Night counts run from midnight to 5
                AM.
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
                hours of silence. Possible debates use reactions and follow-ups
                as clues.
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
        </div>
      </section>
    </div>
  );
}
