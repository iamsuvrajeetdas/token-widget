# token-widget

A menu bar widget that shows how many AI coding tokens you used today and in total, across Claude Code, Codex, Antigravity and Hermes. The menu lists the totals by model and by project.

## How it works

```mermaid
flowchart LR
  A[Claude Code logs] --> W[widget.py]
  B[Codex logs] --> W
  C[Antigravity logs] --> W
  D[Hermes database] --> W
  W --> L[(ledger.json: saved daily totals)]
  L --> W
  W --> M[Menu bar flame icon via SwiftBar]
```

## What it counts

- Claude Code sessions, from the logs in `~/.claude/projects`. That includes the terminal and the desktop app's Code tab.
- Hermes, from its database in `~/.hermes/state.db`.
- Codex, from its session logs in `~/.codex/sessions`.
- Antigravity (`agy`), from its chat logs in `~/.gemini/antigravity-cli`.
- Tokens are new work: input, output, and text newly written to the prompt cache.
- Cache re-reads get their own grey line and stay out of the totals. Each AI re-reads its context on every reply, so counting re-reads would make the totals 10 to 50 times larger.

Grok and chats on claude.ai and ChatGPT keep no token counts on this Mac, so the widget cannot see them. The menu says so at the bottom.

## Install

```bash
./install.sh
```

The script installs SwiftBar, a free menu bar app, if it is missing. Then it copies the widget into SwiftBar's plugin folder. Look for the flame icon in the menu bar. It refreshes every 5 minutes. Click it to see the totals by model and by project.

Run `./install.sh` again after you change `widget.py`.

## Test

```bash
/usr/bin/python3 test_widget.py
```

The test builds fake logs in a temporary folder and never touches your real data.

## How the all-time total survives cleanup

Claude Code deletes logs older than 30 days. The widget saves each finished day's totals in `~/.local/share/token-widget/ledger.json` and reads old days from that file. Delete the file and the widget rebuilds it from whatever logs are left.
