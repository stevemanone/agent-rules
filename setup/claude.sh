#!/usr/bin/env bash
# Loads Steve's shared rules into Claude Code: downloads RULES.md from the
# agent-rules repo, puts a "Rules version" line on top, and writes
# ~/.claude/CLAUDE.md.
#
# Claude cloud environment setup script (one line):
#   curl -fsSL https://raw.githubusercontent.com/stevemanone/agent-rules/main/setup/claude.sh | bash || true
#
# It never fails the session. If the download fails it stays silent while a
# copy under a week old exists, and prints one line otherwise.
#
# Overrides, used by the tests:
#   AGENT_RULES_SOURCE  git URL or path of the rules repo
#   AGENT_RULES_RAW     URL of RULES.md for the no-git fallback
#   AGENT_RULES_TARGET  file to write
set -u

SOURCE="${AGENT_RULES_SOURCE:-https://github.com/stevemanone/agent-rules}"
RAW="${AGENT_RULES_RAW:-https://raw.githubusercontent.com/stevemanone/agent-rules/main/RULES.md}"
TARGET="${AGENT_RULES_TARGET:-$HOME/.claude/CLAUDE.md}"
MAX_AGE_DAYS=7

# Writes the stamped rules to the file named by $1. Returns non-zero when the
# rules can't be downloaded.
fetch_rules() {
  local out="$1" tmp stamp=""
  tmp="$(mktemp -d)" || return 1
  if git clone -q --depth 1 "$SOURCE" "$tmp/src" 2>/dev/null && [ -s "$tmp/src/RULES.md" ]; then
    stamp="$(git -C "$tmp/src" log -1 --format='%h, %cs' 2>/dev/null)"
    cp "$tmp/src/RULES.md" "$tmp/rules"
  elif curl -fsSL --max-time 30 "$RAW" -o "$tmp/rules" 2>/dev/null && [ -s "$tmp/rules" ]; then
    stamp="unknown commit, downloaded $(date -u +%Y-%m-%d)"
  else
    rm -rf "$tmp"
    return 1
  fi
  {
    printf 'Rules version: %s\n\n' "${stamp:-unknown commit, downloaded $(date -u +%Y-%m-%d)}"
    # Drop the old hand-written version line, so only one version shows.
    awk 'NR == 1 && /^Shared rules version:/ { skip = 1; next }
         skip && /^[[:space:]]*$/ { next }
         { skip = 0; print }' "$tmp/rules"
  } > "$out"
  rm -rf "$tmp"
}

# True when $1 exists and was written within the last MAX_AGE_DAYS days.
fresh() {
  [ -s "$1" ] && [ -n "$(find "$1" -mtime "-$MAX_AGE_DAYS" 2>/dev/null)" ]
}

mkdir -p "$(dirname "$TARGET")" 2>/dev/null
if fetch_rules "$TARGET.new" && mv -f "$TARGET.new" "$TARGET"; then
  exit 0
fi
rm -f "$TARGET.new"
if ! fresh "$TARGET"; then
  if [ -s "$TARGET" ]; then
    echo "Shared rules: download failed and the copy at $TARGET is over $MAX_AGE_DAYS days old." >&2
  else
    echo "Shared rules: download failed and there is no copy at $TARGET, so no shared rules are loaded." >&2
  fi
fi
exit 0
