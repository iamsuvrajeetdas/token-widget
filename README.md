# token-widget

A menu bar widget that shows how many Claude tokens you used today and in total. The menu lists the totals by model and by project.

## What it counts

- Claude Code sessions, from the logs in `~/.claude/projects`. That includes the terminal and the desktop app's Code tab.
- Hermes, from its database in `~/.hermes/state.db`.
- Tokens are new work: input, output, and text newly written to the prompt cache.
- Cache re-reads get their own grey line and stay out of the totals. Claude re-reads its context on every reply, so counting re-reads would make the totals 10 to 50 times larger.

Chats on claude.ai, ChatGPT and Grok keep no token counts on this Mac, so the widget cannot see them.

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
