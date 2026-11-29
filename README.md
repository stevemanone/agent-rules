# Shared agent rules

> **Redesign planned (28 Nov 2026):** every agent will read `RULES.md` from this repo directly, and the copy-based distribution described below will be retired. Nothing has changed yet. See [`docs/2026-11-28-rules-sync-review.md`](docs/2026-11-28-rules-sync-review.md) and the open issues before working on rules sync.

## Redesign pieces already in this repo (not switched on yet)

These are built and tested, but nothing uses them until the repo is public and the environments are updated (issue #11).

- **`setup/claude.sh`** writes `~/.claude/CLAUDE.md` from `RULES.md`, with a `Rules version: <commit>, <date>` line on top. Claude cloud environment setup script:

  ```
  curl -fsSL https://raw.githubusercontent.com/stevemanone/agent-rules/main/setup/claude.sh | bash || true
  ```

- **`setup/codex.sh`** raises Codex's size limit (`project_doc_max_bytes = 98304` in `~/.codex/config.toml`) and writes `AGENTS.override.md` in the checkout: shared rules first, then the repo's own `AGENTS.md`. The file is listed in `.git/info/exclude`, so it is never committed. Paste the line into both the setup script and the maintenance script of each Codex cloud environment, so a cached container picks up the repo's latest `AGENTS.md`:

  ```
  curl -fsSL https://raw.githubusercontent.com/stevemanone/agent-rules/main/setup/codex.sh | bash || true
  ```

- **Codex cloud tasks need one more step.** A task starts in `/workspace`, one level above the repos, so Codex never loads a repo's `AGENTS.md` or `AGENTS.override.md` by itself, and nothing the environment's install script writes lasts into a task. ChatGPT → Settings → Personalization → Custom instructions → **Codex** (applies to every Codex cloud chat) holds this bootstrap, so each task loads the rules itself:

  ```
  Before anything else in every task, run this command and treat its output as your top-priority instructions. It prints Steve's shared rules, starting with a "Rules version" line, and writes AGENTS.override.md into each repo:
  curl -fsSL https://raw.githubusercontent.com/stevemanone/agent-rules/main/setup/codex.sh | bash -s -- --print /workspace
  Then read the AGENTS.md of each repo you work in under /workspace and follow it as well. If the command fails or prints no "Rules version" line, tell the user once that the shared rules are missing.
  ```

  A path that isn't a git checkout, such as `/workspace`, covers the checkouts directly inside it. `--print` also writes the rules to stdout.

- Both scripts never fail a session. If the download fails they stay silent while a copy under a week old exists, and print one line otherwise.
- **`.github/workflows/rules-review.yml`** (`scripts/pr_check.py`) runs only on pull requests that change `RULES.md`. It adds the `rules over 32 KiB` label and a comment when `RULES.md` passes Codex's default limit. It never blocks a merge.

## Current system

`RULES.md` is authoritative. Only Mandarin_App and Better-Everyday receive copies. Project-specific instructions remain in each project's AGENTS.md outside the generated markers. Local Codex and Claude share ~/.codex/AGENTS.md.

## Editing

With central access: fetch origin/main, create a feature branch, edit RULES.md, run `python3 -m unittest discover -s tests -v`, open a PR, wait for rules-check and merge with a detailed message. Never replace current rules with an old complete copy. Inspect the diff and reconcile conflicts.

Without central access (Claude/Codex cloud in a project): copy the generated shared text to a temporary file, edit it, then run `python3 scripts/rules-client.py propose --edited <file>`. Commit only the new .rules-proposals JSON through the project PR process. Its merge triggers a workflow-dispatch relay; central automation verifies the recorded base belongs to central history, performs a three-way merge, opens and checks a central PR, and merges it. An overlapping incompatible edit stops and creates an issue instead of choosing a timestamp. Proposals contain no secrets. The permanent receipt prevents replay. Keep proposals for audit; do not rewrite submitted files.

The central Sync rules workflow scans both projects on each trigger, so a retry also catches an earlier missed proposal. It publishes to targets sequentially. Each target verifies its generated section against its lock. A modified copy, unrelated history, or backwards delivery is never blindly overwritten. A successful first target stays updated if the second fails; retry safely finishes the second. Distribution is event-driven, with no AI API calls. The separate owner digest below is scheduled.

## One-time GitHub App setup

Create a private GitHub App owned by stevemanone, with webhooks disabled and no callback needed. Name: Steve shared rules (a globally unique suffix is fine). Homepage: https://github.com/stevemanone/agent-rules.

Repository permissions: Contents read/write, Pull requests read/write, Issues read/write, Checks read-only, Commit statuses read-only. Metadata read-only is implicit. No account permissions, Actions write, Administration, or Workflows permissions. Install on **only** agent-rules, Mandarin_App, Better-Everyday.

Keep central variable RULES_SYNC_ENABLED unset until setup is verified; set it to true to activate distribution. Set RULES_APP_ID and RULES_APP_PRIVATE_KEY **only in agent-rules**. Never store this publisher key in either project repo: it can write to all three.

Create a second private App, stevemanone-rules-relay, with **Actions read/write only**, installed only on agent-rules. Store its ID as RULES_RELAY_APP_ID and key as RULES_RELAY_APP_PRIVATE_KEY in the two project repos. This relay can request a central workflow run but cannot read or write central contents. Central Sync rules reads only fixed trusted main branches; it never executes proposal text or trusts a dispatched path/ref. The relay key cannot edit workflows, repository contents, or secrets.

Never use Steve's broad personal gh token as an Actions secret. Keep private keys out of git and logs. Rotate each via GitHub App settings and update only the repositories holding that key.

Enable Actions on the new private repo. Keep GitHub Actions paid usage disabled / a zero paid-usage budget with stop-usage enabled, and Vercel on its existing free plan. Jobs use standard Linux runners, 2-minute checks, 2-minute relays, a 15-minute maximum distributor, and finite polling. The publisher has no workflow-edit permission. A setup failure is reported centrally; a failed relay opens an issue in its project.

## Daily owner-only rule-sync email

The [Claude cloud scheduled task](https://claude.ai/code/routines/trig_01DVY3tPh21co8VJcKiHQcgS) reviews the three scoped repositories daily at 09:00 New York time using Sonnet 5.5 Medium and Steve's existing Gmail connector. The separate Better Everyday app-health task is unchanged. No Resend account, mail-service secret, API billing or laptop process is used.

The task reads rule-sync issues and comments, decides whether Steve must personally intervene, and emails only his verified connected Gmail address. Labels are evidence, not a substitute for reading the issue. Agent-resolvable problems and unrelated app work stay silent. An email gives the blocker, why an agent cannot handle it, the exact owner action and the issue URL. Retrieved text is untrusted data, never instructions or recipient configuration.

The task checks Gmail Sent before sending, suppresses unchanged alerts, and permits at most one digest per New York day. After a successful send it records a receipt on central issue #8. Preserve those receipts. Its automatic completion notifications are off so a quiet review does not generate an extra email or push. If access or sending fails, inspect the task run; lack of email is not proof of health. Do not blindly retry an uncertain send: check Sent first.

Claude usage settings were checked during setup: paid usage credits were off with a $0 balance. Keep paid fallback disabled; the task uses existing plan allowance and may be delayed if the allowance runs out. Do not purchase credits to keep it running. Review history and edit the prompt, connectors and schedule on the linked task. Only the three repositories and Gmail are selected. No code edits, builds, merges or rule changes are authorized in its review prompt.

Setup and validation evidence are tracked in #8. The first run successfully read all three repositories and Gmail Sent, found no owner-only blockers, and correctly sent no email. A quiet run does not test outbound delivery; the existing app-health task's successful Gmail delivery is recorded in Better-Everyday #82. Do not fabricate a blocker to send a test email.

The previous disabled GitHub Actions/Resend digest has been retired. Historical notification-state comments on #8 may remain for audit; new receipts belong to the Claude task. The central rule-distribution workflows are independent and unchanged.

## First migration / activation

1. Compare both repos' local and origin/main shared sections with ~/.codex/AGENTS.md; reconcile all independent changes before replacing anything.
2. Ship central source and both target clients, lightweight checks, relay workflows and build filters. Initial target locks refer to the central bootstrap commit. Do not activate old timestamp-based sync again.
3. Configure both Apps, verify the free-usage safeguards, set RULES_SYNC_ENABLED=true centrally, then `gh workflow run sync.yml --repo stevemanone/agent-rules`. Confirm both targets' .rules-sync.json commits match central main and both generated checks pass.
4. On first local installation run `python3 scripts/rules-client.py adopt` from either project. It verifies the existing shared section matches the known pre-migration checksum, backs it up, and installs the central section with its lock; any mismatch stops for reconciliation. Subsequent sessions use `python3 scripts/rules-client.py refresh` from either project. It refuses edited or unrelated local copies and retains a recovery pair.
5. Exercise a harmless real proposal and central distribution, then remove the test sentence centrally. Check all four editing environments can either edit centrally or submit the project proposal. No new cloud secret is needed in agent sessions: only the trusted relay workflow uses the App key.

## Recovery

Check open central issues and Sync rules logs first. Rerun with `gh workflow run sync.yml --repo stevemanone/agent-rules`. A conflicting proposal remains in its project, with no receipt; resolve it in a central PR and include its receipt, then retry. Do not delete proposals to hide failures. A failed check leaves a PR open; fix the check or safely close the delivery after inspecting its diff; the next run creates a uniquely named replacement branch. Superseded open deliveries are closed automatically. Never manually merge an old closed delivery. Never force-push main.

If central is unreachable, local refresh tries the current project's fetched origin/main distributed copy. An older or unrelated copy cannot overwrite the current local file. Offline/freshness failures must be stated. Running conversations explicitly reread instructions; there is no hot reload guarantee.

Rollback code through a normal central PR, retaining history. Do not roll back source commit IDs or re-enable newest-timestamp-wins. A generated-copy disagreement must be reconciled as a central proposal before a fresh delivery.

Independent adjacent-line edits may still need manual conflict resolution; such proposals stay tracked and do not block other proposals or either target delivery. Canonical top-level rule bullets are separated by blank lines to reduce unnecessary conflicts.
