export type Pair = [string, number];
export type Friend = {
  name: string;
  count: number;
  sent: number;
  streak: number;
  starts: string;
  reply: string;
  their: string;
  doubles: number;
  night: number;
  gap: string;
  peak: {
    id: string;
    count: number;
    minutes: number;
    date: string;
    rate: number;
  };
};
export type Group = {
  name: string;
  count: number;
  members: {
    name: string;
    count: number;
    roles: string[];
    laughs: number;
    ghost: number;
    starts: number;
  }[];
  highlights: { id: string; label: string }[];
};
export type Data = {
  year: number;
  id: string;
  updated: string;
  coverage: string;
  count: number;
  sent: number;
  days: number;
  day: string;
  direct: number;
  group: number;
  late: number;
  doubles: number;
  title: string;
  reply: string;
  hour: [number, number][];
  emoji: Pair[];
  phrases: Pair[];
  friends: Friend[];
  groups: Group[];
  months: { name: string; count: number; top: Pair[] }[];
  recipients: Pair[];
  cells: { n: number; top: Pair[] }[];
};
export type Info = {
  data: Data | null;
  demo: boolean;
  phone: boolean;
  pairing: boolean;
};
export type Line = { who: string; text: string; time: string; mine: boolean };
export type Card = {
  title: string;
  value: string;
  caption: string;
  name?: string;
};
export async function api<T>(
  path: string,
  method = "GET",
  body?: string,
): Promise<T> {
  const res = await fetch("/api/" + path, {
    method,
    headers: { "X-Wrapped": "1" },
    body,
    cache: "no-store",
  });
  if (!res.ok)
    throw Error(
      (await res.json().catch(() => ({}))).detail ||
        "Access unavailable. Reconnect to your Mac.",
    );
  return res.json();
}
export const num = (n: number) => n.toLocaleString("en-US");
export const pages = [
  "Home",
  "People",
  "Groups",
  "Activity",
  "Settings",
] as const;
export type Page = (typeof pages)[number];
export interface Actions {
  d: Data;
  go: (page: Page, index?: number) => void;
  share: (card: Card) => void;
  replay: (key: string, name: string) => void;
}
