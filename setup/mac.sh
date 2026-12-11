#!/usr/bin/env bash
# Mac only. Run by the Claude Code SessionStart hook right after
# it pulls ~/agent-rules:
#   git -C ~/agent-rules pull -q --ff-only >/dev/null 2>&1; bash ~/agent-rules/setup/mac.sh >/dev/null 2>&1; exit 0
#
# It writes one file from the local clone:
#   ~/.claude/rules-version.md  the "Rules version" line. ~/.claude/CLAUDE.md
#                               imports it, followed by ~/agent-rules/RULES.md.
#
# The hook runs after the instruction files are read, so a session sees the
# rules as of the previous pull (one version of lag, accepted in issue #11).
# It never fails and prints nothing.
#
# Codex is no longer covered (dropped 11 Dec 2026, issue #65). Until then this
# script also wrote the rules to ~/.codex/AGENTS.md. It deletes that copy when
# it finds one, so Codex never runs on rules that no longer update. Only a file
# whose first line starts with "Rules version: " counts as that copy; anything
# else there is the user's own and is left alone.
#
# Overrides, used by the tests:
#   AGENT_RULES_DIR  the local clone (default ~/agent-rules)
#   CODEX_HOME       Codex's config folder (Codex's own variable)
set -u

REPO="${AGENT_RULES_DIR:-$HOME/agent-rules}"
CLAUDE_FILE="$HOME/.claude/rules-version.md"
OLD_CODEX_FILE="${CODEX_HOME:-$HOME/.codex}/AGENTS.md"

[ -s "$REPO/RULES.md" ] || exit 0
stamp="$(git -C "$REPO" log -1 --format='%h, %cs' 2>/dev/null)"
[ -n "$stamp" ] || exit 0

mkdir -p "$(dirname "$CLAUDE_FILE")" 2>/dev/null

printf 'Rules version: %s\n' "$stamp" > "$CLAUDE_FILE.new" && mv -f "$CLAUDE_FILE.new" "$CLAUDE_FILE"

if [ -f "$OLD_CODEX_FILE" ] && head -n 1 "$OLD_CODEX_FILE" 2>/dev/null | grep -q '^Rules version: '; then
  rm -f "$OLD_CODEX_FILE"
fi

exit 0
