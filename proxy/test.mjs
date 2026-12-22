import { test } from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { Miniflare } from "miniflare";
import { HOLD, LIMIT } from "./sponsor.mjs";

const code = "a".repeat(64);
const hash = (s) => createHash("sha256").update(s).digest("hex");
const input = {
  model: "accounts/fireworks/models/nemotron-lightning-3p5-30b-a3b",
  messages: [
    { role: "system", content: "Return plain JSON as a witty close friend" },
    { role: "user", content: '{"year":2026}' },
  ],
  response_format: {
    json_schema: {
      schema: { properties: { story: { minLength: 1, maxLength: 200 } } },
    },
  },
};
test("invite wallets persist, isolate users, cap concurrent spend and fail closed", async (t) => {
  let requests = 0,
    usage = { prompt_tokens: 262144, completion_tokens: 3072 };
  const opts = {
    modules: true,
    scriptPath: "worker.mjs",
    compatibilityDate: "2026-01-01",
    modulesRules: [{ type: "ESModule", include: ["**/*.mjs"] }],
    durableObjects: { WALLETS: { className: "Wallet", useSQLite: true } },
    bindings: {
      INVITES: hash(code) + "," + hash("b".repeat(64)),
      FIREWORKS_API_KEY: "fake-only",
    },
    outboundService: async (req) => {
      requests++;
      assert.equal(
        req.url,
        "https://api.fireworks.ai/inference/v1/chat/completions",
      );
      assert.equal(req.headers.get("authorization"), "Bearer fake-only");
      const body = await req.json();
      assert.equal(body.max_tokens, 3072);
      assert.equal(body.n, undefined);
      assert.equal(body.tools, undefined);
      return Response.json({
        usage,
        choices: [{ message: { content: "fiction" } }],
      });
    },
  };
  const mf = new Miniflare({ workers: [opts] });
  t.after(() => mf.dispose());
  const post = (path, key = code, body = input) =>
    mf.dispatchFetch("https://example.org/" + path, {
      method: "POST",
      headers: { Authorization: "Bearer " + key },
      body: JSON.stringify(body),
    });
  assert.equal((await post("generate", "c".repeat(64))).status, 403);
  assert.equal(
    (await post("generate", code, { ...input, model: "bad" })).status,
    400,
  );
  assert.equal(requests, 0);
  const responses = await Promise.all(
    Array.from({ length: 15 }, () =>
      post("generate", code, { ...input, n: 50, tools: [{}], max_tokens: 1e6 }),
    ),
  );
  assert.equal(requests, Math.floor(LIMIT / HOLD));
  assert.equal(responses.filter((r) => r.status === 402).length, 15 - requests);
  assert.equal(
    (await (await post("balance")).json()).spent,
    (requests * HOLD) / 1e8,
  );
  const other = "b".repeat(64);
  usage = { prompt_tokens: 100, completion_tokens: 10 };
  assert.equal((await post("generate", other)).status, 200);
  assert.equal((await (await post("balance", other)).json()).spent, 700 / 1e8);
  usage = null;
  assert.equal((await post("generate", other)).status, 502);
  assert.equal(
    (await (await post("balance", other)).json()).spent,
    (700 + HOLD) / 1e8,
  );
  await mf.setOptions({
    workers: [
      { ...opts, bindings: { ...opts.bindings, INVITES: hash(other) } },
    ],
  });
  assert.equal((await post("generate")).status, 403);
  await mf.setOptions({ workers: [opts] });
  assert.equal((await post("generate")).status, 402);
});
