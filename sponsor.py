"""Owner-only invite management. No admin route on the Worker."""

import argparse
import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
PRIVATE = ROOT / "private"
STATE = PRIVATE / "sponsor.json"
PROXY = ROOT / "proxy"


def wrangler(*args, stdin=None, capture=False):
    return subprocess.run(
        [str(PROXY / "node_modules/.bin/wrangler"), *args],
        cwd=PROXY,
        env={
            **os.environ,
            "WRANGLER_SEND_METRICS": "false",
            "WRANGLER_HIDE_BANNER": "true",
        },
        input=stdin,
        text=True,
        stdout=subprocess.PIPE if capture else None,
        check=True,
    ).stdout


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action", choices=["deploy", "invite", "copy", "revoke", "list", "balance"]
    )
    parser.add_argument("label", nargs="?")
    parser.add_argument("--no-copy", action="store_true")
    args = parser.parse_args()
    action, label = args.action, args.label
    os.umask(0o077)
    PRIVATE.mkdir(exist_ok=True, mode=0o700)
    state = json.loads(STATE.read_text()) if STATE.exists() else {"codes": {}}
    codes = state["codes"]
    if action == "list":
        print("\n".join(codes))
        return
    if action == "deploy":
        key_file = PRIVATE / "sponsor.key"
        if key_file.exists():
            if key_file.is_symlink() or key_file.stat().st_mode & 0o077:
                sys.exit("Check sponsor.key permissions.")
            token = key_file.read_text().strip()
        else:
            token = getpass.getpass("Dedicated Fireworks key (hidden): ").strip()
        if not re.fullmatch(r"fw_[A-Za-z0-9_-]{17,}", token):
            sys.exit("Invalid key.")
    elif not state.get("host"):
        sys.exit("Deploy first.")
    elif not label:
        sys.exit("Provide a local nickname.")
    elif action == "invite":
        if label in codes:
            sys.exit("Already issued. Use copy instead.")
        codes[label] = secrets.token_hex(32)
    elif label not in codes:
        sys.exit("Unknown invite.")
    elif action == "balance":
        import httpx

        try:
            response = httpx.post(
                "https://" + state["host"] + ".workers.dev/balance",
                headers={"Authorization": "Bearer " + codes[label]},
                trust_env=False,
            )
            response.raise_for_status()
        except httpx.HTTPError:
            sys.exit("Invite unavailable. Check deployment, DNS and invite status.")
        data = response.json()
        print(f"Used or reserved ${data['spent']:.8f} of ${data['limit']:.2f}")
        return
    elif action == "revoke":
        del codes[label]
    hashes = (
        ",".join(hashlib.sha256(code.encode()).hexdigest() for code in codes.values())
        or "disabled"
    )
    if action == "deploy":
        with tempfile.TemporaryDirectory(dir=PRIVATE) as folder:
            path = Path(folder) / "secrets.json"
            path.write_text(json.dumps({"FIREWORKS_API_KEY": token, "INVITES": hashes}))
            output = wrangler("deploy", "--secrets-file", str(path), capture=True)
        match = re.search(
            r"https://(left-on-read-sponsor\.[a-z0-9-]+)\.workers\.dev", output
        )
        if not match:
            sys.exit("Worker URL missing. Enable workers.dev in Cloudflare.")
        state["host"] = match[1]
        print("Deployed to", match[0])
    elif action != "copy":
        wrangler("secret", "put", "INVITES", stdin=hashes)
    if action != "copy":
        with tempfile.NamedTemporaryFile(dir=PRIVATE, mode="w", delete=False) as f:
            json.dump(state, f)
        os.replace(f.name, STATE)
    if action in ("invite", "copy") and not args.no_copy:
        code = f"lor1.{state['host']}.{codes[label]}"
        subprocess.run(["pbcopy"], input=code, text=True, check=True)
        print("Invite copied. Share privately with this friend only.")


if __name__ == "__main__":
    main()
