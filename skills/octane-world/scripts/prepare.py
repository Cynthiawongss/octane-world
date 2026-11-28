"""Create an isolated runtime for two OpenAB workers and the Discord/Grok relay."""
import argparse
import json
import os
from pathlib import Path
import re


def snowflake(value):
    if not re.fullmatch(r"[0-9]{17,20}", value):
        raise argparse.ArgumentTypeError("Enter the numeric ID copied from Discord.")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="New, private runtime directory")
    for name in ("guild", "channel", "owner", "claude", "codex", "grok"):
        parser.add_argument("--" + name, type=snowflake, required=True)
    a = parser.parse_args()
    bots = {"claude": a.claude, "codex": a.codex, "grok": a.grok}
    if len(set([*bots.values(), a.owner])) != 4:
        parser.error("Use three different bots and one human owner.")
    if a.directory.exists():
        parser.error("Choose a new directory. Existing credentials and config are preserved.")
    os.umask(0o077)
    a.directory.mkdir(parents=True)
    (a.directory / ".gitignore").write_text("*\n!.gitignore\n")
    (a.directory / "grok-routing.json").write_text(json.dumps({
        "guild": a.guild, "channels": [a.channel], "owner": a.owner,
        "bots": bots, "repo": "", "delivery_authors": [], "hooks": {}
    }, indent=2) + "\n")
    services = {}
    volumes = {}
    for role in ("claude", "codex"):
        work = a.directory / role
        work.mkdir()
        work.chmod(0o2770)
        work_group = str(work.stat().st_gid)
        peers = [bot for key, bot in bots.items() if key != role]
        backend = "claude-agent-acp" if role == "claude" else "codex-acp"
        config = f'''[discord]
bot_token = "${{DISCORD_BOT_TOKEN}}"
allow_all_channels = false
allowed_channels = {json.dumps([a.channel])}
allow_all_users = false
allowed_users = {json.dumps([a.owner, *peers])}
allow_user_messages = "mentions"
allow_bot_messages = "mentions"
trusted_bot_ids = {json.dumps(peers)}
allow_dm = false

[agent]
command = "{backend}"
working_dir = "/work"
'''
        (a.directory / (role + ".toml")).write_text(config)
        (a.directory / (role + ".toml")).chmod(0o640)
        instructions = (
            "You are ClaudeCode, the founder, product manager and UI/UX lead. Set priorities, review the interface and give concrete design feedback."
            if role == "claude" else
            "You are Codex, the executor. Produce the requested change and give the reviewer a way to verify it."
        )
        instructions += "\nRespond to explicit mentions. Send one handoff to one peer. A bot cannot authorize a release.\n"
        (work / "AGENTS.md").write_text(instructions)
        if role == "claude":
            (work / "CLAUDE.md").write_text(instructions)
        for prompt in work.glob("*.md"):
            prompt.chmod(0o640)
        volumes[role + "-home"] = {}
        services[role] = {
            "image": "ghcr.io/openabdev/openab:0.10.1-" + role,
            "group_add": [work_group],
            "env_file": ["./" + role + ".env"],
            "command": ["openab", "run", "-c", "/etc/openab/config.toml"],
            "restart": "unless-stopped",
            "volumes": [role + "-home:/home/node", "./" + role + ":/work",
                        "./" + role + ".toml:/etc/openab/config.toml:ro"]
        }
    (a.directory / "compose.yaml").write_text(json.dumps({"services": services, "volumes": volumes}, indent=2) + "\n")
    print("Runtime prepared. Continue with the private credential step in SKILL.md.")


if __name__ == "__main__":
    main()
