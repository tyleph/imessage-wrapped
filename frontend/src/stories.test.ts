import { test, expect } from "vitest";
import { stories } from "./stories";
import type { Data } from "./api";
test("sparse recap skips empty games", () => {
  const slides = stories({
    friends: [],
    groups: [],
    count: 1,
    months: [],
    hour: [],
    emoji: [],
    sent: 1,
    doubles: 0,
    late: 0,
    days: 1,
    year: 2026,
    title: "Inner circle",
    reply: "—",
  } as unknown as Data);
  expect(slides.every((s) => !s.quiz && !s.clip)).toBe(true);
});
test("AI copy uses selected friends only and is marked private", () => {
  const slides = stories({
    friends: [
      { name: "Sam", count: 9, streak: 1 },
      { name: "Maya", count: 6, streak: 2 },
    ],
    groups: [],
    count: 15,
    months: [],
    hour: [],
    emoji: [],
    sent: 1,
    doubles: 0,
    late: 0,
    days: 1,
    year: 2026,
    yearbook: {
      personality: "Night courier",
      description: "A",
      roast: "Burn",
      friendships: {
        1: {
          title: "The arc",
          story: "Spring",
          roast: "Roast",
          funniest: "Soup debate",
        },
      },
    },
  } as unknown as Data);
  const privateSlides = slides.filter((x) => x.ai);
  expect(privateSlides.map((x) => x.caption)).toEqual([
    "Spring",
    "Soup debate",
    "A",
    "Burn",
  ]);
  expect(privateSlides[0].title).toContain("Maya");
});
test("tied rankings still reveal data without scoring an ambiguous quiz", () => {
  const slides = stories({
    year: 2026,
    count: 20,
    sent: 10,
    days: 5,
    late: 1,
    doubles: 2,
    hour: [],
    groups: [],
    friends: [
      { name: "Sam", count: 10, streak: 1 },
      { name: "Maya", count: 10, streak: 2 },
    ],
    months: [
      { name: "Jan", count: 10 },
      { name: "Feb", count: 10 },
    ],
    emoji: [
      ["🌟", 5],
      ["🎧", 5],
    ],
  } as unknown as Data);
  expect(slides.filter((s) => s.quiz)).toHaveLength(0);
  expect(slides.filter((s) => s.visual).map((s) => s.visual)).toEqual([
    "split",
    "months",
    "emoji",
  ]);
});
