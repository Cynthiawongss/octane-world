"""Read subscription usage for the room and render it as Discord embed cards.

ClaudeCode: `claude -p /usage` inside the claude worker (plan limits and resets).
Codex: the latest `rate_limits` event in the codex worker's session logs, which
Codex writes after each turn, so it is as fresh as Codex's last run.
Grok: the native app exposes no usage; the card counts relay jobs instead.

Preview from the runtime directory's parent:
    python3 usage_board.py "$RUNTIME"
"""
import json
import os
import re
import shutil
import sqlite3
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

DOCKER = shutil.which("docker") or os.path.expanduser("~/.docker/bin/docker")


def _exec(root, service, script, timeout=90):
    return subprocess.run(
        [DOCKER, "compose", "-f", str(root / "compose.yaml"), "exec", "-T", service, "sh", "-c", script],
        capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL,
    ).stdout


def _parse_reset(text):
    """'Nov 29, 6am (UTC)' or '6:30pm (UTC)' -> aware datetime, or None if unknown."""
    m = re.fullmatch(r"(?:(\w{3}) (\d{1,2}), )?(\d{1,2})(?::(\d{2}))?([ap]m) \(UTC\)", text.strip())
    if not m:
        return None
    mon, day, hour, minute, ampm = m.groups()
    now = datetime.now(timezone.utc)
    hour = int(hour) % 12 + (12 if ampm == "pm" else 0)
    if mon:
        dt = datetime.strptime(f"{mon} {day} {now.year}", "%b %d %Y").replace(tzinfo=timezone.utc)
        if (dt - now).days < -180:
            dt = dt.replace(year=now.year + 1)
    else:
        dt = now.replace(hour=0, minute=0, second=0, microsecond=0)
    dt = dt.replace(hour=hour, minute=int(minute or 0))
    if not mon and dt < now:
        dt = datetime.fromtimestamp(dt.timestamp() + 86400, timezone.utc)
    return dt


CLAUDE_LABELS = {"Current session": "Current 5 hours", "Current week (all models)": "This week · all models"}


def claude_usage(root):
    out = _exec(root, "claude", 'cd /tmp && claude -p --no-session-persistence "/usage"')
    rows = []
    for line in out.splitlines():
        m = re.match(r"\s*(.+?): (\d+(?:\.\d+)?)% used(?: · resets (.+))?$", line)
        if m:
            name, pct, reset = m.groups()
            label = CLAUDE_LABELS.get(name) or re.sub(r"^Current week \((.+)\)$", r"This week · \1", name)
            rows.append((label, float(pct), _parse_reset(reset) if reset else None))
    plan = None
    try:
        info = json.loads(_exec(root, "claude", 'cat ~/.claude/.credentials.json'))["claudeAiOauth"]
        plan = {"max": "Claude Max", "pro": "Claude Pro"}.get(info.get("subscriptionType"), info.get("subscriptionType"))
        tier = re.search(r"(\d+x)", info.get("rateLimitTier") or "")
        plan = f"{plan} {tier.group(1)}" if plan and tier else plan
    except (ValueError, KeyError, TypeError):
        pass
    return {"plan": plan, "rows": rows, "error": None if rows else (out.strip()[:200] or "no usage lines returned")}


def codex_usage(root):
    script = ('for f in $(ls -t $(find ~/.codex/sessions -name "*.jsonl") 2>/dev/null | head -30); do '
              'l=$(grep \'"rate_limits":{\' "$f" | tail -1); [ -n "$l" ] && { echo "$l"; break; }; done')
    line = _exec(root, "codex", script).strip()
    if not line:
        return {"plan": None, "rows": [], "credits": None, "seen": None, "error": "Codex has not run a turn yet"}
    event = json.loads(line)
    rl = event.get("payload", {}).get("rate_limits") or event.get("rate_limits") or {}
    if not rl:
        m = re.search(r'"rate_limits":(\{.*\})', line)
        rl = json.loads(m.group(1)) if m else {}
    rows = []
    for key in ("primary", "secondary"):
        w = rl.get(key)
        if not w:
            continue
        mins = w.get("window_minutes") or 0
        label = "This week" if mins >= 10000 else f"Current {round(mins / 60)} hours" if mins else key
        resets = w.get("resets_at")
        expired = resets and resets < time.time()
        pct = 0.0 if expired else float(w.get("used_percent") or 0)
        rows.append((label, pct, None if expired or not resets else datetime.fromtimestamp(resets, timezone.utc)))
    credits = rl.get("credits") or {}
    balance = None
    if credits.get("has_credits") and not credits.get("unlimited") and credits.get("balance"):
        balance = float(credits["balance"])
    seen = event.get("timestamp")
    try:
        seen = datetime.fromisoformat(seen.replace("Z", "+00:00")) if seen else None
    except ValueError:
        seen = None
    plan = {"pro": "ChatGPT Pro", "plus": "ChatGPT Plus", "team": "ChatGPT Team"}.get(rl.get("plan_type"), rl.get("plan_type"))
    return {"plan": plan, "rows": rows, "credits": balance, "seen": seen, "error": None}


def grok_usage(root):
    db = sqlite3.connect((root / "grok-jobs.sqlite3").as_uri() + "?mode=ro", uri=True)  # read-only; never creates the file
    day_ago = time.time() - 86400
    today = waiting = 0
    for created, state in db.execute("SELECT created,state FROM jobs"):
        today += (created or 0) > day_ago
        waiting += state == "pending"
    db.close()
    return {"today": today, "waiting": waiting}


GREEN, YELLOW, RED, GREY = 0x3BA55C, 0xFAA61A, 0xED4245, 0x80848E


def bar(pct, cells=10):
    filled = round(min(max(pct, 0), 100) / 100 * cells)
    block = "🟩" if pct < 60 else "🟨" if pct < 85 else "🟥"
    return block * filled + "⬜" * (cells - filled) + f"  **{pct:.0f}%**"


def _ts(dt, style="f"):
    return f"<t:{int(dt.timestamp())}:{style}>"


def _fields(rows):
    fields = []
    for label, pct, reset in rows:
        tail = f"{100 - pct:.0f}% left" + (f" · resets {_ts(reset)} ({_ts(reset, 'R')})" if reset else "")
        fields.append({"name": label, "value": f"{bar(pct)}\n{tail}", "inline": False})
    return fields


def _color(rows):
    top = max((pct for _, pct, _ in rows), default=None)
    return GREY if top is None else GREEN if top < 60 else YELLOW if top < 85 else RED


def _safe(fn):
    try:
        return fn()
    except (OSError, ValueError, KeyError, subprocess.SubprocessError, sqlite3.Error) as exc:
        return {"rows": [], "plan": None, "error": type(exc).__name__}


def embeds(root):
    """Three Discord embed dicts: ClaudeCode, Codex, Grok."""
    root = Path(root)
    c, x, g = (_safe(lambda f=f: f(root)) for f in (claude_usage, codex_usage, grok_usage))
    now = datetime.now(timezone.utc)
    claude = {"title": "ClaudeCode · " + (c.get("plan") or "subscription"), "color": _color(c["rows"]),
              "fields": _fields(c["rows"]) or [{"name": "Usage unavailable", "value": c.get("error") or "-"}]}
    codex_fields = _fields(x.get("rows", [])) or [{"name": "Usage unavailable", "value": x.get("error") or "-"}]
    if x.get("credits") is not None:
        codex_fields.append({"name": "💳 Extra credits", "value": f"**{x['credits']:,.0f}** left", "inline": False})
    codex = {"title": "Codex · " + (x.get("plan") or "subscription"), "color": _color(x.get("rows", [])),
             "fields": codex_fields}
    if x.get("seen"):
        codex["description"] = f"As of Codex's last run ({_ts(x['seen'], 'R')})"
    grok = {"title": "Grok", "color": GREY,
            "description": (f"Grok exposes no usage · **{g['today']}** relay jobs in the last 24 hours, **{g['waiting']}** waiting"
                            if "today" in g else f"Unavailable: {g.get('error')}"),
            "footer": {"text": "Refreshes every 15 minutes · @Grok usage refreshes now"},
            "timestamp": now.isoformat()}
    return [claude, codex, grok]


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2:
        raise SystemExit("usage: usage_board.py RUNTIME_DIRECTORY")
    print(json.dumps(embeds(sys.argv[1]), ensure_ascii=False, indent=1))
