"""Install a sponsor invite without printing the code or writing shell history."""

from getpass import getpass
from pathlib import Path
from tempfile import NamedTemporaryFile
import os
import sys
from backend.app.fireworks import invite_parts

if __name__ == "__main__":
    if not sys.stdin.isatty():
        sys.exit("Run in Terminal.")
    value = getpass("Paste your invite (hidden): ").strip()
    parts = invite_parts(value)
    if not parts:
        sys.exit("Invalid invite.")
    print("Your approved AI prompts will pass through", parts[0], "to Fireworks.")
    if input("Trust this sponsor and enable their invite? [y/N] ").lower() != "y":
        sys.exit("Cancelled.")
    folder = Path(__file__).resolve().parent / "private"
    folder.mkdir(mode=0o700, exist_ok=True)
    with NamedTemporaryFile(dir=folder, mode="w", delete=False) as f:
        f.write(value)
    os.replace(f.name, folder / "sponsor.invite")
    print(
        "Invite saved. Reload Settings. Remove private/sponsor.invite to return to direct mode."
    )
