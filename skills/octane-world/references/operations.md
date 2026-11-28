# Operations

Run these commands from the private runtime directory unless noted.

## Look and restart

```sh
docker compose ps
docker compose logs -f claude      # or codex
docker compose restart codex
docker compose down                # stop both workers; volumes are kept
```

A worker that is `running` but silent usually has a channel, allowlist or mention problem. Check the log before touching credentials.

## Upgrade OpenAB

The generated `compose.yaml` pins `ghcr.io/openabdev/openab:0.10.1-<agent>`. To upgrade, back up first, change both tags to the same newer release from the [OpenAB tag list](https://github.com/openabdev/openab/blob/main/docs/image-tags.md), then:

```sh
docker compose pull
docker compose up -d
```

Repeat the mention tests in SKILL.md. Read the OpenAB release notes for renamed config keys or Codex modes; an unknown mode falls back silently to the conservative default.

## Back up and move hosts

Four things make up a runtime. Copy all of them to resume on another host.

| What | Where | Holds |
| --- | --- | --- |
| Runtime folder | `$RUNTIME` | TOML, compose file, `.env` credentials, role prompts, `/work` folders, `shared`, relay SQLite and routing |
| Claude home | Docker volume `<project>_claude-home` | Claude login and session history |
| Codex home | Docker volume `<project>_codex-home` | Codex login, config and sessions |
| Relay venv | `$RUNTIME/venv` | Recreate it instead of copying |

Stop the workers before copying a volume. Confirm the volume name with `docker volume ls`; Compose derives the prefix from the runtime folder name.

```sh
docker compose stop
docker run --rm -v "$(basename "$PWD")_codex-home:/v" -v "$PWD:/b" alpine tar czf /b/codex-home.tgz -C /v .
```

A copied `claude auth login` session can be stale on the new host. A `claude setup-token` token in `claude.env` moves safely. Discord history stays in Discord, and native Grok conversations stay in Grok. The bots' replies are not in a personal Discord data export, so archive task threads separately if you need them.

## Rotate a leaked token

1. Developer Portal → the application → Bot → **Reset Token**. The old token stops working immediately.
2. Delete only that role's file, for example `rm codex.env`, then run `python3 "$SKILL_DIR/scripts/credentials.py" "$RUNTIME"`. Existing roles are kept. Deleting `claude.env` also removes its long-lived Claude token, so run the script again with `--claude-oauth` afterwards.
3. `docker compose up -d codex`, or restart the relay for `grok.env`.

For a leaked Claude long-lived token, revoke it wherever your Claude account lists active sessions or tokens, run `claude setup-token` again and store it with `--claude-oauth`. For a leaked Grok webhook key, regenerate it in the routine and update `grok-routing.json`.

## Start the relay at boot

Replace the paths, then load the file.

macOS, `~/Library/LaunchAgents/world.octane.grok-relay.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>world.octane.grok-relay</string>
  <key>ProgramArguments</key><array>
    <string>/PATH/TO/RUNTIME/venv/bin/python</string>
    <string>/PATH/TO/SKILL/scripts/grok_relay.py</string>
    <string>/PATH/TO/RUNTIME</string>
  </array>
  <key>EnvironmentVariables</key><dict>
    <key>PATH</key><string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin</string>
  </dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardErrorPath</key><string>/PATH/TO/RUNTIME/grok-relay.log</string>
</dict></plist>
```

```sh
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/world.octane.grok-relay.plist
```

Linux, `~/.config/systemd/user/grok-relay.service`:

```ini
[Unit]
Description=Octane World Grok relay
After=network-online.target

[Service]
ExecStart=/PATH/TO/RUNTIME/venv/bin/python /PATH/TO/SKILL/scripts/grok_relay.py /PATH/TO/RUNTIME
Restart=on-failure

[Install]
WantedBy=default.target
```

```sh
systemctl --user enable --now grok-relay
loginctl enable-linger "$USER"   # keep it running after logout
```

The relay needs `gh` on its PATH and a signed-in GitHub CLI for the same user. A sleeping laptop pauses all three bots.
