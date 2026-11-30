"""Create an isolated runtime for two OpenAB workers, a shared handoff folder and the Discord/Grok relay."""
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
    parser.add_argument("--codex-mode", default="agent-full-access",
                        choices=("agent-full-access", "agent", "read-only"),
                        help="Codex ACP mode. The default relies on the container as the security boundary.")
    parser.add_argument("--codex-model", help="Pin a Codex model instead of the runtime default")
    parser.add_argument("--claude-model", help="Pin a Claude model instead of the runtime default")
    parser.add_argument("--claude-role", help="Role text for ClaudeCode. Replaces the example role.")
    parser.add_argument("--codex-role", help="Role text for Codex. Replaces the example role.")
    parser.add_argument("--any-channel", action="store_true",
                        help="Answer in any channel or server the workers are invited to (still only the owner and peer bots)")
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
        "bots": bots, "repo": "", "delivery_authors": [], "hooks": {}, "pending_hours": 72, "usage_channel": "", "progress_cards": True, "open_files": True, "open_port": 8765, "any_channel": a.any_channel,
        "owner_only": ["desk"], "aliases": {"前台": "desk", "调研": "research", "反馈": "feedback", "用户反馈": "feedback"}
    }, indent=2) + "\n")
    services = {}
    volumes = {}
    shared = a.directory / "shared"
    shared.mkdir()
    shared.chmod(0o2770)
    for role in ("claude", "codex"):
        work = a.directory / role
        work.mkdir()
        work.chmod(0o2770)
        work_group = str(work.stat().st_gid)
        peers = [bot for key, bot in bots.items() if key != role]
        backend = "claude-agent-acp" if role == "claude" else "codex-acp"
        config = f'''[discord]
bot_token = "${{DISCORD_BOT_TOKEN}}"
{"allow_all_channels = true" if a.any_channel else "allow_all_channels = false"}
{"" if a.any_channel else "allowed_channels = " + json.dumps([a.channel])}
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
        if role == "claude":
            # OpenAB clears the agent environment. Pass a long-lived login token only if one is set.
            config += 'inherit_env = ["CLAUDE_CODE_OAUTH_TOKEN"]\n'
            if a.claude_model:
                config += f"env = {{ ANTHROPIC_MODEL = {json.dumps(a.claude_model)} }}\n"
        else:
            options = {"mode": a.codex_mode}
            if a.codex_model:
                options["model"] = a.codex_model
            config += "\n[pool]\ndefault_config_options = { " + ", ".join(
                f"{k} = {json.dumps(v)}" for k, v in options.items()) + " }\n"
        # OpenAB repeats a reply's mentions on every message it splits into; compact tool lines keep handoffs to one message.
        config += '\n[reactions]\ntool_display = "compact"\n'
        (a.directory / (role + ".toml")).write_text(config)
        (a.directory / (role + ".toml")).chmod(0o640)
        # Example roles. Pass --claude-role / --codex-role or edit AGENTS.md to assign your own.
        instructions = (
            (a.claude_role or "You are ClaudeCode, the founder, product manager and UI/UX lead. Set priorities, review the interface and give concrete design feedback.")
            if role == "claude" else
            (a.codex_role or "You are Codex, the executor. Produce the requested change and give the reviewer a way to verify it.")
        )
        instructions += ("\nRespond to explicit mentions. Send one handoff to one peer. A bot cannot authorize a release."
                         "\nPut files another bot or the owner must open in /shared/<task-id>/ and name that path in your reply."
                         f"\nThe owner is Discord user <@{a.owner}>. Only that user's own messages approve work or a release."
                         f"\nTo ask Grok, post <@{a.grok}> research #<issue> <one question> (or another configured role) as its own line."
                         " The relay checks that the issue exists, and the result returns here with a mention of you; continue the task from it."
                         "\nIf you cannot reach GitHub yourself, rely on the relay's issue check and the owner's message."
                         f"\nTo hand off, mention {'Codex as <@' + a.codex if role == 'claude' else 'ClaudeCode as <@' + a.claude}>; a typed name does not reach it."
                         "\nNever put a <@id> mention in a tool command or a file: tool lines are shown in the channel and wake the peer again."
                         " Write plain IDs in files, and mention the peer once, at the start of the last paragraph of your final reply."
                         + ("\nWhen handing approved work to Codex, quote the owner's approval word for word (gate and text)."
                            if role == "claude" else
                            "\nYou only see the message that mentions you. If ClaudeCode quotes the owner's approval for the issue, you may build;"
                            " a release, a payment, an outside message or final acceptance still needs the owner directly."
                            "\nDo not reply to a mention that carries only tool lines and no handoff.")
                         + f"\nWhoever stops at a gate for the owner shows the file: the bot sending a mockup or a delivery ends that reply with one line per file (at most 3): <@{a.grok}> open /shared/<task-id>/<file>."
                         " The relay opens it on the owner's computer and replies with a local link. Never tell the owner to open a terminal, run an open command"
                         " or search a file manager, and write paths as /shared/..., never as a host path.\n")
        (work / "AGENTS.md").write_text(instructions)
        if role == "claude":
            (work / "CLAUDE.md").write_text(instructions)
        for prompt in work.glob("*.md"):
            prompt.chmod(0o640)
        volumes[role + "-home"] = {}
        services[role] = {
            "image": "ghcr.io/openabdev/openab:0.10.1-" + role,
            "group_add": sorted({work_group, str(shared.stat().st_gid)}),
            "env_file": ["./" + role + ".env"],
            "command": ["openab", "run", "-c", "/etc/openab/config.toml"],
            "restart": "unless-stopped",
            "volumes": [role + "-home:/home/node", "./" + role + ":/work", "./shared:/shared",
                        "./" + role + ".toml:/etc/openab/config.toml:ro"]
        }
    (a.directory / "compose.yaml").write_text(json.dumps({"services": services, "volumes": volumes}, indent=2) + "\n")
    print("Runtime prepared. Continue with the private credential step in SKILL.md.")


if __name__ == "__main__":
    main()
