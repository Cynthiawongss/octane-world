"""Verify each Discord bot and write its credential only to the selected runtime.

Run with --claude-oauth to add a long-lived token from `claude setup-token`
to the Claude worker's private env file.
"""
import argparse
import getpass
import json
import os
from pathlib import Path
import tempfile
import urllib.error
import urllib.request


def write_private(root, dst, text):
    with tempfile.NamedTemporaryFile(mode="w", dir=root, delete=False) as tmp:
        tmp.write(text)
    os.chmod(tmp.name, 0o600)
    os.replace(tmp.name, dst)


def read_secret(prompt):
    value = getpass.getpass(prompt).strip()
    if not value or any(c.isspace() for c in value):
        raise SystemExit("Invalid input. Paste the value once.")
    return value


def save_claude_oauth(root):
    dst = root / "claude.env"
    if not dst.exists():
        raise SystemExit("Save the Claude Discord bot token first: run this script without --claude-oauth.")
    lines = [line for line in dst.read_text().splitlines()
             if not line.startswith("CLAUDE_CODE_OAUTH_TOKEN=")]
    token = read_secret("Claude long-lived token from `claude setup-token` (hidden): ")
    write_private(root, dst, "\n".join(lines + ["CLAUDE_CODE_OAUTH_TOKEN=" + token]) + "\n")
    print("claude: long-lived token saved. Restart with `docker compose up -d claude`.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--claude-oauth", action="store_true",
                        help="Store CLAUDE_CODE_OAUTH_TOKEN for the Claude worker")
    a = parser.parse_args()
    root = a.directory
    if a.claude_oauth:
        save_claude_oauth(root)
        return
    cfg = json.loads((root / "grok-routing.json").read_text())
    for role, expected in cfg["bots"].items():
        dst = root / (role + ".env")
        if dst.exists():
            print(f"{role}: existing credential retained")
            continue
        token = read_secret(f"{role} Discord bot token (hidden): ")
        req = urllib.request.Request("https://discord.com/api/v10/users/@me",
              headers={"Authorization": "Bot " + token, "User-Agent": "DiscordBot (OctaneWorld, 1.0)"})
        try:
            with urllib.request.urlopen(req, timeout=20) as response:
                bot = json.load(response)
        except urllib.error.HTTPError as exc:
            raise SystemExit(f"Discord rejected the {role} credential (HTTP {exc.code}). "
                             "Reset the token in the Developer Portal and paste the new one once.") from None
        if not bot.get("bot") or bot["id"] != expected:
            raise SystemExit(f"That credential belongs to a different identity than {role}.")
        write_private(root, dst, "DISCORD_BOT_TOKEN=" + token + "\n")
        print(f"{role}: verified")


if __name__ == "__main__":
    main()
