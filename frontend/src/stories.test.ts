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
