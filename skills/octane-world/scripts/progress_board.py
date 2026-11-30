"""Live progress cards: what a worker is doing right now, and for how long.

Reads the newest ClaudeCode / Codex session log inside each worker (no model call,
no plan usage) and turns the current turn into a Discord embed: elapsed time, what
the worker last said, its latest steps, and how long similar turns took before.
OpenAB tells each turn which Discord channel and thread it came from, so a card
works in any room the workers answer in.

Preview from the runtime directory's parent:
    python3 progress_board.py "$RUNTIME"
"""
import json
import os
import re
import shutil
import statistics
import subprocess
import time
from datetime import datetime
from pathlib import Path

DOCKER = shutil.which("docker") or os.path.expanduser("~/.docker/bin/docker")
NAMES = {"claude": "ClaudeCode", "codex": "Codex"}
LATEST = {
    "claude": 'f=$(ls -t ~/.claude/projects/-work/*.jsonl 2>/dev/null | head -1); [ -n "$f" ] && tail -n 600 "$f"',
    "codex": 'f=$(ls -t $(find ~/.codex/sessions -name "*.jsonl" 2>/dev/null) 2>/dev/null | head -1); [ -n "$f" ] && tail -n 1500 "$f"',
}
SENDER = re.compile(r"<sender_context>\s*(\{.*?\})\s*(?:</sender_context>|$)", re.S)
STALL = 180  # seconds without a new step before the card warns


def _exec(root, service, script, timeout=30):
    return subprocess.run(
        [DOCKER, "compose", "-f", str(root / "compose.yaml"), "exec", "-T", service, "sh", "-c", script],
        capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL,
    ).stdout


def _ts(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()


def _short(text, n=90):
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[: n - 1] + "…"


def _sender(text):
    m = SENDER.search(text)
    if not m:
        return None
    try:
        return json.loads(m.group(1).replace('\\"', '"'))
    except ValueError:
        return None


def _claude_turns(lines):
    turns = []
    for line in lines:
        try:
            e = json.loads(line)
        except ValueError:
            continue
        msg = e.get("message") or {}
        content = msg.get("content")
        when = e.get("timestamp")
        if not when:
            continue
        t = _ts(when)
        blocks = content if isinstance(content, list) else [{"type": "text", "text": content or ""}]
        if e.get("type") == "user":
            for b in blocks:
                s = b.get("type") == "text" and _sender(b.get("text") or "")
                if s:
                    turns.append({"sender": s, "start": t, "last": t, "steps": [], "done": False, "text": ""})
            continue
        if e.get("type") != "assistant" or not turns:
            continue
        turn = turns[-1]
        turn["last"] = t
        for b in blocks:
            kind = b.get("type")
            if kind == "thinking":
                if not turn["steps"] or turn["steps"][-1][1] != "💭 Thinking (ClaudeCode keeps its reasoning encrypted)":
                    turn["steps"].append((t, "💭 Thinking (ClaudeCode keeps its reasoning encrypted)"))
            elif kind == "tool_use":
                inp = b.get("input") or {}
                what = inp.get("description") or inp.get("url") or inp.get("file_path") or inp.get("command") or inp.get("query") or ""
                name = b.get("name", "").replace("mcp__claude_ai_", "")
                turn["steps"].append((t, f"🔧 {name}: {_short(what, 80)}"))
            elif kind == "text" and (b.get("text") or "").strip():
                turn["text"] += b["text"] + "\n"
                turn["steps"].append((t, "💬 " + _short(b["text"].strip().splitlines()[0], 90)))
        if msg.get("stop_reason") == "end_turn":
            turn["done"] = True
    return turns


def _codex_turns(lines):
    turns = []
    for line in lines:
        try:
            e = json.loads(line)
        except ValueError:
            continue
        p = e.get("payload") or {}
        when = e.get("timestamp")
        if e.get("type") != "event_msg" or not when:
            continue
        t = _ts(when)
        if p.get("type") == "task_complete" and turns:
            turns[-1]["done"] = True
            turns[-1]["last"] = t
            continue
        if p.get("type") != "item_completed":
            continue
        item = p.get("item") or {}
        kind = item.get("type")
        if kind == "UserMessage":
            text = " ".join(c.get("text", "") for c in item.get("content") or [] if isinstance(c, dict))
            s = _sender(text)
            if s:
                turns.append({"sender": s, "start": t, "last": t, "steps": [], "done": False, "text": ""})
            continue
        if not turns:
            continue
        turn = turns[-1]
        turn["last"] = t
        if kind == "Reasoning":
            for title in item.get("summary_text") or []:
                turn["steps"].append((t, "💭 " + _short(title.strip("* "), 80)))
        elif kind == "AgentMessage":
            text = " ".join(c.get("text", "") for c in item.get("content") or [] if isinstance(c, dict)).strip()
            if text:
                turn["text"] += text + "\n"
                turn["steps"].append((t, "💬 " + _short(text.splitlines()[0], 90)))
        elif kind == "CommandExecution":
            cmd = item.get("command") or []
            line = (cmd[-1] if cmd else "").split("<<")[0].split("\n")[0]
            turn["steps"].append((t, "⚙️ Ran: " + _short(line, 50)))
        elif kind == "Extension":
            turn["steps"].append((t, "🌐 Web: " + _short(item.get("query") or item.get("kind") or "", 70)))
        elif kind == "FileChange":
            files = [c.get("path", "") for c in item.get("changes") or [] if isinstance(c, dict)]
            turn["steps"].append((t, "📝 Edited: " + _short(", ".join(files) or "-", 70)))
    return turns


def current(root, service):
    """The newest turn of one worker: sender context, start, last step time, steps, done flag."""
    lines = _exec(root, service, LATEST[service]).splitlines()
    turns = (_claude_turns if service == "claude" else _codex_turns)(lines)
    return turns[-1] if turns else None


def history(root):
    try:
        return json.loads((root / "progress-history.json").read_text())
    except (OSError, ValueError):
        return {}


def record(root, service, seconds, steps):
    h = history(root)
    h.setdefault(service, []).append([round(seconds), steps])
    h[service] = h[service][-30:]
    (root / "progress-history.json").write_text(json.dumps(h))


def _mmss(seconds):
    m, s = divmod(int(seconds), 60)
    return f"{m}m {s:02d}s" if m else f"{s}s"


def embed(root, service, turn, finished=False, now=None):
    now = now or time.time()
    name = NAMES[service]
    size = lambda n: 0 if n <= 3 else 1 if n <= 20 else 2
    bucket = size(len(turn["steps"]))
    past = [sec for sec, n in history(root).get(service, []) if size(n) == bucket]
    kind = ("quick replies (up to 3 steps)", "small jobs (4-20 steps)", "big jobs (over 20 steps)")[bucket]
    elapsed = (turn["last"] if finished else now) - turn["start"]
    idle = now - turn["last"]
    if finished:
        title, color = f"✅ {name} done in {_mmss(elapsed)}", 0x3BA55C
    elif idle > STALL:
        title, color = f"⚠️ {name}: no new step for {_mmss(idle)}", 0xED4245
    else:
        title, color = f"⏳ {name} working · step {len(turn['steps'])}", 0xFAA61A
    lines = [f"Started <t:{int(turn['start'])}:T> (<t:{int(turn['start'])}:R>) · elapsed **{_mmss(elapsed)}**"]
    if past:
        lines.append(f"{name} {kind}: usually **{_mmss(statistics.median(past))}**, longest {_mmss(max(past))} ({len(past)} runs)")
    else:
        lines.append(f"No history yet for {name} {kind}; typical times appear after a few runs")
    said = [x for _, x in turn["steps"] if x.startswith("💬 ")]
    if said and not finished:
        lines.append("**Latest note:** " + said[-1][2:])
    if not finished and idle > STALL:
        lines.append("It may be waiting on a slow command, or stuck. If nothing moves for a few more minutes, ask `@" + name + " where are you?`")
    steps = [x for x in turn["steps"] if not x[1].startswith("💬 ")][-7:]
    body = "\n".join(f"`{datetime.fromtimestamp(t).strftime('%H:%M:%S')}` {s}" for t, s in steps) or "(no steps yet)"
    return {
        "title": title, "color": color, "description": "\n".join(lines),
        "fields": [{"name": "Latest steps" if not finished else "Last steps", "value": body[-1024:], "inline": False}],
        "footer": {"text": "Updates every 15 s · read from local logs, uses no plan quota"},
    }


if __name__ == "__main__":
    import sys
    runtime = Path(sys.argv[1]).resolve()
    for svc in NAMES:
        tr = current(runtime, svc)
        print(svc, json.dumps(tr and {**tr, "steps": tr["steps"][-5:]}, ensure_ascii=False, default=str)[:900])
