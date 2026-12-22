# Left on Read

Create a private recap from the Messages history on your Mac. Mac-only use requires no certificate or iPhone pairing.

## First-time setup on a Mac

1. Install Python 3.11 and Node.js 24 or 25 with npm. Make sure Messages has synced the history you want to recap.
2. In **System Settings → Privacy & Security → Full Disk Access**, enable the terminal app you'll use. Quit and reopen it. This grants broad access, so only enable it for a trusted terminal. You can revoke it when finished.
3. After cloning, open Terminal in the folder containing the cloned repository. Run these commands once to install dependencies, build the interface and start the app with your own messages.

```sh
cd imessage-wrapped
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
(cd frontend && npm ci && npm run build)
.venv/bin/python run.py --local
```

Open [your local app](http://127.0.0.1:8765), choose a year and click **Generate Wrapped**. Keep Terminal open while using the app. Press **Control-C** in Terminal to stop it.

## Every subsequent launch

Open Terminal in the cloned `imessage-wrapped` folder and run just this command. You don't need to activate the virtual environment.

```sh
.venv/bin/python run.py --local
```

Open [your local app](http://127.0.0.1:8765). Choose **Settings → Refresh Wrapped** to include new messages. If you update the frontend code, rerun `(cd frontend && npm ci && npm run build)` before launching.

**Fictional demo:** Run `.venv/bin/python run.py` without `--local` to try the app with sample conversations. If you see demo data unexpectedly, stop the server with **Control-C** and restart with `--local`.

## Use

Settings can delete the selected snapshot without changing Messages, other years or old standalone HTML reports. Restart the server after changing time zones.

- Play Wrapped. Tap either edge, hold to pause or use arrows. Guess or skip a quiz. Close a replay and choose Resume.
- People and Groups show the busiest 20 in each category. Select from the list or the mobile menu. Activity has monthly rankings, recipient breakdowns, a selectable weekday heatmap and a Top vocabulary cloud. It counts each word or phrase (up to three words) once per sent message, requires use on multiple days and filters common English filler. A phrase replaces shorter fragments when it accounts for at least 70% of their messages. Select a term to see its count.
- Preview PNGs before saving. Names are hidden by default. Images may still be identifying. A share card never includes the replay transcript.
- Counts reflect locally available iMessage rows including media. Activity uses local time. Reaction awards count additions. A new session starts after six hours. Ghosted counts question marks before such gaps and cannot establish intent. Contacts with several addresses can merge. Unmatched handles get guest names.

## Optional iPhone pairing

Keep the Mac awake. Use a private network that permits connections between devices. Start in demo mode. Use an existing trusted certificate with a matching hostname or IP subject alternative name. The hostname must resolve to the Mac's private Wi-Fi address. Never accept a certificate warning. No certificate, DNS record or trust profile is installed by this project.

Put the certificate chain at `private/phone.crt` and its PEM key at `private/phone.key` with owner-only permissions. For example, substitute your actual IP and hostname in this command. Omit the hostname only if the certificate covers the IP.

```sh
.venv/bin/python run.py --phone-ip 192.168.1.20 --hostname mac.example.org
```

Confirm both listeners started. In Mac Settings choose Pair iPhone. Scan the two-minute QR invitation in Safari. Compare the six digits and approve only your phone. Confirm both experiences, replay and PNG saving. Disconnect and verify the phone loses access. After a successful demo restart with the same options plus `--local` for your own data.

One approved phone can see **all saved years** in this mode, including private replays. Settings disconnects either device. Access expires after 15 minutes without recap data requests, or on server restart. A new invitation revokes the previous session. Revocation cannot erase viewed or copied content. If sleep or Wi-Fi interrupts the connection, reload and pair again. If the certificate is unavailable keep the default Mac-only mode.

## Privacy and development

The original `python3 wrapped.py 2026` command still writes a standalone private HTML report that embeds sensitive excerpts. The web app stores separate owner-only JSON snapshots in ignored `private/` with names, statistics, common phrases and message references. Replays read the current text from Messages only when opened. Never upload real fixtures, exports, databases, certificates, screenshots or logs. Other processes on the Mac can access the loopback app while running. Use it only on a trusted Mac and stop it when finished.

Run `.venv/bin/python -m pytest -q` and `(cd frontend && npm test && npm run build && npm run e2e)` with Chrome installed and port 8765 free. Tests use fictional data. Open focused feature branches and pull requests against main. Check staged files and CI results before merging.

## Behavioral scores and highlights

On an older personal snapshot, choose **Settings → Refresh Wrapped** on the Mac to generate the new fields. No model, API key or external service is involved.

- **Activity** ranks your habits. A score of 50 means you reached the benchmark. Each score is 100 times the observed rate divided by the sum of that rate and its benchmark. Benchmarks are playful choices. They include 50% of first replies under a minute across at least ten answered DM restarts (a hard minimum for Rapid responder). Timing starts with the first incoming text after six quiet hours. Follow-ups do not reset it unless separated by another six hours. Other benchmarks include 20% of sends overnight, 33% follow-ups, 10% long messages (30+ words), 25% emoji use and 50% of DM restarts. Each needs ten observations and at least one hit.
- **Groups** keeps raw awards separate from role scores. For each role, add 40 messages at the group average to each person's sample before comparing their rate to the group. Show up to three roles at or above 50 with at least two hits and ten messages. Jester counts messages earning laughs. Starter requires someone else to speak within ten minutes of a six-hour restart, Leader requires two others and Necromancer requires a day of silence. Reporter and Planner rely on links and common English planning phrases.
- **Chat killer** looks for seven texts from at least three people within five minutes followed by at least an hour of observed silence. With enough history the silence must also be ten times the group's usual gap in the same four-hour part of the day. Sign-offs are filtered heuristically. Instigator flags possible debates based on question or dislike reactions and at least two other speakers. Neither label establishes intent.
- **Standout moments** rank reaction bursts, possible debates and rapid exchanges. Within each featured chat, keep up to seven non-overlapping clips, at most two per category. Each replay includes up to four messages either side of the marked text within the same session. Activity reserves up to three of ten slots for full rolling ten-minute exchanges across all chats. These maximize messages from midnight to 5 AM, reactions received on messages in the window, and emoji occurrences. Each record requires two speakers and at least two hits. Other picks come from the top 20 DMs and groups. Only message references and display metadata are saved for clips.

## Optional Fireworks insights

**Have a sponsor invite?** Run `.venv/bin/python setup_invite.py` from the project root. Only accept a sponsor you trust with your messages. Your approved prompts and results pass through their Worker. Check your shared $0.10 lifetime invite balance in Settings. [Sponsor setup and invite management](proxy/README.md).

**Using your own key**

On the Mac, run `.venv/bin/python setup_fireworks.py` in Terminal. Paste your own Fireworks key into the hidden prompt. This saves it as plaintext in the owner-only, Git-ignored file `private/fireworks.key`. Anyone with access to your user account may read it. Remove the file to disconnect and revoke the key in Fireworks if exposed. A server environment variable named `FIREWORKS_API_KEY` is also supported when the file is absent. Never put a key in frontend code or Git.

In **Settings → My AI yearbook**, choose up to five friends from People. Your top five are checked initially. Uncheck one to swap in another. If the app asks for a refresh, use **Refresh Wrapped** first. To upgrade an older yearbook, generate again. No need to delete previous results. Turn off **Include conversations with selected friends** for statistics only.

1. **Preview locally** shows each new request, saved analyses, message counts and the maximum estimated cost. Each friendship prompt includes that contact’s display name, even with conversations off. The sampler uses up to 2,000 texts per friend. Short conversations can fit in full. For longer histories it favors active exchanges, reactions, running jokes, late nights and different months. Excerpts retain chronological order, timestamp, speaker and up to eight reactions. Text is unredacted and may identify people. Individual messages are shortened after 1,200 characters. The shared cost ceiling and 225,000-byte data limit per friend can reduce the count.
2. Review the prompts and get permission to share texts. **Send to Fireworks & generate** makes one request per uncached friend. A final request combines overall statistics with selected display names and each friendship's title, storyline, both personality profiles, dynamic and duo roast. Pending summaries in the preview will be filled from the generated results. No raw transcript is attached to the final call. Changed inputs require another preview. See [Fireworks retention controls](https://docs.fireworks.ai/accounts/data-retention).
3. Open a friend directly from the results in Settings or look for ✦ in **People**. Each report includes the friendship storyline, timeline, both texting personalities, dynamic and duo roast. With conversations enabled, the model can pick up to two recurring inside jokes, funny exchanges, unhinged tangents and controversial statements per category. Picks without a matching source and likely repeat stories are omitted. Inside jokes require a phrase in multiple excerpts.
4. Use **Show original** on controversial statements to read the current message directly from Messages. Open **Related exchange** to see the surrounding conversation. A phrase match links the source but cannot verify the AI's interpretation. Edited or deleted messages may change the replay. Wrapped spotlights up to five friendships, and Activity shows your personality and two-sentence annual roast. AI cards are Mac-only and have no share action.

Each completed analysis is saved locally with an input fingerprint. Changing friends reuses unchanged analyses, even after a partial failure. The overall result is cached separately. Generated text may contain private details. Delete AI results and cache in Settings to start over. Deletion preserves usage. The separate local DM highlights **Emoji overload** and **Reaction frenzy** need two speakers and at least two emoji or reactions within ten minutes. Group chats keep Comedy club.

### Cost limits

At [Nemotron Lightning serverless rates](https://fireworks.ai/models/fireworks/nemotron-lightning-3p5-30b-a3b), estimates use $0.05 per million input tokens and $0.20 per million output tokens. The app budgets at most $0.099 for a complete run including the overall analysis. The default annual allowance is also $0.099 per year and mode. For a $1 personal annual development allowance, put the single digit `1` in the ignored file `private/yearly-budget-usd`. This leaves the demo and per-run ceilings unchanged.

Before sending, the app estimates input conservatively from UTF-8 bytes plus template overhead and allows up to 3,072 output tokens per call. Smaller chats fit first and larger chats split the remaining space. Each call reserves its own allowance until usage is confirmed. Failed calls with unknown usage keep that reservation. There are no automatic retries. The ledger is a local estimate, not a provider billing limit. Changed prices, deleting the budget file or using the key elsewhere can affect total charges.
