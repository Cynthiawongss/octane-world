"""Run the Discord-to-Grok webhook and GitHub delivery loop in a private runtime."""
import argparse
import asyncio
import json
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

import discord

import usage_board
import progress_board

# Role names come from the keys of "hooks" in grok-routing.json, plus optional "aliases".
ROLE_NAME = re.compile(r"[a-z][a-z0-9-]{0,23}")
REQUEST = re.compile(r"(\S+?)\s*#([1-9]\d{0,9})\s+(.{1,1200})", re.S)
STATUS_WORDS = {"status", "状态"}
USAGE_WORDS = {"usage", "用量"}
USAGE_SECONDS = 15 * 60
PROGRESS_SECONDS = 15
PROGRESS_MIN_SECONDS = 20
MIN_GH = (2, 48)  # gh api --slurp
# "@Grok open /shared/<task>/<file>" from the owner or a worker opens the file on the host, in its default app.
SHARED_REF = re.compile(r"(/shared/[\w\-./]+\.[A-Za-z0-9]+)")  # also matches inside a host path ending in /shared/...
PICTURES = (".pdf", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg")
OPEN_TYPES = {".html", ".htm", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".pdf", ".md", ".txt", ".json", ".csv", ".mp4"}


def check_hook(hook):
    url = urllib.parse.urlsplit(hook["url"])
    if url.scheme != "https" or not url.hostname or url.username or url.password or not hook.get("key"):
        raise ValueError("Use the HTTPS endpoint and key copied from the routine.")
    return url


def check_gh():
    try:
        out = subprocess.check_output(["gh", "--version"], text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        raise SystemExit("Install the GitHub CLI and run `gh auth login` on this host.") from None
    found = re.search(r"(\d+)\.(\d+)", out)
    if not found or tuple(map(int, found.groups())) < MIN_GH:
        raise SystemExit("Update the GitHub CLI to 2.48 or newer.")


def post_hook(hook, payload):
    url = check_hook(hook)
    # A redirect must never forward the bearer key to another host.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args):
            return None
    req = urllib.request.Request(url.geturl(), data=json.dumps(payload).encode(), headers={
        "Authorization": "Bearer " + hook["key"], "Content-Type": "application/json"})
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=25) as res:
        if res.status != 200:
            raise ValueError("Grok did not confirm acceptance.")


def gh(repo, path, paginate=False):
    args = ["gh", "api", "repos/" + repo + path]
    if paginate:
        args.extend(["--paginate", "--slurp"])
    raw = subprocess.check_output(args, stderr=subprocess.DEVNULL, timeout=60)
    return json.loads(raw)


class Relay(discord.Client):
    def __init__(self, cfg, root):
        super().__init__(intents=discord.Intents.default(), allowed_mentions=discord.AllowedMentions.none())
        self.cfg = cfg
        self.root = root
        self.db = sqlite3.connect(root / "grok-jobs.sqlite3")
        self.db.execute("CREATE TABLE IF NOT EXISTS jobs (key TEXT PRIMARY KEY, issue INTEGER, channel TEXT, state TEXT)")
        if "created" not in {row[1] for row in self.db.execute("PRAGMA table_info(jobs)")}:
            with self.db:
                self.db.execute("ALTER TABLE jobs ADD COLUMN created INTEGER")
                self.db.execute("UPDATE jobs SET created=? WHERE created IS NULL", (int(time.time()),))
        if "requester" not in {row[1] for row in self.db.execute("PRAGMA table_info(jobs)")}:
            with self.db:
                self.db.execute("ALTER TABLE jobs ADD COLUMN requester TEXT")
        self.pending_seconds = int(float(cfg.get("pending_hours", 72)) * 3600)
        self.aliases = {k.casefold(): v for k, v in cfg.get("aliases", {}).items()}
        self.owner_only = set(cfg.get("owner_only", ["desk"]))
        self.worker = None
        self.usage_worker = None
        self.progress_worker = None
        self.shared = (root / "shared").resolve()
        self.open_port = int(cfg.get("open_port", 8765))
        self.opened = {}
        if cfg.get("open_files", True):
            self.serve_shared()

    def serve_shared(self):
        """Serve /shared at http://127.0.0.1:<open_port>/ on the host only, so links in replies are clickable."""
        import functools, http.server, threading

        class Quiet(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *args):
                pass
        try:
            httpd = http.server.ThreadingHTTPServer(("127.0.0.1", self.open_port),
                                                    functools.partial(Quiet, directory=str(self.shared)))
        except OSError as exc:
            print(f"Shared file server not started: {exc!r}", flush=True)
            return
        threading.Thread(target=httpd.serve_forever, daemon=True).start()

    def default_page(self, issue):
        """The task's newest index.html in any version folder (v2/, v3/ ...), else its newest HTML file."""
        folder = self.shared / str(issue)
        if not folder.is_dir():
            return None
        pages = [f for f in folder.rglob("*.htm*") if "verification" not in f.relative_to(folder).parts]
        pages.sort(key=lambda f: f.stat().st_mtime)
        index = [f for f in pages if f.name == "index.html"]
        return (index or pages or [None])[-1]

    async def open_requests(self, msg, body):
        """Open each /shared file named after "open" in body and reply with its local link. True if any matched."""
        if not self.cfg.get("open_files", True):
            return False
        req = REQUEST.fullmatch(body)
        if req and (req.group(1).casefold() in self.aliases or req.group(1) in self.cfg.get("hooks", {})):
            return False  # a role request, even if it names files
        # any /shared/... path, also inside a host path such as /home/me/runtime/shared/42/v2/index.html
        paths = SHARED_REF.findall(body)
        if paths and not re.search(r"open|打开|打開|看|show", body, re.I):
            return False  # a path in another request (research, status) is not an open request
        if not paths:
            # "@Grok open", "@Grok open #42", "show me the latest version": the task's newest page
            if not re.search(r"open|打开|打開|看看|看一下|给我看|最新|latest|show", body, re.I) or len(body) > 80:
                return False
            m = re.search(r"[#＃]\s*(\d+)", body)
            issue = (m and m.group(1)) or next(iter(re.findall(r"[#＃]\s*(\d+)", getattr(msg.channel, "name", "") or "")), None)
            page = self.default_page(issue) if issue else None
            if not page:
                await msg.reply("Nothing to open. In a task thread send `@Grok open`, or name it: `@Grok open #42` or"
                                " `@Grok open /shared/42/<file>`.", mention_author=False)
                return True
            paths = ["/shared/" + page.relative_to(self.shared).as_posix()]
        opener = shutil.which("open") or shutil.which("xdg-open")
        done, refused = [], []
        for path in dict.fromkeys(paths):
            if path in self.opened.setdefault(msg.id, set()):
                continue  # streamed replies are edited several times
            self.opened[msg.id].add(path)
            f = (self.shared / path.removeprefix("/shared/")).resolve()
            if self.shared not in f.parents or f.suffix.lower() not in OPEN_TYPES or not f.is_file() or not opener:
                refused.append(path)
                continue
            await asyncio.to_thread(subprocess.run, [opener, str(f)], stdin=subprocess.DEVNULL)
            done.append(f"http://127.0.0.1:{self.open_port}/{f.relative_to(self.shared).as_posix()}")
        if done:
            await msg.add_reaction("📂")
            await msg.reply("Opened on the host:\n" + "\n".join(done), mention_author=False, suppress_embeds=True)
        if refused:
            await msg.reply("Not opened (outside /shared, unsupported type, missing, or no opener): " + ", ".join(refused),
                            mention_author=False)
        return True

    async def on_message_edit(self, before, after):
        # OpenAB streams a reply by editing it; catch an open line that appears only in the final text.
        if (after.guild and self.user in after.mentions
                and str(after.author.id) in (self.cfg["bots"]["claude"], self.cfg["bots"]["codex"])):
            await self.open_requests(after, re.split(rf"<@!?{self.user.id}>", after.content)[-1].strip())

    def usage_state(self):
        path = self.root / "usage-board.json"
        return json.loads(path.read_text()) if path.is_file() else {}

    async def refresh_usage(self):
        """Edit the board message in usage_channel in place, posting it once, and return the embeds."""
        em = [discord.Embed.from_dict(d) for d in await asyncio.to_thread(usage_board.embeds, self.root)]
        channel = self.cfg.get("usage_channel")
        if not channel:
            return em
        state = self.usage_state()
        room = self.get_channel(int(channel)) or await self.fetch_channel(int(channel))
        board = None
        if state.get("channel") == channel and state.get("message"):
            try:
                board = await room.fetch_message(int(state["message"]))
                await board.edit(content=None, embeds=em)
            except discord.NotFound:
                board = None
        if board is None:
            board = await room.send(embeds=em)
            (self.root / "usage-board.json").write_text(json.dumps({"channel": channel, "message": str(board.id)}))
        return em

    async def usage_loop(self):
        while not self.is_closed():
            try:
                await self.refresh_usage()
            except (OSError, ValueError, discord.DiscordException) as exc:
                print("Usage board refresh failed:", repr(exc), flush=True)
            await asyncio.sleep(USAGE_SECONDS)

    async def replied_after(self, room, service, message_id):
        """True once the worker has posted in the room after the request it is answering."""
        async for m in room.history(after=discord.Object(id=int(message_id)), limit=50):
            if str(m.author.id) == self.cfg["bots"][service]:
                return True
        return False

    async def auto_open(self, cards, room, turn):
        """When a worker's finished reply mentions the owner and names files in /shared, open them on the host.
        Works whatever the worker's role notes say, so threads started before a notes change are covered too."""
        done = cards.setdefault("_opened", [])
        mid = turn["sender"]["message_id"]
        text = turn.get("text") or ""
        # a real mention of the owner (a gate), not the owner's ID quoted in a handoff
        if not self.cfg.get("open_files", True) or mid in done or not re.search(rf"<@!?{self.cfg['owner']}>", text):
            return
        if re.search(rf"<@!?{self.user.id}>\s*(?:open|打开|打開)", text, re.I):
            return  # the worker asked Grok to open it; the mention handler does that
        done.append(mid)
        del done[:-200]
        (self.root / "progress-cards.json").write_text(json.dumps(cards))  # a later failure must not reopen it
        opener = shutil.which("open") or shutil.which("xdg-open")
        files = []
        for ref in dict.fromkeys(SHARED_REF.findall(text)):
            f = (self.shared / ref.removeprefix("/shared/")).resolve()
            if self.shared in f.parents and f.suffix.lower() in OPEN_TYPES and f.is_file():
                files.append(f)
        pages = [f for f in files if f.suffix.lower() in (".html", ".htm")] or [f for f in files if f.suffix.lower() in PICTURES]
        links = []
        for f in pages[:3] if opener else []:
            await asyncio.to_thread(subprocess.run, [opener, str(f)], stdin=subprocess.DEVNULL)
            links.append(f"http://127.0.0.1:{self.open_port}/{f.relative_to(self.shared).as_posix()}")
        if links:
            room_id = int(turn["sender"].get("thread_id") or turn["sender"].get("channel_id"))
            room = room or self.get_channel(room_id) or await self.fetch_channel(room_id)
            await room.send("📂 Opened in your browser on the host, no terminal needed:\n" + "\n".join(links),
                            suppress_embeds=True)

    async def progress_once(self, cards):
        """One live card per worker per room, for turns that run longer than PROGRESS_MIN_SECONDS."""
        for service in ("claude", "codex"):
            turn = await asyncio.to_thread(progress_board.current, self.root, service)
            if not turn or not turn["sender"].get("message_id"):
                continue
            s = turn["sender"]
            if turn["done"] and time.time() - turn["start"] < 1800:
                await self.auto_open(cards, None, turn)  # from the log alone: a flaky connection cannot delay it
            room_id = int(s.get("thread_id") or s.get("channel_id") or 0)
            key = f"{service}-{room_id}"
            card = cards.get(key)
            if card and card["turn"] == s["message_id"] and card.get("finished"):
                continue
            room = self.get_channel(room_id) or await self.fetch_channel(room_id)
            idle = time.time() - turn["last"]
            finished = turn["done"] or (idle > 20 and await self.replied_after(room, service, s["message_id"]))
            if finished and time.time() - turn["start"] < 1800:
                await self.auto_open(cards, room, turn)
            if not card or card["turn"] != s["message_id"]:
                age = time.time() - turn["start"]
                if finished or age < PROGRESS_MIN_SECONDS or age > 1800:
                    continue
                if card:
                    try:
                        await room.get_partial_message(card["message"]).delete()
                    except discord.DiscordException:
                        pass
                msg = await room.send(embed=discord.Embed.from_dict(progress_board.embed(self.root, service, turn)))
                cards[key] = card = {"turn": s["message_id"], "message": msg.id}
            else:
                await room.get_partial_message(card["message"]).edit(
                    embed=discord.Embed.from_dict(progress_board.embed(self.root, service, turn, finished)))
            if finished:
                card["finished"] = True
                progress_board.record(self.root, service, turn["last"] - turn["start"], len(turn["steps"]))
        for k in [k for k in cards if k != "_opened"][:-200]:
            cards.pop(k)
        (self.root / "progress-cards.json").write_text(json.dumps(cards))

    async def progress_loop(self):
        try:
            cards = json.loads((self.root / "progress-cards.json").read_text())
        except (OSError, ValueError):
            cards = {}
        while not self.is_closed():
            try:
                # one hung request or unexpected error must not stop cards and auto-open for good
                await asyncio.wait_for(self.progress_once(cards), 120)
            except Exception as exc:  # noqa: BLE001 - the loop must survive anything
                print("Progress card failed:", repr(exc), flush=True)
            await asyncio.sleep(PROGRESS_SECONDS)

    async def on_ready(self):
        if str(self.user.id) != self.cfg["bots"]["grok"]:
            await self.close()
            raise ValueError("Grok token belongs to a different bot.")
        if self.worker is None or self.worker.done():
            self.worker = asyncio.create_task(self.collect())
        if self.cfg.get("usage_channel") and (self.usage_worker is None or self.usage_worker.done()):
            self.usage_worker = asyncio.create_task(self.usage_loop())
        if self.cfg.get("progress_cards", True) and (self.progress_worker is None or self.progress_worker.done()):
            self.progress_worker = asyncio.create_task(self.progress_loop())

    async def on_message(self, msg):
        cfg = self.cfg
        if not msg.guild or self.user not in msg.mentions:
            return
        room = str(msg.channel.id)
        rooms = set(cfg["channels"]) | ({cfg["usage_channel"]} if cfg.get("usage_channel") else set())
        # any_channel: every server and channel the bot was invited to; the author check below still applies.
        if not cfg.get("any_channel") and (str(msg.guild.id) != cfg["guild"] or (
                room not in rooms and str(getattr(msg.channel, "parent_id", "")) not in rooms)):
            return
        if str(msg.author.id) not in (cfg["owner"], cfg["bots"]["claude"], cfg["bots"]["codex"]):
            return
        # Use only the text after the last @Grok mention; bots may prefix status lines.
        body = re.split(rf"<@!?{self.user.id}>", msg.content)[-1].strip()
        if not body and str(msg.author.id) != cfg["owner"]:
            return  # a bot's long reply can split right after the mention; its request follows in the next message
        if await self.open_requests(msg, body):
            return
        if body.lower() in USAGE_WORDS:
            if str(msg.author.id) != cfg["owner"]:
                return
            em = await self.refresh_usage()
            if room == cfg.get("usage_channel"):
                await msg.add_reaction("✅")
            else:
                await msg.reply(embeds=em, mention_author=False)
            return
        if body.lower() in STATUS_WORDS:
            await msg.reply("Configured routes: " + (", ".join(sorted(cfg["hooks"])) or "none"), mention_author=False)
            return
        match = REQUEST.fullmatch(body)
        role = match and self.aliases.get(match[1].casefold(), match[1].lower())
        if not match or role not in cfg["hooks"]:
            names = ", ".join(sorted(cfg["hooks"])) or "none configured"
            await msg.reply(f"Use @Grok <role> #123 your question. Roles: {names}. Or @Grok status.", mention_author=False)
            return
        _, issue, task = match.groups()
        if role in self.owner_only and str(msg.author.id) != cfg["owner"]:
            await msg.reply(f"The {role} route accepts requests from the owner.", mention_author=False)
            return
        if not cfg["delivery_authors"]:
            await msg.reply("Configure the role webhook and its authorized delivery author first.", mention_author=False)
            return
        key = f"OW-{msg.id}"
        try:
            issue_data = await asyncio.to_thread(gh, cfg["repo"], "/issues/" + issue)
            if "pull_request" in issue_data:
                raise ValueError("Use an issue.")
        except (ValueError, OSError, subprocess.SubprocessError):
            await msg.reply("I could not verify that issue in the configured repository.", mention_author=False)
            return
        with self.db:
            row = self.db.execute("INSERT OR IGNORE INTO jobs (key, issue, channel, state, created, requester) VALUES (?, ?, ?, 'pending', ?, ?)",
                                  (key, int(issue), room, int(time.time()), str(msg.author.id)))
        if row.rowcount == 0:
            return
        payload = {"task_id": key, "issue": issue_data["html_url"], "task": task,
                   "role": role, "reply_prefix": "Delivery " + key}
        try:
            await asyncio.to_thread(post_hook, cfg["hooks"][role], payload)
        except (OSError, ValueError, KeyError):
            # A network timeout can follow successful acceptance. Keep watching for its result.
            await msg.reply(f"Acceptance unconfirmed for {key}. Check the routine run before retrying.", mention_author=False)
            return
        await msg.reply(f"Grok accepted {key} for issue #{issue}.", mention_author=False)

    async def collect(self):
        authors = {login.casefold() for login in self.cfg["delivery_authors"]}
        while not self.is_closed():
            jobs = self.db.execute("SELECT key,issue,channel,created,requester FROM jobs WHERE state='pending'").fetchall()
            for key, issue, channel, created, requester in jobs:
                try:
                    if time.time() - (created or 0) > self.pending_seconds:
                        room = self.get_channel(int(channel)) or await self.fetch_channel(int(channel))
                        await room.send(f"{key} expired without a matching delivery comment on issue #{issue}. "
                                        "Check the native run, then send a new request if needed.")
                        with self.db:
                            self.db.execute("UPDATE jobs SET state='expired' WHERE key=?", (key,))
                        continue
                    pages = await asyncio.to_thread(gh, self.cfg["repo"], f"/issues/{issue}/comments?per_page=100", True)
                    for comment in (c for page in pages for c in page):
                        lines = (comment.get("body") or "").strip().splitlines()
                        if not lines or lines[0] != "Delivery " + key or comment["user"]["login"].casefold() not in authors:
                            continue
                        room = self.get_channel(int(channel)) or await self.fetch_channel(int(channel))
                        # Mention the requester so a bot that dispatched the task continues the workflow.
                        ping = f"<@{requester}> " if requester else ""
                        mentions = (discord.AllowedMentions(users=[discord.Object(id=int(requester))])
                                    if requester else discord.AllowedMentions.none())
                        # Discord shows only the start, and workers may not reach a private repository: keep the full answer in /shared.
                        folder = self.root / "shared" / str(issue)
                        folder.mkdir(parents=True, exist_ok=True)
                        (folder / f"grok-{key}.md").write_text("\n".join(lines[1:]) + "\n\nSource: " + comment["html_url"] + "\n")
                        await room.send(ping + f"Delivery {key}\nFull text: /shared/{issue}/grok-{key}.md\n"
                                        + "\n".join(lines[1:])[:1400] + "\n" + comment["html_url"],
                                        suppress_embeds=True, allowed_mentions=mentions)
                        with self.db:
                            self.db.execute("UPDATE jobs SET state='done' WHERE key=?", (key,))
                        break
                except (ValueError, OSError, subprocess.SubprocessError, discord.DiscordException):
                    print("Delivery check deferred for", key, flush=True)
            await asyncio.sleep(30)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    root = parser.parse_args().directory
    cfg = json.loads((root / "grok-routing.json").read_text())
    if cfg["hooks"] and not re.fullmatch(r"[\w.-]+/[\w.-]+", cfg["repo"]):
        parser.error("Set repo to owner/repository before enabling hooks.")
    for role, hook in cfg["hooks"].items():
        if not ROLE_NAME.fullmatch(role):
            parser.error(f"Rename hook {role!r}: use lowercase letters, digits or hyphens.")
        try:
            check_hook(hook)
        except (ValueError, KeyError, TypeError):
            parser.error(f"Fix the {role} hook: it needs an https url and a key.")
    if cfg["hooks"]:
        check_gh()
    token = (root / "grok.env").read_text().strip().split("=", 1)[1]
    Relay(cfg, root).run(token, log_handler=None)


if __name__ == "__main__":
    main()
