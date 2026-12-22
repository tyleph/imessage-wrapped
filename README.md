# Left on Read

Turn a year of iMessages into a personal recap on your Mac. Explore your busiest chats, texting habits and favorite phrases.

## First-time setup

1. Install Python 3.11 and Node.js 24 with npm. Let Messages finish syncing.
2. Open **System Settings → Privacy & Security → Full Disk Access**. Enable your trusted terminal app, then quit and reopen it. You can revoke access when you're done.
3. In Terminal, run these commands once.

   ```sh
   git clone https://github.com/tyleph/imessage-wrapped.git
   cd imessage-wrapped
   python3.11 -m venv .venv
   .venv/bin/python -m pip install -r requirements.txt
   (cd frontend && npm ci && npm run build)
   ```

## Start your recap

Run this from the `imessage-wrapped` folder each time.

```sh
.venv/bin/python run.py --local
```

Open [Left on Read](http://127.0.0.1:8765), choose a year and click **Generate Wrapped**. Use **Settings → Refresh Wrapped** to include new messages. Keep Terminal open and press **Control-C** to stop the app.

**Try the demo** by omitting `--local`. It uses fictional conversations and needs no Full Disk Access.

## Privacy

The app reads Messages without changing it and saves private snapshots in `private/`. Use a trusted Mac and keep that folder out of Git. Delete a snapshot in Settings to remove the saved recap. Review images before sharing, even with names hidden.

## Optional AI yearbook

Run `.venv/bin/python setup_fireworks.py` for your own key or `.venv/bin/python setup_invite.py` for a [sponsor invite](proxy/README.md). Your key is stored in plaintext in `private/fireworks.key`.

On **Home → AI Yearbook**, select up to five friends and choose **Generate AI Yearbook**. This sends the request immediately, so get permission first. Fireworks receives names and statistics, plus up to 2,000 unredacted messages per friend if conversations are enabled. Sponsored requests and results also pass through the sponsor’s server.

Choose **View AI Yearbook** on Home to revisit results or regenerate. Manage setup, sponsor balance and saved data in **Settings → My AI yearbook**.
