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

- Both scripts never fail a session. If the download fails they stay silent while a copy under a week old exists, and print one line otherwise.
- **`.github/workflows/rules-review.yml`** (`scripts/pr_check.py`) runs only on pull requests that change `RULES.md`. It adds the `fixed rules` label and a comment when the change touches rules about money, contacting people, access or medication, and the `rules over 32 KiB` label when `RULES.md` passes Codex's default limit. It never blocks a merge. The fixed-rule sections and keywords are listed at the top of `scripts/pr_check.py`.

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

Steve requested a daily review around 09:00 New York time, **only** for rule-sync issues that require his manual attention or intervention. `.github/workflows/owner-digest.yml` schedules 09:07 with `America/New_York` (including DST); GitHub can delay scheduled runs. It runs in GitHub, not on the Mac, and never builds the apps or calls an AI API. Its maximum runtime is 3 minutes per day; the existing $0 Actions spending block must remain enabled.

Agents triaging a sync failure must first determine whether they can fix it themselves. Only owner-only blockers get `needs owner`; put exact owner actions in the issue body. The digest requires both that label and either a standard sync-failure title or the `rule-sync` label. It checks only the central repo and the two projects. Ordinary bugs, ideas, unlabeled failures, agent-resolvable work, and closed issues never generate this email. It does not use an AI to infer owner intervention from arbitrary prose. Remove `needs owner` as soon as Steve is no longer blocking the work.

Only new or changed issue titles/bodies are emailed, at most one digest per New York day. Comments and bot retries do not trigger repeats. The text contains issue titles and links; recipients and email instructions never come from issue content. Notification receipts are bot-authored comments on central issue #8; preserve that issue and its state comments even after setup closes. The pending payload is saved before sending and retried with the same Resend idempotency key. A pending delivery older than 23 hours, or whose issues changed, stops for an agent to reconcile rather than risk duplicate or irrelevant mail. Failures are recorded on #8; an email-provider failure cannot promise its own email alert.

Activation (tracked by #8; shared email-account setup also appears in Better-Everyday #82):

1. Use a Resend **free** account owned by Steve, with no payment method, no paid plan, and no verified domain needed. The default `onboarding@resend.dev` sender restricts delivery to the account email. Confirm current free-plan limits and safeguards before activation. Create a Sending access key and provide it through a private secret input, never chat or git.
2. Store `RESEND_API_KEY` and `RULES_ALERT_EMAIL` as central repository secrets only. Verify the recipient is Steve's Resend account address. Do not reuse a personal GitHub token. The review mints a short-lived publisher App token requesting only Issues access.
3. Run `gh workflow run owner-digest.yml --repo stevemanone/agent-rules -f dry_run=true` and inspect the Actions result. Keep `RULES_DIGEST_ENABLED` unset until configuration is ready. To validate actual delivery, use a real outstanding owner-only sync issue, or get Steve's permission for a test email; never manufacture a blocker merely to send a message.
4. Set central variable `RULES_DIGEST_ENABLED=true`, run manually with `dry_run=false` when an eligible issue exists, verify delivery, then close #8's setup checklist. If no eligible issues exist, the correct result is silence; do not claim email delivery has been tested. Disabling the variable stops scheduled email work without affecting rule distribution.

Before clearing an uncertain pending receipt, inspect Resend delivery history. If sent, add its fingerprints to `notified` and clear pending using the trusted App; if definitely not sent, clear pending so a new digest can be prepared. Never simply delete state to retry.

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
