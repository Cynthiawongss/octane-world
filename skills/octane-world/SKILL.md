---
name: octane-world
description: Set up or troubleshoot a Discord text channel where Claude Code, Codex and existing Grok Bot roles can exchange explicit mentions, run isolated model sessions and return traceable results.
---

# Octane World

Use one server-installed Discord application for each visible speaker. Use an existing Grok Bot routine for each Grok role the owner wants to reach. A Discord bot token identifies the speaker; the model runtime has its own login.

## Map the room

Identify the server, channel, human owner, and three bot users. Ask which existing Grok roles to bind and which repository may receive their work. Keep an existing installation when its IDs match. Agree on the roles with the owner. A working starting point is ClaudeCode for review and design, Codex for execution, and Grok for desk, research or user feedback.

In the [Discord Developer Portal](https://discord.com/developers/applications), create or reuse the three applications. Set the application names to **ClaudeCode**, **Codex** and **Grok**. On the Bot page set the chat names, optionally adding a short English role. Install each application to the target server with the bot scope. Grant View Channel, Send Messages, Read Message History, Create Public Threads and Send Messages in Threads in the chosen channel. Enable Message Content Intent for the OpenAB bots. Enable Developer Mode in the Discord client to copy IDs. Reuse the applications when adding another channel in the same server.

## Connect Claude Code and Codex

Use Python 3, Docker Compose and a host where both workers may stay running. From the skill directory run the following with the IDs collected above. Choose a new private runtime directory outside the public checkout.

```sh
python3 scripts/prepare.py "$RUNTIME" \
  --guild "$GUILD_ID" --channel "$CHANNEL_ID" --owner "$OWNER_ID" \
  --claude "$CLAUDE_BOT_ID" --codex "$CODEX_BOT_ID" --grok "$GROK_BOT_ID"
python3 scripts/credentials.py "$RUNTIME"
```

The second command reads each Discord bot token using hidden input and verifies its identity. It retains previously saved credentials on retry. For rotation, replace only the affected private credential file. Review the two generated role prompts with the owner. Each worker has its own mounted workspace and persistent home.

```sh
cd "$RUNTIME"
docker compose pull
docker compose run --rm --no-deps claude claude auth login
docker compose run --rm --no-deps codex codex login --device-auth
docker compose up -d
docker compose ps
```

Have the owner finish each provider's sign-in on the official page. Device login availability depends on account settings. Use the provider's supported login for that environment if the account disables device login. The workers use their own runtime model defaults unless the owner pins a supported model in that runtime. Record the model from a completed session if the distinction matters. Establish one successful model reply before changing model settings.

## Connect the existing Grok roles

Follow [Grok routing and delivery](references/grok.md). The included relay accepts explicit mentions in approved channels and their threads. Keep the desk route owner-only. Start with one webhook and a read-only receipt before binding additional roles.

## Prove each boundary

1. Mention ClaudeCode and Codex individually. Ask each to open a public example page and give its title and the tool it used. Verify the reply author and thread. A healthy container or an online bot only proves part of the path.
2. Have one trusted bot mention the other using its actual Discord user ID. Check for one answer and a quiet channel afterward. A typed name can look like a mention without triggering the receiver.
3. Mention Grok with `status`. Verify the intended role keys. Test the webhook and inspect the native role's run. For the complete delivery path, use an authorized test issue, send one narrow request and follow the matching delivery line back to the originating channel.
4. On a second channel, confirm channel permissions, add its ID to both TOML allowlists and the relay's channel list, then restart the affected workers. Existing bot identities and provider logins remain usable.

If the gateway is online but silent, check channel ID, sender allowlist, trusted peer IDs, mention syntax and thread permissions before touching credentials. If the bot acknowledges but the model never answers, check authentication inside the same worker and mounted home. If the Grok webhook accepts a request but no result appears, inspect the native run, issue permissions, exact first-line marker, allowed GitHub author and relay process.

Publish only fresh English sample messages and an intentional crop of the conversation. Exclude sidebars, accounts, invite links, callback URLs, credentials and private project context. Inspect the final pixels and the exact files staged for release.
