# Connecting an existing Grok Bot

Choose a role in the Grok Bot app and give it an event-only routine. Use a separate webhook for each role you enable. Bind the project repository through the role's GitHub connection, with permission to read issues and comment. An API call to a general Grok model does not carry a personal Grok Bot's conversation history.

## Routine instruction

Adapt the following text to the role and approved repository. Use the exact marker supplied in the event.

> When a webhook arrives, check that its issue URL belongs to the approved repository. Work only on the question in task, within your assigned role. Put reply_prefix alone on the first line of your issue comment and your answer on the following lines. The task_id is an idempotency key. Before replying, check whether you already delivered that key. If the owner requests a read-only connectivity probe without an issue, acknowledge it in this native chat. Never print the webhook key.

Open the routine details in Grok Bot. Copy **POST to** and **key** into the private runtime's `grok-routing.json`. Fill its `repo` with the approved owner/repository and `delivery_authors` with the GitHub login that actually posts the routine's comments. Under `hooks`, add one entry per Grok role, named in lowercase letters, digits or hyphens, such as `research` or `copy-review`. Each has two string fields, `url` and `key`. The entry names are what people type after `@Grok`. `aliases` maps other words to an entry, and `owner_only` lists entries only the owner may call (`desk` by default). Keep those values on the deployment host. A webhook HTTP 200 means the service accepted one run. The result arrives later. [Grok routine documentation](https://docs.x.ai/grok-bot/skills-routines-and-automations)

## Run the relay

Use Python 3.10 or newer and GitHub CLI 2.48 or newer; the relay checks the version at start. Sign in to GitHub on the relay host with read access to the selected repository and its issue comments. These credentials are separate from the Grok role's authorization to write a comment. Set SKILL_DIR to the installed skill directory and RUNTIME to your private runtime path.

```sh
python3 -m venv "$RUNTIME/venv"
"$RUNTIME/venv/bin/pip" install 'discord.py>=2.6,<3'
gh auth status
"$RUNTIME/venv/bin/python" "$SKILL_DIR/scripts/grok_relay.py" "$RUNTIME"
```

Run one relay instance per runtime directory. After a successful interactive test, start the same command at login or boot with the process manager templates in [Operations](operations.md). Keep the host awake if continuous availability is required.

## Send and receive

Select the real bot mention from Discord's picker. Use `@Grok research #123 What does the public changelog say about CSV downloads?`, replacing 123 with an approved test issue. The generated `aliases` let `前台`, `调研`, `反馈` and `用户反馈` reach the example `desk`, `research` and `feedback` entries; edit them to match your own roles. `状态` works like `status`. The relay validates the issue, records the Discord message ID in SQLite, and sends the role, task, issue link and delivery marker. It checks GitHub only while jobs are pending. A matching comment from an allowed author is copied to the source channel or thread with a link to the full result.

A pending job survives a relay restart. After `pending_hours` in `grok-routing.json` (72 by default) without a matching comment, the relay marks it expired and says so in the source thread. On an ambiguous webhook timeout, inspect the native run first. If the service stopped between posting a Discord delivery and saving its receipt, a recovery can repeat that delivery; match its key before acting on it. A new Discord message creates a new task ID. The host stores routing and delivery state; Discord, GitHub and the native Grok conversation each retain their own records. Plan exports for the records you need.
