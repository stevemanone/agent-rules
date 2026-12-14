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
# Claude caches an environment's setup result, so a new session can start
# with rules from an earlier session. The setup run therefore also adds a
# SessionStart hook to ~/.claude/settings.json that runs this script with
# --hook. That mode prints nothing while the loaded copy is current. When
# RULES.md has changed since, it rewrites ~/.claude/CLAUDE.md and prints a
# one-line notice. In Claude cloud the instructions load after the hook, so
# the session gets the new file; elsewhere the notice says to read it.
#
# Overrides, used by the tests:
#   AGENT_RULES_SOURCE  git URL or path of the rules repo
#   AGENT_RULES_RAW     URL of RULES.md for the no-git fallback
#   AGENT_RULES_TARGET  file to write
#   AGENT_RULES_SCRIPT  URL of this script, for the hook command
#   CLAUDE_SETTINGS     settings file that gets the hook
set -u

SOURCE="${AGENT_RULES_SOURCE:-https://github.com/stevemanone/agent-rules}"
RAW="${AGENT_RULES_RAW:-https://raw.githubusercontent.com/stevemanone/agent-rules/main/RULES.md}"
TARGET="${AGENT_RULES_TARGET:-$HOME/.claude/CLAUDE.md}"
SCRIPT_URL="${AGENT_RULES_SCRIPT:-https://raw.githubusercontent.com/stevemanone/agent-rules/main/setup/claude.sh}"
SETTINGS="${CLAUDE_SETTINGS:-$HOME/.claude/settings.json}"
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

# Adds the SessionStart hook that runs this script with --hook, once.
install_hook() {
  command -v python3 >/dev/null 2>&1 || return 0
  HOOK_CMD="curl -fsSL --max-time 20 $SCRIPT_URL | bash -s -- --hook || true" \
  SETTINGS="$SETTINGS" python3 - <<'PY' 2>/dev/null || true
import json, os
path, cmd = os.environ['SETTINGS'], os.environ['HOOK_CMD']
try:
    with open(path) as f:
        data = json.load(f)
except FileNotFoundError:
    data = {}
groups = data.setdefault('hooks', {}).setdefault('SessionStart', [])
if not any('setup/claude.sh' in h.get('command', '') for g in groups for h in g.get('hooks', [])):
    groups.append({'hooks': [{'type': 'command', 'command': cmd, 'timeout': 30}]})
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'w') as f:
        json.dump(data, f, indent=2)
        f.write('\n')
PY
}

# --hook: refresh the stamp on every successful verification. Only changed
# wording or a missing/stale fallback needs a message in the session.
if [ "${1:-}" = "--hook" ]; then
  tmp="$(mktemp "$TARGET.XXXXXX" 2>/dev/null)" || tmp=""
  if [ -n "$tmp" ] && fetch_rules "$tmp"; then
    changed=0
    cmp -s <(tail -n +2 "$tmp") <(tail -n +2 "$TARGET" 2>/dev/null) || changed=1
    if mv -f "$tmp" "$TARGET" 2>/dev/null; then
      if [ "$changed" = 1 ]; then
        printf "Steve's shared rules changed. %s now holds the current version (%s). If the loaded version differs, read that file and use it for this session.\n" \
          "$TARGET" "$(sed -n '1s/^Rules version: //p' "$TARGET")"
      fi
      exit 0
    fi
  fi
  if [ -n "$tmp" ]; then rm -f "$tmp"; fi
  if ! fresh "$TARGET"; then
    echo "Shared rules refresh failed. Tell Steve once that the copy is missing or over $MAX_AGE_DAYS days old."
  fi
  exit 0
fi

mkdir -p "$(dirname "$TARGET")" 2>/dev/null
install_hook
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
