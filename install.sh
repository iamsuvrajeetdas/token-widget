#!/bin/zsh
# Installs SwiftBar (free menu bar app) and copies the widget into its plugin folder. Re-run after any change.
set -e
[[ -d /Applications/SwiftBar.app ]] || brew install --cask swiftbar
defaults read com.ameba.SwiftBar PluginDirectory >/dev/null 2>&1 ||
  defaults write com.ameba.SwiftBar PluginDirectory "$HOME/Library/Application Support/SwiftBar/Plugins"
P=$(defaults read com.ameba.SwiftBar PluginDirectory)
mkdir -p "$P"
# a copy, not a link, so the widget keeps working after `park` removes this folder
cp "${0:A:h}/widget.py" "$P/claude-tokens.5m.py" && chmod +x "$P/claude-tokens.5m.py"
open -a SwiftBar
echo "Done: look for the flame in your menu bar (refreshes every 5 minutes)."
