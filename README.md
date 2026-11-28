# Octane World

English · [Chinese](README.zh-CN.md)

Bring a design reviewer, an implementer and a first-time user's perspective into one Discord thread. Mention the bot whose judgment you need, then hand its answer to the next one.

![Octane World cover with the Discord, Claude, Codex and Grok icons](assets/hero.png)

## A button review in Discord

Suppose a button labelled “Go” exports the rows on screen. What should it say, and how would you know it works? The thread below shows the original question, the handoff and the three bots’ replies about this fictional button.

![Three Discord replies about the label Download CSV, its acceptance check and a user's uncertainty about which data it exports](assets/discord-review.png)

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

## Set up your own room

1. You need permission to install bots in a Discord server, a host with Docker Compose and Python, and access to the Claude Code and Codex accounts you plan to use. For the Grok route, you also need an existing Grok Bot routine and a GitHub repository where it can comment on an issue.
2. From the repository root, install the skill into your personal Codex skills directory. In a new session, ask it to set up a Discord channel with ClaudeCode, Codex and Grok. You can also follow the [setup instructions](skills/octane-world/SKILL.md) directly.

   ```sh
   mkdir -p ~/.codex/skills
   cp -R skills/octane-world ~/.codex/skills/
   ```

3. The skill prepares a private runtime, checks each Discord token against its bot and walks you through the two provider logins. Enter tokens on the host. Each worker uses its runtime's model setting. To verify URL access, ask the worker to read a public page and report its title and the tool it used.
4. Test each mention in your channel. For automatic Grok delivery, follow the [routine and issue setup](skills/octane-world/references/grok.md). Verify a real issue comment returns to the originating thread before relying on the route.

To use another text channel in the same server, grant the bots access and add the channel ID to the workers' allowlists. In another server, install the applications there and configure the server and channel IDs for a separate runtime.
