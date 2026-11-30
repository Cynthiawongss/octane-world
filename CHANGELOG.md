# Changelog

## 0.2.0 — unreleased

- `@Grok open` understands plain requests and host paths and opens the newest version folder's page.
- Auto-open no longer waits on Discord, survives a hung request, needs a real owner mention, skips files the worker already asked Grok to open, and workers are told never to send terminal steps or host paths.
- A worker reply that mentions the owner and names `/shared` pages opens them on the host automatically, in any thread.
- `@Grok open /shared/<task>/<file>` opens a deliverable on the host and replies with a local link; workers end gate and delivery replies with it.
- Usage board: retries `/usage` and falls back to the last good ClaudeCode reading instead of printing raw output; the Grok card adds total and latest relay jobs.
- README: a timed full-task run, the verified end-to-end flow, keeping the room private and sharing one plan; SOP: the @-menu row.
- Codex now runs in OpenAB's recommended `agent-full-access` mode; `--codex-mode` selects another.
- Optional `--claude-model` and `--codex-model` pins, and a Models section naming what answers behind each bot.
- Claude login prefers `claude setup-token`; `credentials.py --claude-oauth` stores it with hidden input.
- A `shared` folder mounted at `/shared` in both workers for handoff files.
- Bot permissions add Add Reactions and Manage Messages; Server Members Intent is recommended.
- Grok relay: checks for GitHub CLI 2.48+, validates hooks at start, expires jobs after `pending_hours`, and accepts Chinese role words.
- New operations guide: logs, upgrades, backups, token rotation and boot-time relay templates.
- READMEs: concept table, verification status, storage table, credential safety, Claude Code install path.
- Roles are examples: `--claude-role` / `--codex-role`, and Grok role names, aliases and owner-only routes come from `grok-routing.json`.
- Day-to-day Discord SOP in English and Chinese (`docs/`).
- Progress cards: the relay posts a live card in any thread where a worker turn runs past 20 seconds (elapsed time, latest note, steps, typical duration). `--any-channel` lets the workers answer in any channel or server they are invited to.
- Handoffs: role notes give each worker its peer's mention, keep `<@id>` out of tool commands and files, and let Codex build on an owner approval that ClaudeCode quotes. The relay ignores a bot's empty mention and saves Grok's full answer to `/shared/<issue>/`. Workers use compact tool lines so a long reply is not split into many messages that each repeat the handoff mention.
- Setup asks to set Install Link to None and turn off Public Bot; the long-lived Claude token is checked before use.
- Verified on a live room: Codex shell commands in `agent-full-access` mode and a `/shared` handoff from Codex to ClaudeCode.
- Grok relay mentions whoever dispatched a task when its result returns, and reads only the text after the @Grok mention, so a bot's status lines don't break the request.
- Generated role prompts name the owner and explain how to dispatch Grok.
- Verified on a live room: the Grok round trip through a GitHub issue, and an owner → ClaudeCode → Grok → ClaudeCode → owner flow with no human relay.
- Optional usage board: `usage_board.py` plus `usage_channel` in `grok-routing.json` keep one message of per-bot cards (plan limits, resets, Codex extra credits) in a private channel, refreshed every 15 minutes or on `@Grok usage`. Verified on a live room.
- MIT license.

## 0.1.0 — 2026-11-28

- First public release (`3957a29`): English skill, setup scripts, Grok relay, English and Chinese READMEs.
