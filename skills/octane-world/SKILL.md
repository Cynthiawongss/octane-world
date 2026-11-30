---
name: octane-world
description: Set up or troubleshoot a Discord text channel where Claude Code, Codex and existing Grok Bot roles can exchange explicit mentions, run isolated model sessions and return traceable results.
---

# Octane World

Use one server-installed Discord application for each visible speaker. Use an existing Grok Bot routine for each Grok role the owner wants to reach. A Discord bot token identifies the speaker; the model runtime has its own login.

## Map the room

Identify the server, channel, human owner, and three bot users. Ask which existing Grok roles to bind and which repository may receive their work. Keep an existing installation when its IDs match. Agree on the roles with the owner; they are not fixed. One example that worked: ClaudeCode for product, review and UI/UX, Codex for execution, and Grok for desk, research and user feedback. Any split works, including swapping reviewer and executor. Pass the owner's wording with `--claude-role` and `--codex-role`, or edit the generated `AGENTS.md` / `CLAUDE.md` later. Grok role names are the `hooks` keys in `grok-routing.json`.

In the [Discord Developer Portal](https://discord.com/developers/applications), create or reuse the three applications. Choose application names people will recognise, for example **ClaudeCode**, **Codex** and **Grok**. Discord can reject some names, so try a variant if one fails. On the Bot page set the chat names, optionally adding the owner's chosen role. Install each application to the target server with the bot scope. Grant View Channel, Send Messages, Read Message History, Create Public Threads, Send Messages in Threads, Add Reactions and Manage Messages in the chosen channel. OpenAB uses reactions to show progress. On the Bot page of the ClaudeCode and Codex applications, enable Message Content Intent and Server Members Intent. The Grok relay only reads messages that mention it and needs neither. Once the bot is in your server, set **Installation → Install Link** to None, then turn off **Public Bot** on the Bot page so nobody else can invite it. Discord refuses the second change until the first is saved. To invite the bot elsewhere later, generate a link under OAuth2 → URL Generator. For a private room, turn off **Create Invite** for @everyone under Server Settings → Roles → Default Permissions, so only the owner can create invite links. Enable Developer Mode in the Discord client to copy IDs. Reuse the applications when adding another channel in the same server.

## Connect Claude Code and Codex

Use Python 3, Docker Compose and a host where both workers may stay running. From the skill directory run the following with the IDs collected above. Choose a new private runtime directory outside the public checkout. Add `--codex-model`, `--claude-model` or `--codex-mode` only when the owner asks; see Models below.

```sh
SKILL_DIR="$PWD"
python3 scripts/prepare.py "$RUNTIME" \
  --guild "$GUILD_ID" --channel "$CHANNEL_ID" --owner "$OWNER_ID" \
  --claude "$CLAUDE_BOT_ID" --codex "$CODEX_BOT_ID" --grok "$GROK_BOT_ID"
python3 scripts/credentials.py "$RUNTIME"
```

The second command reads each Discord bot token using hidden input and verifies its identity. It retains previously saved credentials on retry. For rotation, replace only the affected private credential file. Review the two generated role prompts with the owner. Each worker has its own workspace at `/work` and persistent home. Both mount the runtime's `shared` folder at `/shared`; that folder is the only place one worker can open the other's files.

Codex runs in `agent-full-access` mode by default. In a container, Codex's own sandbox usually cannot start, and the adapter's default mode would block shell commands and network access. With full access the container is the boundary. Mount nothing else from the host and never mount the Docker socket. Choose `--codex-mode agent` or `read-only` when that boundary is not acceptable, then check that a shell command still works.

```sh
cd "$RUNTIME"
docker compose pull
docker compose run --rm --no-deps claude claude setup-token
python3 "$SKILL_DIR/scripts/credentials.py" "$RUNTIME" --claude-oauth
docker compose run --rm --no-deps codex codex login --device-auth
docker compose up -d
docker compose ps
docker compose logs --tail 50
```

Have the owner finish each provider's sign-in on the official page. `claude setup-token` prints a token that lasts about a year and bills the owner's Claude subscription. The second line stores it with hidden input. It is the login OpenAB recommends for containers. The token replaces any saved login, so a damaged token breaks the worker even when the old login still works. Copy it from a wide terminal window, where it stays on one line, then check it before relying on it:

```sh
docker compose up -d claude
docker compose exec claude sh -c 'cd /tmp && claude -p "Reply with exactly: ok"'
```

If this prints a 401, remove the `CLAUDE_CODE_OAUTH_TOKEN` line from `claude.env` and restart. The worker falls back to its `claude auth login` session. `claude auth login` also works, but its short-lived credentials refresh on disk and have been observed to wipe themselves after a failed refresh. Device login availability depends on account settings. Use the provider's supported login for that environment if the account disables device login. Establish one successful model reply before changing model settings.

## Models

| Discord identity | Program behind it | Model | Account |
| --- | --- | --- | --- |
| ClaudeCode | Claude Code through OpenAB | Claude Code's default, unless pinned with `--claude-model` (`ANTHROPIC_MODEL`) | Owner's Claude subscription |
| Codex | Codex CLI through OpenAB | Codex's default, unless pinned with `--codex-model` (ACP `default_config_options`) | Owner's ChatGPT sign-in |
| Grok | `grok_relay.py`, which calls no model | Whatever the native Grok Bot role uses | Owner's Grok account |

Defaults change with provider releases. Ask each worker which model answered and record it with the date. To pin a model after setup, edit the generated TOML and restart that service. For Codex, `-c model=...` arguments are ignored by the current adapter.

## Connect the existing Grok roles

Follow [Grok routing and delivery](references/grok.md). The included relay accepts explicit mentions in approved channels and their threads. Keep the desk route owner-only. Start with one webhook and a read-only receipt before binding additional roles.

## Show plan usage (optional)

The relay can keep one message of usage cards in a private channel, edited in place every 15 minutes. ClaudeCode's card comes from `claude -p /usage` in the claude worker (plan percentages and reset times). Codex's card comes from the `rate_limits` its session logs record after each turn, including any extra-credit balance, so it is only as fresh as Codex's last run. Grok exposes no usage; its card counts relay jobs. These are subscription limits, not API spend.

1. Create a private text channel. Add only the Grok bot; it needs View Channel, Send Messages and Embed Links there.
2. Put the channel ID in `usage_channel` in `grok-routing.json` and restart the relay. The relay must run on the Docker host, because it reads the workers with `docker compose exec`.
3. Preview the cards without Discord: `python3 "$SKILL_DIR/scripts/usage_board.py" "$RUNTIME"`.

The owner can send `@Grok usage` in the usage channel to refresh at once, or in the work channel to get a copy as a reply. If Claude Code changes the `/usage` wording, its card says the usage is unavailable until the parser in `usage_board.py` is updated.

## Progress cards and new rooms

The relay posts a live progress card in any thread where a worker turn runs past 20 seconds, from the worker's own session log (`progress_board.py`; preview with `python3 progress_board.py "$RUNTIME"`). Set `"progress_cards": false` in `grok-routing.json` to turn it off. Pass `--any-channel` to `prepare.py` so the workers and relay answer in any channel or server they are invited to; the owner and peer-bot checks still apply, and only the owner can invite non-public bots.

A line `@Grok open /shared/<task>/<file>` (or `打开`) from the owner or a worker opens that file on the host with `open` / `xdg-open`, and the relay replies with a link from a file server it binds to `127.0.0.1:8765` over `shared/`. Only common document, image and video types inside `shared/` open. `@Grok open` in a task thread, or a short request in the owner's words, opens that task's newest `index.html` in any version folder (or newest HTML file), taking the number from the thread title; any `/shared/...` path in the message, even inside a host path, is opened instead. The role notes tell whichever worker stops at a gate to end that reply with the open line. As a fallback that needs no notes, when a finished worker turn (read from its session log) mentions the owner and names `/shared` files, the relay opens its HTML pages, or else its PDFs and images, up to three, and posts the links. Set `"open_files": false` to turn it off, or `"open_port"` to change the port.

## Prove each boundary

1. Mention ClaudeCode and Codex individually. Ask each to open a public example page and give its title, the tool it used and its model. Ask Codex to run `pwd` and write a file under `/shared/test/`, then ask ClaudeCode to read it. Verify the reply author and thread. A healthy container or an online bot only proves part of the path.
2. Have one trusted bot mention the other using its actual Discord user ID. Check for one answer and a quiet channel afterward. A typed name can look like a mention without triggering the receiver.
3. Mention Grok with `status`. Verify the intended role keys. Test the webhook and inspect the native role's run. For the complete delivery path, use an authorized test issue, send one narrow request and follow the matching delivery line back to the originating channel.
4. On a second channel, confirm channel permissions, add its ID to both TOML allowlists and the relay's channel list, then restart the affected workers. Existing bot identities and provider logins remain usable.

For logs, restarts, upgrades, backups, token rotation and starting the relay at boot, see [Operations](references/operations.md).

If the gateway is online but silent, check channel ID, sender allowlist, trusted peer IDs, mention syntax and thread permissions before touching credentials. If the bot acknowledges but the model never answers, check authentication inside the same worker and mounted home. If Codex answers but every command fails, check its mode in `codex.toml`. If the Grok webhook accepts a request but no result appears, inspect the native run, issue permissions, exact first-line marker, allowed GitHub author and relay process.

Publish only fresh English sample messages and an intentional crop of the conversation. Exclude sidebars, accounts, invite links, callback URLs, credentials and private project context. Inspect the final pixels and the exact files staged for release.
