#!/usr/bin/env bash
# Loads Steve's shared rules into Codex for a repo checkout:
#   1. raises Codex's instruction size limit in ~/.codex/config.toml;
#   2. downloads RULES.md from the agent-rules repo and puts a "Rules version"
#      line on top;
#   3. writes AGENTS.override.md in the checkout (shared rules first, then the
#      repo's own AGENTS.md) and hides it from git through .git/info/exclude.
#      Codex reads AGENTS.override.md in place of AGENTS.md.
#
# Codex Cloud install script (run from the repo checkout):
#   curl -fsSL https://raw.githubusercontent.com/stevemanone/agent-rules/main/setup/codex.sh | bash || true
#
# To cover other checkouts, pass their paths: ... | bash -s -- /path/one /path/two
# A path that isn't a git checkout covers the checkouts directly inside it, so
# `/workspace` covers every repo of a Codex cloud task.
#
# --print is a separate read-only path for existing cloud custom instructions.
# It prints just the shared rules. Read each project's own AGENTS.md separately.
#   curl -fsSL https://raw.githubusercontent.com/stevemanone/agent-rules/main/setup/codex.sh | bash -s -- --print /workspace
#
# It never fails the session. If the download fails it stays silent while a
# copy under a week old exists, and prints one line otherwise.
#
# Overrides, used by the tests:
#   AGENT_RULES_SOURCE  git URL or path of the rules repo
#   AGENT_RULES_RAW     URL of RULES.md for the no-git fallback
#   CODEX_HOME          Codex's config folder (Codex's own variable)
set -u

SOURCE="${AGENT_RULES_SOURCE:-https://github.com/stevemanone/agent-rules}"
RAW="${AGENT_RULES_RAW:-https://raw.githubusercontent.com/stevemanone/agent-rules/main/RULES.md}"
CODEX_DIR="${CODEX_HOME:-$HOME/.codex}"
CACHE="$CODEX_DIR/agent-rules.md"
CONFIG="$CODEX_DIR/config.toml"
LIMIT=98304
MAX_AGE_DAYS=7
OVERRIDE="AGENTS.override.md"

# Fetch a single revision without touching the checkout, home or Git config.
# Older account instructions pass /workspace here. Ignore paths in this mode.
if [ "${1:-}" = "--print" ]; then
  body="" stamp=""
  if [ -d "$SOURCE" ]; then
    stamp="$(git -C "$SOURCE" log -1 --format='%h, %cs' 2>/dev/null)"
    body="$(git -C "$SOURCE" show HEAD:RULES.md 2>/dev/null)" || body=""
  elif [ "$SOURCE" = "https://github.com/stevemanone/agent-rules" ]; then
    sha="$(curl -qfsSL --max-time 10 -H 'Accept: application/vnd.github.sha' \
      https://api.github.com/repos/stevemanone/agent-rules/commits/main 2>/dev/null)" || sha=""
    if [[ "$sha" =~ ^[0-9a-f]{40}$ ]]; then
      body="$(curl -qfsSL --max-time 15 "https://raw.githubusercontent.com/stevemanone/agent-rules/$sha/RULES.md" 2>/dev/null)" || body=""
      stamp="${sha:0:7}, downloaded $(date -u +%Y-%m-%d)"
    fi
  fi
  if [ -z "$body" ]; then
    body="$(curl -qfsSL --max-time 15 "$RAW" 2>/dev/null)" || body=""
    stamp="unknown commit, downloaded $(date -u +%Y-%m-%d)"
  fi
  if [ -n "$body" ]; then
    printf 'Rules version: %s\n\n' "$stamp"
    printf '%s\n' "$body" | awk 'NR == 1 && /^Shared rules version:/ { skip = 1; next }
      skip && /^[[:space:]]*$/ { next }
      { skip = 0; print }'
  elif [ -s "$CACHE" ]; then
    echo "Shared rules: GitHub unavailable. This cached copy may be stale." >&2
    cat "$CACHE"
  else
    echo "Shared rules: GitHub unavailable and no cached rules found." >&2
  fi
  exit 0
fi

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

# Top-level TOML keys must come before any [table], so a missing key goes at
# the top of the file. An existing setting is left alone.
raise_limit() {
  if [ -f "$CONFIG" ] && grep -Eq '^[[:space:]]*project_doc_max_bytes[[:space:]]*=' "$CONFIG"; then
    return 0
  fi
  {
    printf 'project_doc_max_bytes = %s\n' "$LIMIT"
    if [ -f "$CONFIG" ]; then cat "$CONFIG"; fi
  } > "$CONFIG.new" && mv -f "$CONFIG.new" "$CONFIG"
}

# Builds AGENTS.override.md in the git checkout that contains $1. When $1 isn't
# in a checkout, does so for each checkout directly inside it.
build_override() {
  local root exclude child found=""
  root="$(git -C "$1" rev-parse --show-toplevel 2>/dev/null)" || {
    for child in "$1"/*/; do
      if [ -e "$child.git" ]; then
        found=1
        build_override "${child%/}"
      fi
    done
    [ -n "$found" ] || echo "Shared rules: $1 is not a git checkout and has none inside it, so no $OVERRIDE was written." >&2
    return 0
  }
  if git -C "$root" ls-files --error-unmatch "$OVERRIDE" >/dev/null 2>&1; then
    echo "Shared rules: $root has its own committed $OVERRIDE, left untouched." >&2
    return 0
  fi
  {
    cat "$CACHE"
    if [ -f "$root/AGENTS.md" ]; then
      printf '\n'
      # Skip the copy of the shared rules that the old sync put in AGENTS.md.
      sed '/<!-- shared-rules:start -->/,/<!-- shared-rules:end -->/d' "$root/AGENTS.md"
    fi
  } > "$root/$OVERRIDE.new" && mv -f "$root/$OVERRIDE.new" "$root/$OVERRIDE"
  exclude="$(git -C "$root" rev-parse --git-path info/exclude)"
  case "$exclude" in /*) ;; *) exclude="$root/$exclude" ;; esac
  mkdir -p "$(dirname "$exclude")"
  grep -qxF "/$OVERRIDE" "$exclude" 2>/dev/null || printf '/%s\n' "$OVERRIDE" >> "$exclude"
}

mkdir -p "$CODEX_DIR" 2>/dev/null
raise_limit || echo "Shared rules: could not raise the Codex size limit in $CONFIG." >&2

if fetch_rules "$CACHE.new" && mv -f "$CACHE.new" "$CACHE"; then
  :
else
  rm -f "$CACHE.new"
  if ! fresh "$CACHE"; then
    if [ -s "$CACHE" ]; then
      echo "Shared rules: download failed and the copy at $CACHE is over $MAX_AGE_DAYS days old." >&2
    else
      echo "Shared rules: download failed and there is no copy, so no shared rules are loaded." >&2
      exit 0
    fi
  fi
fi

[ "$#" -gt 0 ] || set -- "$PWD"
for dir in "$@"; do
  build_override "$dir"
done
exit 0
