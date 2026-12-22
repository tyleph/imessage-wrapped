// Integer hundred-millionths of a dollar. Full context reserved even for short prompts.
export const LIMIT = 10000000,
  HOLD = 262144 * 5 + 3072 * 20;
const endpoint = "https://api.fireworks.ai/inference/v1/chat/completions";
const model = "accounts/fireworks/models/nemotron-lightning-3p5-30b-a3b";
const reply = (status, data = {}) =>
  Response.json(data, { status, headers: { "cache-control": "no-store" } });

export async function handle(req, env) {
  try {
    const path = new URL(req.url).pathname;
    if (req.method !== "POST" || !["/generate", "/balance"].includes(path))
      return reply(404);
    const auth = req.headers.get("authorization") || "";
    if (!/^Bearer [a-f0-9]{64}$/.test(auth)) return reply(401);
    const bytes = await crypto.subtle.digest(
      "SHA-256",
      new TextEncoder().encode(auth.slice(7)),
    );
    const id = Array.from(new Uint8Array(bytes), (x) =>
      x.toString(16).padStart(2, "0"),
    ).join("");
    if (!env.INVITES?.split(",").includes(id)) return reply(403);
    if (!env.FIREWORKS_API_KEY) return reply(503);
    const target = env.WALLETS.get(env.WALLETS.idFromName(id));
    return await target.fetch("https://wallet.internal" + path, {
      method: "POST",
      body: path === "/generate" ? req.body : null,
    });
  } catch {
    return reply(503);
  }
}

async function readPayload(req) {
  const reader = req.body?.getReader();
  if (!reader) return null;
  const decoder = new TextDecoder("utf-8", { fatal: true });
  let s = "",
    size = 0;
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    size += value.byteLength;
    if (size > 512000) {
      await reader.cancel();
      return null;
    }
    s += decoder.decode(value, { stream: true });
  }
  return JSON.parse(s + decoder.decode());
}

// Only one non-streaming completion, with a bounded flat yearbook schema.
// Do not forward client headers, arbitrary provider options, URLs or tools.
export function sanitize(body) {
  const [system, user] = body.messages;
  const fields = body.response_format.json_schema.schema.properties;
  if (
    body.model !== model ||
    body.messages.length !== 2 ||
    system.role !== "system" ||
    user.role !== "user" ||
    typeof system.content !== "string" ||
    system.content.length > 4000 ||
    !system.content.startsWith("Return plain JSON as a witty close friend") ||
    typeof user.content !== "string" ||
    new TextEncoder().encode(user.content).length > 225000 ||
    !Number.isInteger(JSON.parse(user.content).year)
  )
    throw Error();
  const keys = Object.keys(fields);
  if (
    keys.length > 24 ||
    !(keys.includes("personality") || keys.includes("story"))
  )
    throw Error();
  const properties = Object.create(null);
  for (const key of keys) {
    const { minLength, maxLength } = fields[key];
    if (
      !/^[a-zA-Z][a-zA-Z0-9]{0,39}$/.test(key) ||
      ![0, 1].includes(minLength) ||
      !Number.isInteger(maxLength) ||
      maxLength < 1 ||
      maxLength > 500
    )
      throw Error();
    properties[key] = { type: "string", minLength, maxLength };
  }
  return {
    model,
    max_tokens: 3072,
    reasoning_effort: "none",
    messages: [
      { role: "system", content: system.content },
      { role: "user", content: user.content },
    ],
    response_format: {
      type: "json_schema",
      json_schema: {
        name: "yearbook",
        schema: {
          type: "object",
          properties,
          required: keys,
          additionalProperties: false,
        },
      },
    },
  };
}

export async function forward(req, ledger, key, send = fetch) {
  const balance = () => ({
    spent: ledger.spent() / 1e8,
    limit: LIMIT / 1e8,
    reserve: HOLD / 1e8,
  });
  if (new URL(req.url).pathname === "/balance") return reply(200, balance());
  let body;
  try {
    body = sanitize(await readPayload(req));
  } catch {
    return reply(400);
  }
  if (!ledger.debit(HOLD, LIMIT)) return reply(402, balance());
  try {
    const res = await send(endpoint, {
      method: "POST",
      redirect: "manual",
      headers: {
        authorization: "Bearer " + key,
        "content-type": "application/json",
      },
      body: JSON.stringify(body),
    });
    if (!res.ok) return reply(res.status === 429 ? 429 : 502);
    const { usage, choices } = await res.json();
    const a = usage.prompt_tokens,
      b = usage.completion_tokens;
    if (
      !Number.isInteger(a) ||
      a <= 0 ||
      a > 262144 ||
      !Number.isInteger(b) ||
      b < 0 ||
      b > 3072
    )
      return reply(502);
    ledger.refund(HOLD - a * 5 - b * 20);
    const choice = choices?.[0];
    return reply(200, {
      usage: { prompt_tokens: a, completion_tokens: b },
      choices: [
        {
          finish_reason: choice?.finish_reason,
          message: { content: choice?.message?.content },
        },
      ],
    });
  } catch {
    return reply(502);
  }
}
