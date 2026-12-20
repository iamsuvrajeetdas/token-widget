# Notes (hand-over between AIs)

## Now
- Menu bar widget counts tokens from Claude Code, Hermes, Codex and Antigravity, by model and by project.
- Tests pass (fake data for all four). Real numbers match a separate recount of the Codex and Antigravity logs.

## Next
- Codex and Antigravity are read live, not saved in the ledger: if either deletes old logs, its all-time total drops. Add them to the ledger only if that happens.

## Decisions
- Grok is not counted: it keeps usage on xAI's servers only (checked ~/.grok and Orca's files). The menu says so.
- Codex logs running totals per session, so the widget counts the change between events; a drop means a restart and counts fresh.
- Antigravity's folder comes from its chat index (cache/conversation_metadata.json).
- Plugin file name stays claude-tokens.5m.py so SwiftBar keeps its place in the menu bar.
