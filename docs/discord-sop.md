# Using the room day to day

English · [简体中文](discord-sop.zh-CN.md)

How to hand out work, follow handoffs and close a task once setup is done. The examples use the sample split (ClaudeCode reviews and designs, Codex executes, Grok researches and gives feedback). Substitute your own names and roles.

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

## 9. When something is off

| Symptom | Check first |
| --- | --- |
| No reaction | Mention picked from the menu; channel allowlisted; bot has channel permissions |
| Reply says `401 OAuth access token is invalid` | Claude's login expired or its long-lived token is damaged. Remove `CLAUDE_CODE_OAUTH_TOKEN` from `claude.env` and restart, or sign in again |
| Reaction, no reply | `docker compose logs --tail 50 <service>` for an expired login |
| Codex answers but commands fail | Codex mode in `codex.toml` ([SKILL](../skills/octane-world/SKILL.md)) |
| Two replies to one message | Two bots mentioned, or two copies of one worker running |
| Grok accepted, nothing returns | Native run, issue permissions, first-line marker, `delivery_authors` |
| Silent after sleep or reboot | Host awake; `docker compose ps`; relay running |

Never paste tokens, login codes or webhook keys into chat, issues or screenshots. If it happens, [rotate them](../skills/octane-world/references/operations.md#rotate-a-leaked-token).
