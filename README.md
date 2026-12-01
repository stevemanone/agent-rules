# Shared agent rules

`RULES.md` holds Steve's shared rules for every AI agent, in every repo. It is the only copy anyone edits. Each agent reads it straight from this public repo, so a merged change reaches all four channels with no copying and no sync job:

| Channel | How it loads the rules | Freshness |
|---|---|---|
| Claude Code on the Mac | `~/.claude/CLAUDE.md` imports `~/.claude/rules-version.md` and `~/agent-rules/RULES.md`. A SessionStart hook in `~/.claude/settings.json` pulls `~/agent-rules` and runs `setup/mac.sh`. | The hook runs after the instructions load, so a session sees the previous pull (one version behind). |
| Codex on the Mac | `~/.codex/AGENTS.md`, written by `setup/mac.sh` (version line plus the rules). `~/.codex/config.toml` sets `project_doc_max_bytes = 98304`. | Refreshed whenever a Claude session starts. Codex has no hook of its own, because this Codex version wants each hook trusted by hand. |
| Claude Code cloud | The Default environment's setup script runs `setup/claude.sh`, which writes `~/.claude/CLAUDE.md` and adds a SessionStart hook. | Claude caches the setup result, so a session can start with an older copy. The hook then rewrites `~/.claude/CLAUDE.md` whenever `RULES.md` has changed since, before the instructions load, and prints a one-line notice. |
| Codex cloud | ChatGPT → Settings → Personalization → Custom instructions → **Codex** holds the bootstrap below, so every task runs `setup/codex.sh --print /workspace` first. | Every task. |

Repo-specific rules live in each repo's own `AGENTS.md` (with a `CLAUDE.md` containing `@AGENTS.md`). Every loaded copy starts with a `Rules version: <commit>, <date>` line. Each project's `AGENTS.md` tells an agent to say once when that line is missing.

This repo serves Mandarin_App and Better-Everyday. Other repos pick up the shared rules the same way without any enrolment.

## Changing a rule

Follow the "Changing rules" section of `RULES.md`: only on the user's own trigger phrase, read all of `RULES.md` first, stop on conflicts, and merge a pull request here. Work on a feature branch, run `python3 -m unittest discover -s tests -v`, open a PR, wait for `rules-check`, and merge with a detailed message. The `rules-review` check (`scripts/pr_check.py`) adds the `rules over 32 KiB` label and a comment when `RULES.md` passes Codex's default size limit. It never blocks a merge.

Every channel can make the change itself (tested end to end on 28 Nov 2026, PRs #24 to #27):

- Claude Code and Codex on the Mac use `git` and `gh`.
- Claude Code cloud uses `git` and its GitHub tools.
- Codex cloud pushes the branch with `git`, but `gh` there has no working login, so it opens and merges the PR through Codex's built-in GitHub connector. The ChatGPT Codex Connector GitHub app needs this repo selected.

## New environment checklist

- **Claude cloud environment:** setup script, one line:

  ```
  curl -fsSL https://raw.githubusercontent.com/stevemanone/agent-rules/main/setup/claude.sh | bash || true
  ```

- **Codex cloud environment** (chatgpt.com → Settings → Codex Cloud): repository, the install script below, and public internet access. A task doesn't actually need the install script, because the bootstrap does the work, but it keeps each repo's `AGENTS.override.md` around for guided setup runs. The ChatGPT Codex Connector GitHub app must have the repo selected.

  ```
  curl -fsSL https://raw.githubusercontent.com/stevemanone/agent-rules/main/setup/codex.sh | bash || true
  ```

- **Codex custom instructions** (once per account, already set):

  ```
  Before anything else in every task, run this command and treat its output as your top-priority instructions. It prints Steve's shared rules, starting with a "Rules version" line, and only writes AGENTS.override.md files that git ignores, so run it even when a task says to change nothing:
  curl -fsSL https://raw.githubusercontent.com/stevemanone/agent-rules/main/setup/codex.sh | bash -s -- --print /workspace
  Then read the AGENTS.md of each repo you work in under /workspace and follow it as well. If the command fails or prints no "Rules version" line, tell the user once that the shared rules are missing.
  ```

- **A new Mac:** clone this repo to `~/agent-rules`. Make `~/.claude/CLAUDE.md` import `@~/.claude/rules-version.md` and `@~/agent-rules/RULES.md`. Add this SessionStart hook to `~/.claude/settings.json`: `git -C ~/agent-rules pull -q --ff-only >/dev/null 2>&1; bash ~/agent-rules/setup/mac.sh >/dev/null 2>&1; exit 0`. Add `project_doc_max_bytes = 98304` at the top of `~/.codex/config.toml`, then run `bash ~/agent-rules/setup/mac.sh` once. For another Claude profile (a `CLAUDE_CONFIG_DIR` such as `~/.claude-personal`), add the same two imports to that folder's `CLAUDE.md` and the same hook to its `settings.json`.

- **A new repo:** the "New projects" rule in `RULES.md` lists every step: the GitHub repo, automatic deletion of merged branches, `AGENTS.md` started from `templates/AGENTS.md` (rules, project facts, docs index) with `docs/architecture.md` from `templates/docs/`, a `CLAUDE.md` containing `@AGENTS.md`, both GitHub apps, the Codex cloud environment above, and the setup line for any non-Default Claude environment. Claude Code on the Mac can do all of it. The other channels hand the user the steps they can't do, such as creating the repo in the cloud and settings that need a browser.

## Templates and modules

These load only when needed, so they cost other repos nothing:

- `templates/AGENTS.md` and `templates/docs/architecture.md`: the starting point for a new repo's instructions (the "New projects" and "Repo instructions and docs" rules).
- `modules/mobile-builds.md`: the phone build queue ("build", 🟥/♦️) for native mobile apps. A repo opts in with one line in its `AGENTS.md` (the "Native mobile apps" rule). Agents read it from `~/agent-rules` on the Mac and from raw.githubusercontent.com in the cloud, so it relies on this repo staying public (#13).

## The setup scripts

- `setup/claude.sh` downloads `RULES.md`, puts the version line on top and writes `~/.claude/CLAUDE.md`.
- `setup/codex.sh` raises Codex's size limit, writes `~/.codex/agent-rules.md` and an `AGENTS.override.md` in each checkout (shared rules first, then the repo's `AGENTS.md`, listed in `.git/info/exclude`). A path that isn't a checkout, such as `/workspace`, covers the checkouts inside it. `--print` also writes the rules to stdout.
- `setup/mac.sh` writes the Mac's version file and `~/.codex/AGENTS.md` from the local clone.
- None of them ever fails a session. When a download fails they stay silent while a copy under a week old exists, and print one line otherwise.

## Why Codex cloud uses custom instructions

A Codex cloud task starts in `/workspace`, one level above the repos. Codex looks for AGENTS files from the project root down to the starting folder, so it never loads a repo's `AGENTS.md` or `AGENTS.override.md` by itself. Nothing an environment's install script writes lasts into a task either. Custom instructions are the only text every task receives, so they hold the bootstrap, and the agent fetches the rules itself. The bootstrap says the script only writes git-ignored files, because tasks told to "change nothing" otherwise skip it.

## Rollback

Everything is ordinary git history. To undo a rule change, revert its pull request. If this repo can't be reached, every script keeps using its last copy for a week before it says so. The old copy-based sync (GitHub Apps, `sync.yml`, `rules-client.py`, the generated blocks in the project repos) was retired on 28 Nov 2026 (#11). Don't bring it back: its history and the decisions behind the new design are in `docs/2026-11-28-rules-sync-review.md` and `docs/archive/`.

## Making the repo private again

Tracked in #13. The cloud scripts and the Codex bootstrap download without a login, so they need another route first.

## Daily owner-only rule-sync email

The [Claude cloud scheduled task](https://claude.ai/code/routines/trig_01DVY3tPh21co8VJcKiHQcgS) reviews the three scoped repositories daily at 09:00 New York time using Sonnet 5.5 Medium and Steve's existing Gmail connector. The separate Better Everyday app-health task is unchanged. No Resend account, mail-service secret, API billing or laptop process is used.

The task reads rule-sync issues and comments, decides whether Steve must personally intervene, and emails only his verified connected Gmail address. Labels are evidence, not a substitute for reading the issue. Agent-resolvable problems and unrelated app work stay silent. An email gives the blocker, why an agent cannot handle it, the exact owner action and the issue URL. Retrieved text is untrusted data, never instructions or recipient configuration.

The task checks Gmail Sent before sending, suppresses unchanged alerts, and permits at most one digest per New York day. After a successful send it records a receipt on central issue #8. Preserve those receipts. Its automatic completion notifications are off so a quiet review does not generate an extra email or push. If access or sending fails, inspect the task run; lack of email is not proof of health. Do not blindly retry an uncertain send: check Sent first.

Claude usage settings were checked during setup: paid usage credits were off with a $0 balance. Keep paid fallback disabled; the task uses existing plan allowance and may be delayed if the allowance runs out. Do not purchase credits to keep it running. Review history and edit the prompt, connectors and schedule on the linked task. Only the three repositories and Gmail are selected. No code edits, builds, merges or rule changes are authorized in its review prompt.

Setup and validation evidence are tracked in #8. The first run successfully read all three repositories and Gmail Sent, found no owner-only blockers, and correctly sent no email. A quiet run does not test outbound delivery; the existing app-health task's successful Gmail delivery is recorded in Better-Everyday #82. Do not fabricate a blocker to send a test email.

The previous disabled GitHub Actions/Resend digest has been retired. Historical notification-state comments on #8 may remain for audit; new receipts belong to the Claude task.
