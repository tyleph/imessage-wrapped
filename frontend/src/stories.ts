import { num, type Data, type Card } from "./api";
export type Slide = Card & {
  visual?: "split" | "months" | "emoji";
  ai?: boolean;
  quiz?: string[];
  clip?: string;
  focus?: number;
};
// All three rankings arrive in descending order. A tie has no single right answer.
function quizChoices(ranking: [string, number][]) {
  if (ranking.length < 2 || ranking[0][1] === ranking[1][1]) return;
  const choices = ranking.slice(0, 4).map(([label]) => label);
  if (new Set(choices).size === choices.length) return choices;
}

export function stories(d: Data) {
  const slides: Slide[] = [];
  const add = (
    title: string,
    value: string,
    caption: string,
    extra: Partial<Slide> = {},
  ) => slides.push({ title, value, caption, ...extra });
  add("We need to talk.", num(d.count), "messages exchanged this year.", {
    visual: "split",
  });
  add("Outgoing energy", num(d.sent), "texts sent across " + d.days + " days.");
  const months = [...d.months]
    .filter((m) => m.count)
    .sort((a, b) => b.count - a.count);
  if (months.length)
    add(
      months[0].count === months[1]?.count
        ? "A peak month"
        : "Your busiest month?",
      months[0].name,
      num(months[0].count) + " messages. A full calendar.",
      {
        visual: "months",
        quiz: quizChoices(months.map((m) => [m.name, m.count])),
      },
    );
  if (d.day)
    add(
      "Peak typing day",
      d.day,
      num(d.recipients.reduce((n, p) => n + p[1], 0)) +
        " texts sent in one day.",
    );
  if (d.hour.length)
    add(
      "Your favorite hour",
      String(d.hour[0][0]).padStart(2, "0") + ":00",
      num(d.hour[0][1]) + " texts sent during this hour.",
    );
  if (d.friends.length) {
    const first = d.friends[0];
    add(
      first.count === d.friends[1]?.count
        ? "One of your busiest chats"
        : "Who got the most texts back and forth?",
      first.name,
      num(first.count) + " messages between you two.",
      {
        quiz: quizChoices(d.friends.map((f) => [f.name, f.count])),
        name: first.name,
      },
    );
    for (const [index, arc] of Object.entries(
      d.yearbook?.friendships ?? {},
    ).slice(0, 5)) {
      const friend = d.friends[Number(index)];
      if (friend) {
        if (arc.story)
          add("✦ AI · You + " + friend.name, arc.title, arc.story, {
            ai: true,
          });
        const labels = {
          insideJoke: "The running joke",
          funniest: "Funniest exchange",
          unhinged: "Most unhinged",
          controversial: "The hot take",
        };
        for (const category of Object.keys(labels) as (keyof typeof labels)[]) {
          const pick = arc[category] ? category : (`${category}2` as const);
          if (!arc[pick]) continue;
          const source = arc.sources?.[pick];
          add("✦ AI · You + " + friend.name, labels[category], arc[pick]!, {
            ai: true,
            ...(source
              ? {
                  clip: "ai-" + index + "-" + pick,
                  focus: source.focus,
                  name: friend.name,
                }
              : {}),
          });
          break;
        }
      }
    }
    const streak = d.friends.reduce((a, b) => (a.streak >= b.streak ? a : b));
    add(
      "Best streak in your top 20",
      streak.streak + " days",
      "One of you always had something to say.",
      { name: streak.name },
    );
  }
  if (d.yearbook)
    add(
      "✦ AI · Your texting DNA",
      d.yearbook.personality,
      d.yearbook.description,
      { ai: true },
    );
  else
    add(
      "Your texting DNA",
      d.title,
      d.traits?.[0]?.reason ??
        "Your median reply in active DMs was " + d.reply + ".",
    );
  add(
    "One more thing…",
    num(d.doubles),
    "follow-up texts before someone else jumped in.",
  );
  add("After midnight", num(d.late), "messages sent before 5 AM.");
  if (d.emoji.length)
    add(
      d.emoji[0][1] === d.emoji[1]?.[1]
        ? "A favorite emoji"
        : "Your favorite emoji?",
      d.emoji[0][0],
      num(d.emoji[0][1]) + " appearances in your sent messages.",
      { visual: "emoji", quiz: quizChoices(d.emoji) },
    );
  if (d.group)
    add(
      "Meanwhile, in the group chat…",
      num(d.group),
      "messages across your groups.",
    );
  if (d.groups.length) {
    const g = d.groups[0];
    add("The busiest group", num(g.count), "messages. Good luck catching up.", {
      name: g.name,
    });
    const jester = g.members.find(
      (m) => m.roles.includes("Laugh leader") || m.roles.includes("Jester"),
    );
    if (jester)
      add(
        "The group jester",
        num(jester.laughs),
        "laugh reactions in your biggest chat.",
        { name: jester.name },
      );
  }
  for (const h of d.moments?.slice(0, 3) ?? []) {
    add("From the archives", h.kind, h.reason, {
      name: h.chat,
      clip: h.id,
      focus: h.focus,
    });
  }
  if (d.yearbook?.roast)
    add("✦ AI · The annual roast", "Shots fired.", d.yearbook.roast, {
      ai: true,
    });
  add(
    "That’s your " + d.year,
    num(d.count),
    "messages across " +
      num(d.days) +
      (d.days === 1 ? " active day." : " active days."),
  );
  return slides.map((s, i) => ({
    ...s,
    quiz: s.quiz
      ? [
          ...s.quiz.slice(i % s.quiz.length),
          ...s.quiz.slice(0, i % s.quiz.length),
        ]
      : undefined,
  }));
}
