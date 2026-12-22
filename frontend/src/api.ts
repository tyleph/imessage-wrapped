export type Pair = [string, number];
export type Trait = { name: string; reason: string; score: number };
export type Highlight = {
  id: string;
  focus: number;
  kind: string;
  chat: string;
  date: string;
  reason: string;
};
export type PickKind = "insideJoke" | "funniest" | "unhinged" | "controversial";
export type FriendStory = Partial<Record<PickKind | `${PickKind}2`, string>> & {
  title: string;
  story: string;
  roast: string;
  dynamic?: string;
  sources?: Record<
    string,
    {
      focus: number;
      date: string;
      localTitle?: string;
      localCaption?: string;
      line: number;
      time?: string;
      mine?: boolean;
    }
  >;
  yourPersonality?: string;
  theirPersonality?: string;
};
export type Yearbook = {
  personality: string;
  description: string;
  roast: string;
  friendships: Record<string, FriendStory>;
};
export type Friend = {
  monthly?: number[];
  moments?: Highlight[];
  name: string;
  count: number;
  sent: number;
  streak: number;
  starts: string;
  firstReply?: string;
  reply: string;
  their: string;
  doubles: number;
  night: number;
  gap: string;
};
export type Group = {
  moments?: Highlight[];
  name: string;
  count: number;
  members: {
    name: string;
    count: number;
    roles: string[];
    traits?: Trait[];
    laughs: number;
    ghost: number;
    starts: number;
  }[];
  highlights: { id: string; label: string }[];
};
export type Data = {
  sampleLimit?: number;
  yearbook?: Yearbook | null;
  traits?: Trait[];
  moments?: Highlight[];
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
  firstReply?: string;
  reply: string;
  hour: [number, number][];
  emoji: Pair[];
  vocabulary?: Pair[];
  friends: Friend[];
  groups: Group[];
  months: { name: string; count: number; top: Pair[] }[];
  recipients: Pair[];
  cells: { n: number; top: Pair[] }[];
};
export type Info = {
  data: Data | null;
  demo: boolean;
};
export type Line = {
  focus?: boolean;
  who: string;
  text: string;
  time: string;
  mine: boolean;
};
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
    headers: {
      "X-Wrapped": "1",
      ...(path.includes("/ai/") ? { "Content-Type": "application/json" } : {}),
    },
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
  replay: (key: string, name: string, focus?: number) => void;
}

export type YearbookResult = {
  text?: string;
  yearbook?: Yearbook;
};
export type YearbookStatus = {
  configured: boolean;
  sponsor: string | null;
  spent: number;
  runLimit: number;
  hasCache: boolean;
  limit: number;
  result: YearbookResult | null;
};
type Preparation = {
  approval: string;
  cached: boolean;
  sponsor: string | null;
};

export type InviteBalance = { spent: number; limit: number; reserve: number };

export type YearbookSelection = {
  friends: number[];
  conversations: boolean;
  refreshFriend?: number;
};
export async function generateYearbook(
  path: string,
  status: YearbookStatus,
  selection: YearbookSelection,
) {
  const prepared = await api<Preparation>(
    path + "/prepare",
    "POST",
    JSON.stringify(selection),
  );
  if (prepared.sponsor !== status.sponsor)
    throw Error(
      "Your AI provider changed. Check the updated details and try again.",
    );
  if (!prepared.cached && !status.configured)
    throw Error("Set up AI in Settings before generating a new yearbook.");
  return api<YearbookResult>(
    path + "/generate",
    "POST",
    JSON.stringify({
      approval: prepared.approval,
      ...selection,
      confirmed: true,
    }),
  );
}
