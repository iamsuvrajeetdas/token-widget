#!/usr/bin/python3
# <swiftbar.title>AI tokens</swiftbar.title>
# <swiftbar.desc>AI coding tokens today and all time, by model and by project.</swiftbar.desc>
"""Menu bar widget (SwiftBar plugin): AI coding tokens today and all time, by model and by project.

Reads Claude Code (~/.claude/projects), Hermes (~/.hermes/state.db), Codex (~/.codex/sessions)
and Antigravity (~/.gemini/antigravity-cli). Read-only, offline. Grok keeps usage on xAI's servers only.
"Tokens" = new work: input + output + text newly written to the prompt cache.
Cache re-reads are shown on their own line, because they would inflate totals 10-50x.
"""
import json, os, re, sqlite3
from urllib.parse import unquote
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

HOME = Path.home()
CLAUDE_DIR = Path(os.environ.get("TW_CLAUDE_DIR", HOME / ".claude/projects"))
HERMES_DB = Path(os.environ.get("TW_HERMES_DB", HOME / ".hermes/state.db"))
CODEX_DIR = Path(os.environ.get("TW_CODEX_DIR", HOME / ".codex/sessions"))
AGY_DIR = Path(os.environ.get("TW_AGY_DIR", HOME / ".gemini/antigravity-cli"))
LEDGER = Path(os.environ.get("TW_LEDGER", HOME / ".local/share/token-widget/ledger.json"))


def project(cwd):
    if not cwd:
        return "unknown"
    if "/scratch-workspaces/" in cwd or cwd.startswith(("/private/tmp", "/tmp")):
        return "scratch"
    m = re.search(r"/Code/projects/[^/]+/([^/]+)", cwd)  # subfolders count toward their project
    if m:
        return m.group(1)
    if re.search(r"/Code(/projects(/[^/]+)?)?/?$", cwd):  # the hub or a category folder, not a project
        return "Code workspace"
    m = re.search(r"/Code/([^/]+)", cwd)  # dotfiles, skills, docs
    return m.group(1) if m else (Path(cwd).name or cwd)


def claude_code():
    """{day: {"platform\\tmodel\\tfolder\\tkind": tokens}} from every Claude Code log.
    The raw folder is saved (not the project name), so naming fixes also apply to saved days."""
    seen, days = set(), defaultdict(lambda: defaultdict(int))
    for f in CLAUDE_DIR.rglob("*.jsonl"):
        with f.open(errors="replace") as fh:
            for line in fh:
                if '"usage"' not in line:
                    continue
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                m = e.get("message") or {}
                u, model = m.get("usage"), m.get("model", "")
                if e.get("type") != "assistant" or not u or model.startswith("<"):
                    continue
                key = (m.get("id"), e.get("requestId"))  # one reply is logged once per content block
                if key[0] and key in seen:
                    continue
                seen.add(key)
                day = local_day(e["timestamp"])
                k = "\t".join(("Claude Code", model, e.get("cwd") or "", ""))
                days[day][k + "new"] += (u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
                                         + u.get("output_tokens", 0))
                days[day][k + "cache"] += u.get("cache_read_input_tokens", 0)
    return days


def hermes():
    """[(day, key, tokens)]. Hermes keeps its own history, so it is read live, not saved in the ledger.
    shortcut: a Hermes session that spans days counts on its last day; fine while Hermes use is light."""
    if not HERMES_DB.exists():
        return []
    db = sqlite3.connect(f"file:{HERMES_DB}?mode=ro", uri=True)
    try:
        rows = db.execute("""select date(u.last_seen, 'unixepoch', 'localtime'), u.model,
                 coalesce(s.git_repo_root, s.cwd), u.input_tokens + u.cache_write_tokens + u.output_tokens,
                 u.cache_read_tokens
               from session_model_usage u join sessions s on s.id = u.session_id""").fetchall()
    finally:
        db.close()
    out = []
    for day, model, cwd, new, cache in rows:
        k = "\t".join(("Hermes", model, cwd or "", ""))
        out += [(day, k + "new", new), (day, k + "cache", cache)]
    return out


def local_day(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().date().isoformat()


def codex():
    """[(day, key, tokens)] from Codex session logs. Codex keeps its history, so it is read live.
    Each token_count event carries running totals; counting the change since the last one
    makes repeated events harmless."""
    out = []
    for f in CODEX_DIR.rglob("*.jsonl"):
        model, cwd, prev = "", "", {}
        with f.open(errors="replace") as fh:
            for line in fh:
                if '"token_count"' not in line and '"turn_context"' not in line and '"session_meta"' not in line:
                    continue
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                p = e.get("payload") or {}
                if e.get("type") in ("session_meta", "turn_context"):
                    cwd, model = p.get("cwd") or cwd, p.get("model") or model
                    continue
                tot = (p.get("info") or {}).get("total_token_usage")
                if p.get("type") != "token_count" or not tot:
                    continue
                try:
                    day = local_day(e["timestamp"])
                except (KeyError, ValueError, AttributeError):
                    continue  # odd line: skip it (its tokens land in the next event) rather than blank the menu
                if tot.get("input_tokens", 0) < prev.get("input_tokens", 0):
                    prev = {}  # running total restarted (e.g. after a resume): count it fresh
                d = {k: tot.get(k, 0) - prev.get(k, 0) for k in ("input_tokens", "cached_input_tokens", "output_tokens")}
                prev = tot
                k = "\t".join(("Codex", model or "codex", cwd, ""))
                out += [(day, k + "new", d["input_tokens"] - d["cached_input_tokens"] + d["output_tokens"]),
                        (day, k + "cache", d["cached_input_tokens"])]
    return out


def antigravity():
    """[(day, key, tokens)] from Antigravity (agy) transcripts; folders come from its chat index."""
    meta = AGY_DIR / "cache/conversation_metadata.json"
    try:
        convs = json.loads(meta.read_text()).get("conversations", {})
    except (OSError, ValueError):  # missing, or half-written while agy saves it
        convs = {}
    out = []
    for f in AGY_DIR.glob("brain/*/.system_generated/logs/transcript_full.jsonl"):
        uris = ((convs.get(f.parents[2].name) or {}).get("summary") or {}).get("WorkspaceURIs") or [""]
        cwd = unquote(uris[0].replace("file://", ""))
        with f.open(errors="replace") as fh:
            for line in fh:
                if '"input_tokens"' not in line:
                    continue
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                k = "\t".join(("Antigravity", e.get("model") or "gemini", cwd, ""))
                try:
                    day = local_day(e["created_at"])
                    new = e["input_tokens"] + (e.get("output_tokens") or 0)
                except (KeyError, ValueError, TypeError, AttributeError):
                    continue  # odd line: skip it rather than blank the whole menu
                out += [(day, k + "new", new), (day, k + "cache", e.get("cache_read_tokens") or 0)]
    return out


def totals(today=None):
    today = today or date.today().isoformat()
    ledger = json.loads(LEDGER.read_text()) if LEDGER.exists() else {}
    live = claude_code()
    # Claude Code deletes logs after 30 days, so finished days are saved once and read from the ledger.
    fresh = {d: v for d, v in live.items() if d < today and d not in ledger}
    if fresh:
        ledger.update(fresh)
        LEDGER.parent.mkdir(parents=True, exist_ok=True)
        tmp = LEDGER.with_suffix(".tmp")
        tmp.write_text(json.dumps(ledger))
        tmp.replace(LEDGER)  # atomic: a crash never leaves a half-written ledger
    rows = [(d, k, n) for d, v in ledger.items() if d < today for k, n in v.items()]
    rows += [(today, k, n) for k, n in live.get(today, {}).items()] + hermes() + codex() + antigravity()

    t = {"today": 0, "all": 0, "cache_today": 0, "cache_all": 0, "since": min([d for d, _, _ in rows] or [today]),
         "models": defaultdict(lambda: [0, 0]), "projects": defaultdict(lambda: [0, 0])}
    for day, k, n in rows:
        platform, model, cwd, kind = k.split("\t")
        is_today = day == today
        if kind == "cache":
            t["cache_all"] += n
            t["cache_today"] += n * is_today
            continue
        t["all"] += n
        t["today"] += n * is_today
        for bucket, name in (("models", pretty(model)), ("projects", f"{project(cwd)} · {platform}")):
            t[bucket][name][0] += n * is_today
            t[bucket][name][1] += n
    return t


def pretty(model):
    m = re.match(r"claude-([a-z]+)-(\d+)(?:-(\d{1,2})(?!\d))?", model)
    if m:
        return f"{m.group(1).title()} {m.group(2)}" + (f".{m.group(3)}" if m.group(3) else "")
    m = re.match(r"gpt-([\d.]+)(?:-(.+))?$", model)  # gpt-6-luna -> GPT-6 Luna
    if m:
        return f"GPT-{m.group(1)}" + (f" {m.group(2).replace('-', ' ').title()}" if m.group(2) else "")
    m = re.match(r"gemini-([a-z]+)(?:-(?:low|medium|high))?$", model)  # gemini-helium-high -> Gemini Helium
    return f"Gemini {m.group(1).title()}" if m else model


def fmt(n):
    for div, unit in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if n >= div:
            return f"{n / div:.1f}{unit}"
    return str(n)


def render(t):
    def table(title, rows):
        width = max([len(name) for name in rows] + [10])
        lines = ["---", f"{title} | size=11 color=gray"]
        for name, (day, total) in sorted(rows.items(), key=lambda r: -r[1][1]):
            lines.append(f"{name.ljust(width)}  today {fmt(day):>6}  ·  all {fmt(total):>6} | font=Menlo size=12")
        return lines

    since = datetime.fromisoformat(t["since"]).strftime("%b %-d")
    return [f"{fmt(t['today'])} today · {fmt(t['all'])} total | sfimage=flame.fill",
            "---",
            f"Today: {fmt(t['today'])} tokens  ·  All time since {since}: {fmt(t['all'])}",
            f"Re-read from cache (not counted): today {fmt(t['cache_today'])} · all {fmt(t['cache_all'])}"
            " | size=11 color=gray",
            *table("By model", t["models"]),
            *table("By project", t["projects"]),
            "---",
            "Grok: not counted (xAI keeps usage on its servers) | size=11 color=gray",
            "Refresh | refresh=true"]


if __name__ == "__main__":
    try:
        print("\n".join(render(totals())))
    except Exception as err:  # show the problem in the menu instead of a blank icon
        print(f"⚠ tokens\n---\n{type(err).__name__}: {err}")
