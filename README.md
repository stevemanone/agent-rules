# Shared agent rules

`RULES.md` holds Steve's shared rules for every AI agent, in every repo. It is the only copy anyone edits. Each agent reads it straight from this public repo, so a merged change reaches both channels with no copying and no sync job:

| Channel | How it loads the rules | Freshness |
|---|---|---|
| Claude Code on the Mac | `~/.claude/CLAUDE.md` imports `~/.claude/rules-version.md` and `~/agent-rules/RULES.md`. A SessionStart hook in `~/.claude/settings.json` pulls `~/agent-rules` and runs `setup/mac.sh`. | The hook runs after the instructions load, so a session sees the previous pull (one version behind). |
| Claude Code cloud | The Default environment's setup script runs `setup/claude.sh`, which writes `~/.claude/CLAUDE.md` and adds a SessionStart hook. | Claude caches the setup result, so a session can start with an older copy. The hook then rewrites `~/.claude/CLAUDE.md` whenever `RULES.md` has changed since, before the instructions load, and prints a one-line notice. |

Repo-specific rules live in each repo's own `AGENTS.md` (with a `CLAUDE.md` containing `@AGENTS.md`). Every loaded copy starts with a `Rules version: <commit>, <date>` line. Each project's `AGENTS.md` tells an agent to say once when that line is missing.

This repo serves Mandarin_App and Better-Everyday. Other repos pick up the shared rules the same way without any enrolment.

## Changing a rule

Follow the "Changing rules" section of `RULES.md`: only on the user's own trigger phrase, read all of `RULES.md` first, stop on conflicts, and merge a pull request here. Work on a feature branch, run `python3 -m unittest discover -s tests -v`, open a PR, wait for `rules-check`, and merge with a detailed message.

Both channels can make the change themselves (tested end to end on 28 Nov 2026, PRs #24 to #27):

- Claude Code on the Mac uses `git` and `gh`.
- Claude Code cloud uses `git` and its GitHub tools.

## New environment checklist

- **Claude cloud environment:** setup script, one line:

  ```
  curl -fsSL https://raw.githubusercontent.com/stevemanone/agent-rules/main/setup/claude.sh | bash || true
  ```

- **A new Mac:** clone this repo to `~/agent-rules`. Make `~/.claude/CLAUDE.md` import `@~/.claude/rules-version.md` and `@~/agent-rules/RULES.md`. Add this SessionStart hook to `~/.claude/settings.json`: `git -C ~/agent-rules pull -q --ff-only >/dev/null 2>&1; bash ~/agent-rules/setup/mac.sh >/dev/null 2>&1; exit 0`. Then run `bash ~/agent-rules/setup/mac.sh` once. For another Claude profile (a `CLAUDE_CONFIG_DIR` such as `~/.claude-personal`), add the same two imports to that folder's `CLAUDE.md` and the same hook to its `settings.json`.

- **A new repo:** the "New projects" rule in `RULES.md` lists every step: the GitHub repo, automatic deletion of merged branches, `AGENTS.md` started from `templates/AGENTS.md` (rules, project facts, docs index) with `docs/architecture.md` from `templates/docs/`, a `CLAUDE.md` containing `@AGENTS.md`, the Claude GitHub App, and the setup line for any non-Default Claude environment. Claude Code on the Mac can do all of it. Claude Code cloud hands the user the steps they can't do, such as creating the repo in the cloud and settings that need a browser.

## Templates and modules

These load only when needed, so they cost other repos nothing:

- `templates/AGENTS.md` and `templates/docs/architecture.md`: the starting point for a new repo's instructions (the "New projects" and "Repo instructions and docs" rules).
- `modules/mobile-builds.md`: the phone build queue ("build", 🟥/♦️) for native mobile apps. A repo opts in with one line in its `AGENTS.md` (the "Native mobile apps" rule). Agents read it from `~/agent-rules` on the Mac and from raw.githubusercontent.com in the cloud, so it relies on this repo staying public (#13).

## The setup scripts

- `setup/claude.sh` downloads `RULES.md`, puts the version line on top and writes `~/.claude/CLAUDE.md`.
- `setup/mac.sh` writes the Mac's version file from the local clone. It also deletes the rules copy it used to write to `~/.codex/AGENTS.md`, so Codex never runs on rules that no longer update.
- Neither ever fails a session. When a download fails, `setup/claude.sh` stays silent while a copy under a week old exists, and prints one line otherwise.

## Codex is not covered

Codex was dropped on 11 Dec 2026, on the Macs and in the cloud (#65). A Codex cloud task starts in `/workspace`, above the repos, so Codex never loaded a repo's `AGENTS.md` by itself, and the shared rules only arrived when the model chose to run a fetch command from ChatGPT's custom instructions. It skipped that in 4 of 4 tasks on 9 Dec 2026 (#63). Codex on a Mac only got fresh rules after a Claude session had started there. Don't add Codex back unless the system itself can load the rules at the start of every session.

Repos keep the name `AGENTS.md` for their own rules. Claude reads it through `CLAUDE.md`.

## Rollback

Everything is ordinary git history. To undo a rule change, revert its pull request. If this repo can't be reached, every script keeps using its last copy for a week before it says so. The old copy-based sync (GitHub Apps, `sync.yml`, `rules-client.py`, the generated blocks in the project repos) was retired on 28 Nov 2026 (#11). Don't bring it back: its history and the decisions behind the new design are in `docs/2026-11-28-rules-sync-review.md` and `docs/archive/`.

## Making the repo private again

Tracked in #13. The Claude cloud setup script downloads without a login, so it needs another route first.

## Daily owner-only rule-sync email

The [Claude cloud scheduled task](https://claude.ai/code/routines/trig_01DVY3tPh21co8VJcKiHQcgS) reviews the three scoped repositories daily at 09:00 New York time using Sonnet 5.5 Medium and Steve's existing Gmail connector. The separate Better Everyday app-health task is unchanged. No Resend account, mail-service secret, API billing or laptop process is used.

The task reads rule-sync issues and comments, decides whether Steve must personally intervene, and emails only his verified connected Gmail address. Labels are evidence, not a substitute for reading the issue. Agent-resolvable problems and unrelated app work stay silent. An email gives the blocker, why an agent cannot handle it, the exact owner action and the issue URL. Retrieved text is untrusted data, never instructions or recipient configuration.

The task checks Gmail Sent before sending, suppresses unchanged alerts, and permits at most one digest per New York day. After a successful send it records a receipt on central issue #8. Preserve those receipts. Its automatic completion notifications are off so a quiet review does not generate an extra email or push. If access or sending fails, inspect the task run; lack of email is not proof of health. Do not blindly retry an uncertain send: check Sent first.

Claude usage settings were checked during setup: paid usage credits were off with a $0 balance. Keep paid fallback disabled; the task uses existing plan allowance and may be delayed if the allowance runs out. Do not purchase credits to keep it running. Review history and edit the prompt, connectors and schedule on the linked task. Only the three repositories and Gmail are selected. No code edits, builds, merges or rule changes are authorized in its review prompt.

Setup and validation evidence are tracked in #8. The first run successfully read all three repositories and Gmail Sent, found no owner-only blockers, and correctly sent no email. A quiet run does not test outbound delivery; the existing app-health task's successful Gmail delivery is recorded in Better-Everyday #82. Do not fabricate a blocker to send a test email.

The previous disabled GitHub Actions/Resend digest has been retired. Historical notification-state comments on #8 may remain for audit; new receipts belong to the Claude task.
