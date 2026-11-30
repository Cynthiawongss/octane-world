# Using the room day to day

English · [简体中文](discord-sop.zh-CN.md)

How to hand out work, follow handoffs and close a task once setup is done. The examples use the sample split (ClaudeCode reviews and designs, Codex executes, Grok researches and gives feedback). Substitute your own names and roles.

## Shortest path: where to send, where to collect

1. **Number it**: open a GitHub issue in the project repository, for example `#42`. Grok's answers are written there.
2. **Send**: in the work channel, mention the lead bot (ClaudeCode in the example split) with the task number, the goal and "approved to start". Its reply opens a thread.
3. **Let it run**: the lead bot mentions Codex to build and Grok to research. Grok's result comes back with a mention of whichever bot asked, which carries on. You relay nothing.
4. **Decide at your gates**: when a bot stops and mentions you, it has reached one of your approval points; reply in the thread.
5. **Collect**: progress and the final summary are in the thread; Grok's full answer is saved as `/shared/<task>/grok-<key>.md` (the original is the issue comment; the thread shows only the start and a link); files are in `/shared/<task>/`, which is `shared/<task>/` in the runtime folder on the host.

Bots accept approvals only from the owner's own account. Codex sees only the message that mentions it, so ClaudeCode quotes your approval word for word when handing off and Codex builds on that; a release, a payment, an outside message or final acceptance still needs you directly.

## 0. Thirty-second check

```text
@ClaudeCode ping
@Codex ping
@Grok status
```

Both workers should reply. If a reaction appears on your message but no reply follows, the worker received it and the model step is stuck. No reaction at all means the message never reached the worker. `@Grok status` lists the Grok roles you can call.

## 1. One thread per task

Right-click your first message → **Create Thread**, titled `#<number> <topic>`, ideally matching a GitHub issue number. Keep everything about that task in the thread. A good opening message:

```text
@ClaudeCode Task #42: the export button says "Go" and people don't know what it downloads.
Goal: a clear label plus an acceptance check.
Context: screenshot attached, details in issue #42.
Propose a label, then hand off to @Codex for the acceptance check. Stop and ask me before anything I need to approve.
```

## 2. Mentions that actually reach a bot

- Pick the bot from the `@` menu. A typed `@Codex` is plain text.
- Mention one bot per message, or both may do the work.
- Only in the approved channel and its threads. Bots ignore DMs and other channels.
- Mention again inside threads; bots don't pick up a conversation on their own.

## 3. Phrases that work

| Goal | Message |
| --- | --- |
| Review | `@ClaudeCode Review the plan for #42. List up to five issues with a fix for each.` |
| Execute | `@Codex Apply ClaudeCode's points to #42, then say what changed and how to check it.` |
| Hand off | `…When done, mention @Codex and ask for an acceptance check.` |
| Read a link | `@Codex Read https://… , give three points and the tool you used.` |
| Which model | `@ClaudeCode Which model produced this answer?` |
| Grok research | `@Grok research #42 How do comparable apps label CSV export?` |
| Grok user view | `@Grok feedback #42 Looking only at this button, what do you expect it to do?` |
| Stop | `@Codex Pause until I confirm the direction.` |

Give a feedback role only what a user would see, not the internal review, or you will tell it the answer you hope for.

## 4. Reading a handoff

Each step should show who mentioned whom. If a step has no mention, the chain stopped; mention the next bot yourself. One mention should produce one reply. Bots cannot approve a release or a payment for you; they should stop and ask.

## 5. Files

Each worker has a private `/work`. Ask for anything the other worker or you must open to go in `/shared/<task>/`, with the path in the reply. On the host it is `shared/<task>/` in the runtime folder.

You don't have to find it yourself. When a bot wants you to look, it ends its reply with `@Grok open /shared/<task>/<file>`; the relay opens the file on the host in its default app and replies with a clickable `http://127.0.0.1:8765/...` link. You don't depend on the bots remembering it either: when a worker's reply mentions you and names files in `/shared`, the relay opens its HTML pages (or, without any, its PDFs and images, up to three) and posts the links in the thread. Whichever bot stops at a gate for you also sends the line: the one showing a mockup at the mid-task gate, the one delivering at final acceptance. To open a task's page yourself, send `@Grok open` in its thread, in your own words if you like (`@Grok show me the latest version`); it opens the newest `index.html` under `/shared/<task>/`, including version folders such as `v2/`, or the newest HTML file. A pasted path works too, even a full host path, or name a file: `@Grok open /shared/42/report.pdf`. Only files inside `/shared` open, and the link works only on the host.

## 6. Grok

`@Grok` is a relay. A native Grok Bot role answers, and the result comes back through a GitHub issue comment.

1. Create the issue first.
2. Send `@Grok <role> #<issue> question`.
3. Read the receipt: **accepted** means wait; **acceptance unconfirmed** means check the native run before resending; **Delivery** plus a link is the result; **expired** means nothing matched within `pending_hours` (72 by default); **could not verify that issue** means a wrong number or repository.

## 7. Review rounds (example rule)

The author's rule, adjustable: the executor answers every review point, adopting it or explaining why not; at most three rounds before the owner decides; stop for the owner at kickoff, first draft and final acceptance. Put your rules in each worker's `AGENTS.md` / `CLAUDE.md`.

## 8. Close with a handoff that survives Discord

```text
@ClaudeCode Write the handoff for #42:
owner | latest output and path | sources | your review | Codex's response | my decision | next step and who
```

Paste it into the issue. Test: a fresh session given only "task #42" should find the output, state the decisions and continue.

## 9. Check usage

If the usage board is set up, its private channel holds one message with a card per bot, refreshed every 15 minutes. Green bars are under 60%, yellow under 85%, red above. Send `@Grok usage` there to refresh now, or in the work channel for a copy. Codex's card is as fresh as its last run, which the card states. Grok shows only how many jobs it relayed.

## 10. See what they are doing: progress cards

When a worker's turn runs past 20 seconds, Grok posts a progress card in that thread and updates it every 15 seconds: start time and elapsed time, the worker's latest note, its latest steps (what it considered, commands it ran, pages it opened), and how long similar turns took before. It turns ✅ with the total time when done, and red after 3 minutes without a new step. Each worker keeps one card per thread; the next turn replaces it. Cards work in any channel, use no plan quota and mention no one. Codex's reasoning titles are shown; ClaudeCode keeps its reasoning encrypted, so its card shows only the steps.

## 11. New channels or servers

With `--any-channel`, the workers answer in any channel or server they are invited to, cards included, and still only for you and the peer bots. Invite the three bots to a new server yourself; they are not public, so nobody else can. Without that option, add the channel ID to `allowed_channels` in `claude.toml` and `codex.toml` and to `channels` in `grok-routing.json`, then restart.

## 12. When something is off

| Symptom | Check first |
| --- | --- |
| No reaction | Mention picked from the menu; channel allowlisted; bot has channel permissions |
| Reply says `401 OAuth access token is invalid` | Claude's login expired or its long-lived token is damaged. Remove `CLAUDE_CODE_OAUTH_TOKEN` from `claude.env` and restart, or sign in again |
| Reaction, no reply | `docker compose logs --tail 50 <service>` for an expired login |
| Codex answers but commands fail | Codex mode in `codex.toml` ([SKILL](../skills/octane-world/SKILL.md)) |
| Two replies to one message | Two bots mentioned, or two copies of one worker running |
| A bot is missing from the @ menu in a thread | The menu lists thread members first; it is not offline. Type its name in full, or `<@bot ID>` |
| Grok accepted, nothing returns | Native run, issue permissions, first-line marker, `delivery_authors` |
| One bot posts many messages, each mentioning the other | `tool_display = "compact"` under `[reactions]` in `claude.toml` and `codex.toml` |
| No progress card appears | Relay running; `progress_cards` true in `grok-routing.json`; Grok can post in that channel |
| Usage card says unavailable | Worker running; `python3 usage_board.py "$RUNTIME"` on the host shows the error |
| Silent after sleep or reboot | Host awake; `docker compose ps`; relay running |

Never paste tokens, login codes or webhook keys into chat, issues or screenshots. If it happens, [rotate them](../skills/octane-world/references/operations.md#rotate-a-leaked-token).
