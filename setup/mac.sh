#!/usr/bin/env bash
# Mac only. Run by the Claude Code SessionStart hook right after
# it pulls ~/agent-rules:
#   git -C ~/agent-rules pull -q --ff-only >/dev/null 2>&1; bash ~/agent-rules/setup/mac.sh >/dev/null 2>&1; exit 0
#
# It writes two files from the local clone (Codex has no hook of its own here,
# so its copy is refreshed whenever a Claude session starts):
#   ~/.claude/rules-version.md  the "Rules version" line. ~/.claude/CLAUDE.md
#                               imports it, followed by ~/agent-rules/RULES.md.
#   ~/.codex/AGENTS.md          the "Rules version" line plus RULES.md, because
#                               Codex can't import another file.
#
# The hook runs after the instruction files are read, so a session sees the
# rules as of the previous pull (one version of lag, accepted in issue #11).
# It never fails and prints nothing.
#
# Overrides, used by the tests:
#   AGENT_RULES_DIR  the local clone (default ~/agent-rules)
#   CODEX_HOME       Codex's config folder (Codex's own variable)
set -u

REPO="${AGENT_RULES_DIR:-$HOME/agent-rules}"
CLAUDE_FILE="$HOME/.claude/rules-version.md"
CODEX_FILE="${CODEX_HOME:-$HOME/.codex}/AGENTS.md"

[ -s "$REPO/RULES.md" ] || exit 0
stamp="$(git -C "$REPO" log -1 --format='%h, %cs' 2>/dev/null)"
[ -n "$stamp" ] || exit 0

mkdir -p "$(dirname "$CLAUDE_FILE")" "$(dirname "$CODEX_FILE")" 2>/dev/null

printf 'Rules version: %s\n' "$stamp" > "$CLAUDE_FILE.new" && mv -f "$CLAUDE_FILE.new" "$CLAUDE_FILE"

{
  printf 'Rules version: %s\n\n' "$stamp"
  # Drop the old hand-written version line, so only one version shows.
  awk 'NR == 1 && /^Shared rules version:/ { skip = 1; next }
       skip && /^[[:space:]]*$/ { next }
       { skip = 0; print }' "$REPO/RULES.md"
} > "$CODEX_FILE.new" && mv -f "$CODEX_FILE.new" "$CODEX_FILE"

exit 0
