"""Store a personal Fireworks credential without putting it in shell history."""

import getpass
import os
from pathlib import Path
import sys
import tempfile


def main():
    if not sys.stdin.isatty():
        sys.exit("Run from an interactive Terminal.")
    token = getpass.getpass("New Fireworks API key (hidden): ").strip()
    if (
        not token.startswith("fw_")
        or not token.isascii()
        or not token.isprintable()
        or " " in token
        or len(token) < 20
    ):
        sys.exit("Invalid key format. No change made.")
    folder = Path(__file__).resolve().parent / "private"
    folder.mkdir(mode=0o700, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=folder, delete=False) as f:
        f.write(token)
    os.replace(f.name, folder / "fireworks.key")
    print("Saved locally. No restart needed.")


if __name__ == "__main__":
    main()
