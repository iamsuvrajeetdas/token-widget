"""Self-check: python3 test_widget.py  (uses fake data in a temp folder, never your real logs)."""
import json, os, sqlite3, tempfile
from pathlib import Path

tmp = Path(tempfile.mkdtemp())
os.environ.update(TW_CLAUDE_DIR=str(tmp / "projects"), TW_HERMES_DB=str(tmp / "state.db"),
                  TW_LEDGER=str(tmp / "ledger.json"))
import widget  # noqa: E402  (env must be set first)

def msg(mid, ts, model="claude-opus-5-5", cwd="/Users/x/Code/projects/personal/shop/src", inp=10, out=5, cw=100, cr=1000):
    return json.dumps({"type": "assistant", "requestId": "r" + mid, "timestamp": ts, "cwd": cwd,
                       "message": {"id": mid, "model": model, "usage": {
                           "input_tokens": inp, "output_tokens": out,
                           "cache_creation_input_tokens": cw, "cache_read_input_tokens": cr}}})

# Local noon, so the day never shifts with the time zone.
def at(day):
    return widget.datetime.fromisoformat(day + "T12:00:00").astimezone().isoformat()

proj = tmp / "projects" / "-x"
proj.mkdir(parents=True)
old = proj / "old.jsonl"
old.write_text(msg("a", at("2026-12-18")) + "\n")
(proj / "new.jsonl").write_text("\n".join([
    msg("b", at("2026-12-20")),
    msg("b", at("2026-12-20")),                    # same message logged twice: count once
    msg("c", at("2026-12-20"), model="<synthetic>"),  # error placeholder: skip
    "not json",
]) + "\n")

db = sqlite3.connect(tmp / "state.db")
db.executescript("""create table sessions(id text, cwd text, git_repo_root text);
create table session_model_usage(session_id text, model text, input_tokens int, output_tokens int,
  cache_read_tokens int, cache_write_tokens int, last_seen real);
insert into sessions values ('s1', '/Users/x/bot', null);""")
noon = widget.datetime.fromisoformat("2026-12-20T12:00:00").timestamp()
db.execute("insert into session_model_usage values ('s1','claude-sonnet-5-5',1,2,50,3,?)", (noon,))
db.commit()

t = widget.totals("2026-12-20")
assert t["today"] == 115 + 6, t["today"]          # Claude Code 10+100+5, Hermes 1+3+2
assert t["all"] == 115 * 2 + 6, t["all"]
assert t["cache_today"] == 1000 + 50
assert t["models"]["Opus 5.5"] == [115, 230]
assert t["models"]["Sonnet 5.5"] == [6, 6]
assert t["projects"]["shop · Claude Code"] == [115, 230]
assert t["projects"]["bot · Hermes"] == [6, 6]

# Claude Code deletes old logs after 30 days: the saved ledger must keep the all-time total.
old.unlink()
assert widget.totals("2026-12-20")["all"] == 115 * 2 + 6

assert widget.project("/Users/x/Code/projects/personal") == "Code workspace"
assert widget.project("/Users/x/Code") == "Code workspace"
assert widget.project("/Users/x/Code/skills/community/pstack") == "skills"
assert widget.project("/private/tmp/abc") == "scratch"
assert widget.fmt(950) == "950" and widget.fmt(1_250_000) == "1.2M"
assert widget.pretty("claude-sonnet-5-20260101") == "Sonnet 5"
out = widget.render(widget.totals("2026-12-20"))
assert out[0].startswith("121 today · 236 total"), out[0]
assert "since Dec 18: 236" in out[2], out[2]
print("all checks passed")
