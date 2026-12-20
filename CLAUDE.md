# token-widget project rules

Goal: a SwiftBar menu bar widget that shows Suvrajeet's AI coding tokens (Claude Code, Codex, Antigravity, Hermes) today and in total, by model and by project.

## Run and test
- Run: `./widget.py` prints the menu exactly as SwiftBar shows it.
- Test: `/usr/bin/python3 test_widget.py`
- Install or update the menu bar copy: `./install.sh`

## Rules
- Keep it one file of Python 3.9 standard library. SwiftBar runs it with the system `/usr/bin/python3`, so no pip packages.
- Read-only: never write to `~/.claude`, `~/.hermes`, `~/.codex` or `~/.gemini`. The only file the widget writes is the ledger in `~/.local/share/token-widget`.
- The ledger stores raw folder paths, not project names, so a change to `project()` also renames old days.
- Small steps. After each working step, run the test, run `./widget.py`, then commit.
- Secrets go in .env only, and this project needs none.
