# Shared agent rules

`RULES.md` is authoritative. Only Mandarin_App and Better-Everyday receive copies. Project-specific instructions remain in each project's AGENTS.md outside the generated markers. Local Codex and Claude share ~/.codex/AGENTS.md.

## Editing

With central access: fetch origin/main, create a feature branch, edit RULES.md, run `python3 -m unittest discover -s tests -v`, open a PR, wait for rules-check and merge with a detailed message. Never replace current rules with an old complete copy. Inspect the diff and reconcile conflicts.

Without central access (Claude/Codex cloud in a project): copy the generated shared text to a temporary file, edit it, then run `python3 scripts/rules-client.py propose --edited <file>`. Commit only the new .rules-proposals JSON through the project PR process. Its merge triggers a relay; central automation verifies the recorded base belongs to central history, performs a three-way merge, opens and checks a central PR, and merges it. An overlapping incompatible edit stops and creates an issue instead of choosing a timestamp. Proposals contain no secrets. The permanent receipt prevents replay. Keep proposals for audit; do not rewrite submitted files.

The central Sync rules workflow scans both projects on each trigger, so a retry also catches an earlier missed proposal. It publishes to targets sequentially. Each target verifies its generated section against its lock. A modified copy, unrelated history, or backwards delivery is never blindly overwritten. A successful first target stays updated if the second fails; retry safely finishes the second. No scheduled jobs or AI API calls.

## One-time GitHub App setup

Create a private GitHub App owned by stevemanone, with webhooks disabled and no callback needed. Name: Steve shared rules (a globally unique suffix is fine). Homepage: https://github.com/stevemanone/agent-rules.

Repository permissions: Contents read/write, Pull requests read/write, Issues read/write, Checks read-only, Commit statuses read-only. Metadata read-only is implicit. No account permissions, Actions write, Administration, or Workflows permissions. Install on **only** agent-rules, Mandarin_App, Better-Everyday.

Keep central variable RULES_SYNC_ENABLED unset until setup is verified; set it to true to activate distribution. Set repository variable RULES_APP_ID and secret RULES_APP_PRIVATE_KEY in all three repos. The central workflow requests access to the three; relay workflows request only the central repo and use its Contents permission for repository_dispatch. Never use Steve's broad personal gh token as an Actions secret. Keep the private key out of git and logs. Rotate via GitHub App settings and update the three secrets together.

Enable Actions on the new private repo. Keep GitHub Actions paid usage disabled / a zero paid-usage budget with stop-usage enabled, and Vercel on its existing free plan. Jobs use standard Linux runners, 2-minute checks, 2-minute relays, a 15-minute maximum distributor, finite polling, and no recurring schedules. The publisher has no workflow-edit permission. A setup failure is reported centrally; a failed relay opens an issue in its project.

## First migration / activation

1. Compare both repos' local and origin/main shared sections with ~/.codex/AGENTS.md; reconcile all independent changes before replacing anything.
2. Ship central source and both target clients, lightweight checks, relay workflows and build filters. Initial target locks refer to the central bootstrap commit. Do not activate old timestamp-based sync again.
3. Configure the App, then `gh workflow run sync.yml --repo stevemanone/agent-rules`. Confirm both targets' .rules-sync.json commits match central main and both generated checks pass.
4. On first local installation only, back up the global AGENTS.md; after comparing its old shared section to the migration snapshot, install the central generated section and matching ~/.codex/rules-sync.json. Subsequent sessions use `python3 scripts/rules-client.py refresh` from either project. It refuses edited or unrelated local copies and retains a recovery pair.
5. Exercise a harmless real proposal and central distribution, then remove the test sentence centrally. Check all four editing environments can either edit centrally or submit the project proposal. No new cloud secret is needed in agent sessions: only the trusted relay workflow uses the App key.

## Recovery

Check open central issues and Sync rules logs first. Rerun with `gh workflow run sync.yml --repo stevemanone/agent-rules`. A conflicting proposal remains in its project, with no receipt; resolve it in a central PR and include its receipt, then retry. Do not delete proposals to hide failures. A failed check leaves a PR open; fix the check or safely close/recreate the delivery after inspecting its diff. Never force-push main.

If central is unreachable, local refresh tries the current project's fetched origin/main distributed copy. An older or unrelated copy cannot overwrite the current local file. Offline/freshness failures must be stated. Running conversations explicitly reread instructions; there is no hot reload guarantee.

Rollback code through a normal central PR, retaining history. Do not roll back source commit IDs or re-enable newest-timestamp-wins. A generated-copy disagreement must be reconciled as a central proposal before a fresh delivery.
