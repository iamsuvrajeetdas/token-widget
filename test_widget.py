"""Self-check: python3 test_widget.py  (uses fake data in a temp folder, never your real logs)."""
import json, os, sqlite3, tempfile
from pathlib import Path

tmp = Path(tempfile.mkdtemp())
os.environ.update(TW_CLAUDE_DIR=str(tmp / "projects"), TW_HERMES_DB=str(tmp / "state.db"),
                  TW_LEDGER=str(tmp / "ledger.json"), TW_CODEX_DIR=str(tmp / "codex"), TW_AGY_DIR=str(tmp / "agy"))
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

# Codex: running totals; a repeated event must add nothing.
def tc(ts, inp, cached, out):
    return json.dumps({"timestamp": ts, "type": "event_msg", "payload": {"type": "token_count", "info": {
        "total_token_usage": {"input_tokens": inp, "cached_input_tokens": cached, "output_tokens": out}}}})
cx = tmp / "codex" / "2026" / "12" / "20"
cx.mkdir(parents=True)
(cx / "rollout-1.jsonl").write_text("\n".join([
    json.dumps({"timestamp": at("2026-12-20"), "type": "session_meta", "payload": {"cwd": "/Users/x/Code/projects/personal/shop"}}),
    json.dumps({"timestamp": at("2026-12-20"), "type": "turn_context", "payload": {"model": "gpt-6-luna"}}),
    tc(at("2026-12-20"), 100, 60, 10),   # new 40+10, cache 60
    tc(at("2026-12-20"), 100, 60, 10),   # repeat: +0
    json.dumps({"type": "event_msg", "payload": {"type": "token_count", "info": {"total_token_usage": {"input_tokens": 100}}}}),  # no time: skipped
    tc(at("2026-12-20"), 300, 200, 30),  # new 60+20, cache 140
]) + "\n")

# Antigravity: per-step counts; the folder comes from its chat index.
logs = tmp / "agy" / "brain" / "conv1" / ".system_generated" / "logs"
logs.mkdir(parents=True)
(logs / "transcript_full.jsonl").write_text("\n".join([
    json.dumps({"type": "USER_INPUT", "created_at": at("2026-12-20"), "content": "hi"}),
    json.dumps({"type": "PLANNER_RESPONSE", "model": "gemini-helium-high", "created_at": at("2026-12-20"),
                "input_tokens": 40, "output_tokens": 4, "cache_read_tokens": 0}),
    json.dumps({"type": "PLANNER_RESPONSE", "input_tokens": 99}),  # no time: skipped, no crash
    json.dumps({"type": "PLANNER_RESPONSE", "model": "gemini-helium-high", "created_at": at("2026-12-20"),
                "input_tokens": 10, "output_tokens": 2, "cache_read_tokens": 30}),
]) + "\n")
(tmp / "agy" / "cache").mkdir()
(tmp / "agy" / "cache" / "conversation_metadata.json").write_text(json.dumps({"conversations": {"conv1": {
    "summary": {"WorkspaceURIs": ["file:///Users/x/Code/projects/personal/shop"]}}}}))

t = widget.totals("2026-12-20")
assert t["today"] == 115 + 6 + 130 + 56, t["today"]  # Claude Code 10+100+5, Hermes 1+3+2, Codex 50+80, agy 44+12
assert t["all"] == 115 * 2 + 6 + 130 + 56, t["all"]
assert t["cache_today"] == 1000 + 50 + 200 + 30, t["cache_today"]
assert t["models"]["GPT-6 Luna"] == [130, 130], t["models"]
assert t["models"]["Gemini Helium"] == [56, 56]
assert t["projects"]["shop · Codex"] == [130, 130]
assert t["projects"]["shop · Antigravity"] == [56, 56]
assert t["models"]["Opus 5.5"] == [115, 230]
assert t["models"]["Sonnet 5.5"] == [6, 6]
assert t["projects"]["shop · Claude Code"] == [115, 230]
assert t["projects"]["bot · Hermes"] == [6, 6]

# Claude Code deletes old logs after 30 days: the saved ledger must keep the all-time total.
old.unlink()
assert widget.totals("2026-12-20")["all"] == 115 * 2 + 6 + 186

assert widget.project("/Users/x/Code/projects/personal") == "Code workspace"
assert widget.project("/Users/x/Code") == "Code workspace"
assert widget.project("/Users/x/Code/skills/community/pstack") == "skills"
assert widget.project("/private/tmp/abc") == "scratch"
assert widget.fmt(950) == "950" and widget.fmt(1_250_000) == "1.2M"
assert widget.pretty("claude-sonnet-5-20260101") == "Sonnet 5"
out = widget.render(widget.totals("2026-12-20"))
assert out[0].startswith("307 today · 422 total"), out[0]
assert "since Dec 18: 422" in out[2], out[2]
assert widget.pretty("gpt-6") == "GPT-6"
print("all checks passed")
