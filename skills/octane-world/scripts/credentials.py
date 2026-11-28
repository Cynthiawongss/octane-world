"""Verify each Discord bot and write its credential only to the selected runtime."""
import getpass
import json
import os
from pathlib import Path
import sys
import tempfile
import urllib.error
import urllib.request


def main():
    root = Path(sys.argv[1])
    cfg = json.loads((root / "grok-routing.json").read_text())
    for role, expected in cfg["bots"].items():
        dst = root / (role + ".env")
        if dst.exists():
            print(f"{role}: existing credential retained")
            continue
        token = getpass.getpass(f"{role} Discord bot token (hidden): ").strip()
        if not token or any(c.isspace() for c in token):
            raise SystemExit("Invalid input. Paste the token once.")
        req = urllib.request.Request("https://discord.com/api/v10/users/@me",
              headers={"Authorization": "Bot " + token, "User-Agent": "DiscordBot (OctaneWorld, 1.0)"})
        try:
            with urllib.request.urlopen(req, timeout=20) as response:
                bot = json.load(response)
        except urllib.error.HTTPError as exc:
            raise SystemExit(f"Discord rejected the {role} credential (HTTP {exc.code}).") from None
        if not bot.get("bot") or bot["id"] != expected:
            raise SystemExit(f"That credential belongs to a different identity than {role}.")
        with tempfile.NamedTemporaryFile(mode="w", dir=root, delete=False) as tmp:
            tmp.write("DISCORD_BOT_TOKEN=" + token + "\n")
        os.replace(tmp.name, dst)
        print(f"{role}: verified")


if __name__ == "__main__":
    main()
