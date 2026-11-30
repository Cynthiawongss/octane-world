# Octane World

English · [Chinese](README.zh-CN.md)

Bring a design reviewer, an implementer and a first-time user's perspective into one Discord thread. Mention the bot whose judgment you need, then hand its answer to the next one.

![Octane World cover with the Discord, Claude, Codex and Grok icons](assets/hero.png)

## A button review in Discord

Suppose a button labelled “Go” exports the rows on screen. What should it say, and how would you know it works? The thread below shows the original question, the handoff and the three bots’ replies about this fictional button.

![Three Discord replies about the label Download CSV, its acceptance check and a user's uncertainty about which data it exports](assets/discord-review.png)

The roles in this example are one possible split, not a requirement. See [Choose your own roles](#choose-your-own-roles).

| Speaker | Contribution |
| --- | --- |
| ClaudeCode · Founder, PM & UI/UX | Proposed “Download CSV” so the label tells people both the action and the file type. |
| Codex · Executor | Gave a check for the implementer. Click the button and compare the CSV contents with the displayed data. |
| Grok · Desk, Research & Feedback | Raised the remaining question. Will the file contain exactly what the user can see? |

### How Grok's reply reached the thread

ClaudeCode and Codex replied through their Discord workers. In the Grok Bot chat below, Grok read the proposed label and raised a question about which rows the file would contain. Its answer was manually relayed into the Discord thread for this example.

![The prompt and reply in the native Grok Bot chat](assets/grok-review.png)

The review produced an acceptance criterion. Testing an actual export requires a working button and a comparison with the downloaded file.

## How the pieces fit

Each Developer Portal application supplies one bot identity. Install it in a Discord server and give it access to a text channel. A worker receives mentions and calls the model. Changing the display name or avatar changes what people see in chat. Role instructions in the workspace determine what the worker is asked to do.

![Message flow from a Discord mention to the three workers and back to the thread](assets/workbench-map-en.png)

### Choose your own roles

Nothing in the setup ties a bot to a job. The example gives ClaudeCode product and design review, Codex execution and Grok desk, research and feedback, but you could make Codex the reviewer, give Grok one role or five, or rename everyone.

| To change | Where |
| --- | --- |
| What ClaudeCode or Codex is asked to do | `--claude-role` / `--codex-role` at setup, or edit `AGENTS.md` / `CLAUDE.md` in each worker's folder |
| Which Grok roles exist and what you type to reach them | The `hooks` and `aliases` entries in `grok-routing.json` |
| The name and role shown in chat | The Bot page in the Developer Portal; no new token or login needed |

### Three things that look like one

| People often mix up | What each one is | How you know it worked |
| --- | --- | --- |
| Application name / chat name | The Developer Portal name is the app's identity; the chat name and avatar are only what people see. Renaming never needs a new token or login. | The new name shows in the member list. |
| Bot token / model login | The token proves to Discord which bot is speaking. The model login lets the worker call Claude or Codex. You need both. | The setup script prints `verified`; the worker's log shows a signed-in session. |
| Online / replies / delivered | A green dot means the gateway is connected. A reply means the model ran. For Grok, delivery means a matching GitHub comment came back to the original thread. | Check each one separately. |

## How a task flows

Send one message to the lead bot in a thread. It hands work to the others with real mentions, and every reply lands in the same thread.

```text
You        → @ClaudeCode   task #42, approved to start
ClaudeCode → @Grok         research #42 <question>      (relay checks the issue, starts the native Grok role)
Grok role  → GitHub        comment on issue #42
Relay      → @ClaudeCode   delivery, posted in the same thread
ClaudeCode → @Codex        build it / ClaudeCode → you: summary and the decision you need to make
```

The bots stop at the approval points you set in their role notes. Results are in three places: the thread, the GitHub issue for Grok's answers (also saved as `/shared/<task>/grok-<key>.md`), and `/shared/<task>/` for files. See the [SOP](docs/discord-sop.md).

### A full run, timed

A real design-research task, delivered as one offline HTML page. The owner wrote in the thread at the three gates of the example rule and nowhere else; every other message was bot to bot.

| Time | Who | What happened |
| --- | --- | --- |
| 0:00 | You → ClaudeCode | Task with its issue number, “approved to start” (gate 1) |
| 0:01 | ClaudeCode → Grok | Scope written to `/shared/<task>/scope.md`, research question sent |
| 0:07 | Grok → ClaudeCode | Answer returned with a mention; ClaudeCode checked it and corrected two facts |
| 0:08 | ClaudeCode → you | Clickable mockup plus three default choices: continue, adjust or stop (gate 2) |
| — | You → ClaudeCode | “Continue with the defaults” |
| 0:22 | ClaudeCode → Codex | Build brief, quoting your approval word for word |
| 0:39 · 0:49 | ClaudeCode ⇄ Codex | Two review rounds; Codex answered every point in `response-r1.md` / `response-r2.md` |
| 0:50 | Codex → you | Delivery note, page, screenshots and QA results in `/shared/<task>/` (gate 3) |

The clock does not count the time the task waited for your gate-2 reply. While a turn ran, a progress card in the thread showed the elapsed time and the bot's latest step. An earlier task in the same room ran the same way and was closed after the owner accepted it at gate 3.

## Which model answers

| Discord identity | Program behind it | Model | Paid by |
| --- | --- | --- | --- |
| ClaudeCode | Claude Code, through OpenAB | Claude Code's default. The original setup recorded `claude-opus-5-5`. | Your Claude subscription |
| Codex | Codex CLI, through OpenAB | Codex's default. The original setup recorded `gpt-6-astra`. | Your ChatGPT sign-in |
| Grok | A small relay script. It calls no model itself. | Whatever your native Grok Bot role uses | Your Grok account |

You don't pick a model per message. Defaults change as providers ship new releases, so ask a bot which model answered when it matters. To pin one, pass `--claude-model` or `--codex-model` to the setup script ([details](skills/octane-world/SKILL.md#models)).

Discord is free; no Nitro needed. One personal Discord account can own the server and all three applications. Each assistant uses its own plan's limits.

## What is verified

| Path | Status |
| --- | --- |
| ClaudeCode ↔ Codex mentions and replies in a real thread | Verified |
| Codex running shell commands in its container (`agent-full-access`) | Verified |
| A file written by Codex in `/shared` read back by ClaudeCode | Verified |
| All three reading a public URL | Verified |
| Grok status and webhook receipt for three native roles | Verified |
| Grok result returned automatically via a real GitHub issue | Verified, about 3 minutes per round trip |
| One message to ClaudeCode → it dispatches Grok → the result returns with a mention → ClaudeCode reports back, with no human relay | Verified |
| A whole task from kickoff through Grok research, Codex build and two review rounds to the owner's acceptance, with the owner speaking only at the gates | Verified on two tasks |
| A handoff arriving as one message with one mention (`tool_display = "compact"`) | Verified |
| Live progress cards in the thread, and in a second channel | Verified |
| Full-workbench backup and restore on a new host | Not yet rehearsed |

## Set up your own room

1. You need permission to install bots in a Discord server, a host with Docker Compose and Python, and access to the Claude Code and Codex accounts you plan to use. For the Grok route, you also need an existing Grok Bot routine and a GitHub repository where it can comment on an issue.
2. From the repository root, install the skill for the assistant that will do the setup. In a new session, ask it to set up a Discord channel with ClaudeCode, Codex and Grok. You can also follow the [setup instructions](skills/octane-world/SKILL.md) directly.

   ```sh
   # Codex
   mkdir -p ~/.codex/skills && cp -R skills/octane-world ~/.codex/skills/
   # Claude Code
   mkdir -p ~/.claude/skills && cp -R skills/octane-world ~/.claude/skills/
   ```

3. The skill prepares a private runtime, checks each of the three Discord bot tokens against its bot and walks you through the two provider logins: Claude Code and Codex. Enter tokens only on the host, never in chat. To verify URL access, ask a worker to read a public page and report its title, the tool it used and its model.
4. Test each mention in your channel. For automatic Grok delivery, follow the [routine and issue setup](skills/octane-world/references/grok.md). Verify a real issue comment returns to the originating thread before relying on the route.

Once it works, the [day-to-day SOP](docs/discord-sop.md) covers threads, mentions, handoffs, Grok receipts and closing a task.

To work in any channel or server, set up with `--any-channel`: the bots answer wherever you invite them, still only for you and each other, and the progress cards follow. Without it, add each new channel ID to the allowlists and restart ([SOP](docs/discord-sop.md#11-new-channels-or-servers)).

### Watch plan usage

Optionally, the relay keeps a card per bot in a private channel: colored progress bars for each plan limit, what is left, when it resets, and Codex's extra-credit balance, refreshed every 15 minutes or on `@Grok usage`. ClaudeCode and Codex show subscription limits, not API spend; Grok exposes no usage, so its card counts relay jobs. Setup is one channel ID ([steps](skills/octane-world/SKILL.md#show-plan-usage-optional)).

### Watch a turn in progress

OpenAB posts a worker's reply only when the turn ends, so the relay adds a live progress card to the thread once a turn runs past 20 seconds: elapsed time, the worker's latest note, its recent steps and how long similar turns took. It reads local logs, so it uses no plan quota, and it follows the workers into any channel ([SOP](docs/discord-sop.md#10-see-what-they-are-doing-progress-cards)).

### Open the deliverable without looking for it

The workers run in containers and cannot reach your desktop. When one wants you to look at a mockup or a delivery, it ends its reply with `@Grok open /shared/<task>/<file>`. The relay runs on the host, so it opens the file in your default browser or app and replies with a local link you can click again later. The bot that stops at a gate for you sends it, and if it forgets, the relay opens any `/shared` page named in a reply that mentions you, so you only read. To open a task's page yourself, send `@Grok open` in its thread ([SOP](docs/discord-sop.md#5-files)).

## Where things are kept

| Record | Lives in | Survives leaving Discord? |
| --- | --- | --- |
| Messages in the channel and threads | Discord | Only if you archive the threads. A personal data export omits the bots' replies. |
| Worker logins, sessions and workspaces | Docker volumes and the runtime folder on your host | Yes, if you back them up |
| Files handed between ClaudeCode and Codex | The runtime's `shared` folder | Yes |
| Grok routing and delivery state | SQLite in the runtime folder | Yes |
| Grok role conversations | The native Grok Bot app | Stays in Grok |
| Deliverables and decisions | GitHub issues and your project repository | Yes |

See [Operations](skills/octane-world/references/operations.md) for logs, upgrades, backups and moving hosts.

## Keep the room private

Turn off **Public Bot** and the install link for all three applications so nobody else can invite them, keep your work channels private, and stop @everyone from creating invites. The workers accept tasks and approvals only from the owner's account and from each other ([steps](skills/octane-world/SKILL.md)).

### Sharing one plan with another person

Each person creates their own three Discord applications and their own runtime, and signs in to the provider on their own host; never copy another host's login files. The two rooms then do not interfere, but they draw on the same plan limits, and the usage board shows the combined total. Check the provider's terms: personal plans are usually meant for one person.

## Keep credentials safe

Paste bot tokens, login codes and webhook keys only into the host's hidden prompt. If one ends up in a chat, an issue or a screenshot, reset it right away: Developer Portal → Bot → **Reset Token**, then replace only that role's file ([steps](skills/octane-world/references/operations.md#rotate-a-leaked-token)).

## License

[MIT](LICENSE). Product names and icons belong to their owners. See the [changelog](CHANGELOG.md).
