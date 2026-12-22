# Sponsor a yearbook

Friends only need the usual Mac setup and one invite code. They do not install Wrangler. Run these commands from the repository root.

## Friends

```sh
.venv/bin/python setup_invite.py
```

Paste the code in Terminal. Confirm the displayed workers.dev hostname with your sponsor before trusting it. Open Settings → My AI yearbook → Check invite balance. The check sends the invite, no conversation data. On Home, check the selected friends and conversation setting before clicking Generate AI Yearbook. This sends the request immediately. In sponsored mode the Worker operator and Fireworks can access prompts and outputs. The Worker stores spending totals and does not intentionally log or store conversations. For direct mode remove `private/sponsor.invite` and use your own Fireworks key.

## Host

Use a dedicated Fireworks key, Node 24 and a Cloudflare account with Workers Free and a workers.dev subdomain. The Worker uses a SQLite Durable Object per invite. Deploy from one trusted Mac.

```sh
(cd proxy && npm ci && npx --no-install wrangler login)
.venv/bin/python sponsor.py deploy
```

The hidden prompt asks for your dedicated key unless an owner-only `private/sponsor.key` exists. Deployment uploads the key and invite hashes as Worker secrets. Start with no invites. To rotate, replace the dedicated key, deploy again, then revoke the old key. Keep `private/sponsor.json` backed up securely on the owner Mac. It contains bearer codes and is the source of truth for the active list. Do not deploy from an empty checkout over an existing sponsor. Each invite or revocation updates the Worker secret, which can take time to propagate.

```sh
.venv/bin/python sponsor.py invite alex
.venv/bin/python sponsor.py balance alex
.venv/bin/python sponsor.py copy alex
.venv/bin/python sponsor.py list
.venv/bin/python sponsor.py revoke alex
```

Use a different nickname for each person. Invite and copy put a code on the Mac clipboard. Share privately. Use copy to resend an existing code. Anyone with that code can spend its balance. A newly issued code gets new credit, even if the same nickname was previously revoked. Revocation blocks future calls after propagation. It cannot cancel in-flight requests.

## Cost boundary

Each code has **$0.10 total across all years, devices and reinstalls**. Ten issued codes authorize up to $1 at these rates. There is no additional shared cap. The Worker locks the model and limits output to 3,072 tokens. It atomically holds $0.0137216 per call for up to 262,144 input tokens plus output, then refunds the difference using reported usage at $0.05 and $0.20 per million respective tokens. Missing usage keeps the hold. Remaining credit below the hold cannot start another call. Local annual and per-run checks also apply. Review provider prices before deploying. The allowance is server-enforced at the configured rates, not a Fireworks invoice guarantee. Do not delete the Durable Object namespace or reset its storage.

Cloudflare free quotas are separate from paid Fireworks inference. For development run `(cd proxy && node --test test.mjs)`. Tests use a local Worker runtime and a simulated provider.
