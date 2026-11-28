# Closed rule-sync issues (historical context)

These issues were already closed. They are copied here verbatim for historical context only; nothing in them is open work.

## Mandarin_App #53: Set up cloud rules: make cloud Claude sessions follow your CLAUDE.md

- State when archived: **closed** (closed 2026-11-28)
- Opened: 2026-11-22 · Labels: needs owner · Original: https://github.com/stevemanone/Mandarin_App/issues/53

### Body

Your instructions for Claude (how replies should sound, "GitHub Issues are the work tracker", "Nothing lives only in a thread", and so on) live in `~/.claude/CLAUDE.md` on your Mac. Cloud sessions (claude.ai/code, the mobile app) start in a fresh container without your Mac's home folder, so they **never see those rules**. This was found on 22 Nov 2026: a cloud thread was asked to re-read the file, and it wasn't there.

That matters because a new cloud thread told to "address all the GitHub issues" would work without your rules. It could, for example, leave todos only in its replies.

Cloud sessions read only two things you control: **the repo's own `CLAUDE.md`** and **the cloud environment's setup script**. So there are two ways to bring the rules over. Many people use both.

**Option 1: put project rules in this repo's `CLAUDE.md`** (for example the issue-tracking rules)
- [ ] **Owner:** paste the sections you want into a thread (Claude can't read your Mac's file from the cloud), or tell Claude to copy them while working on your Mac.
- [ ] Claude adds them to `CLAUDE.md` at the repo root under a heading such as "Working rules", commits and pushes. Every session on this repo then follows them, on your Mac or in the cloud.
- Downside: two copies. If you change the global file, copy the change here too.

**Option 2: have the setup script recreate your global file in every cloud session** (for rules that apply to every repo, like reply style)
- [ ] **Owner:** in claude.ai → Claude Code, open the environment menu in a session's title bar → **Edit** → **Setup script**, and add:
  ```bash
  mkdir -p ~/.claude
  cat > ~/.claude/CLAUDE.md <<'EOF'
  (paste your global ~/.claude/CLAUDE.md here)
  EOF
  ```
  Or paste the file into a thread, and Claude can propose the setup-script change for you to approve.
- The script runs before Claude starts in every new cloud session on that environment, whatever the repo. It doesn't affect a session that's already running.
- Keep secrets out of it: the script is stored in plain text and is visible in the environment settings.
- Downside: two copies again. If you edit the file on your Mac, update the script too.

**Check it worked**
- [ ] Start a new cloud session on this repo and ask "what are your instructions about GitHub issues?". It should quote your rules without being told.

## Technical details
- Cloud sessions load the repo's root `CLAUDE.md` (and any nested `CLAUDE.md` files and `.claude/` settings in the clone), plus whatever the environment's setup script writes before Claude starts, such as `~/.claude/CLAUDE.md`. Nothing from your Mac's home folder is copied over.
- A setup script proposed through Claude's environment tool is limited to 100 lines of 200 bytes each. A longer file can be added by hand in the settings, or kept in a repo the session can reach, with the script copying it from there.
- Done when: a fresh cloud session follows your rules without being told.

### Comment 1 (2026-11-28 01:23 UTC)

Done, by option 1 in a slightly different form. Your shared rules now sit in this repo's `AGENTS.md` between the `shared-rules:start` and `shared-rules:end` markers, and `CLAUDE.md` holds just `@AGENTS.md`, so every cloud session on this repo loads them. The same section is kept in sync with `~/.codex/AGENTS.md` on the Mac and with `stevemanone/Better-Everyday`, and the sync is checked at the start of each Mac session. That removes the 'two copies drift apart' downside.

Option 2 (a setup script that recreates `~/.claude/CLAUDE.md`) isn't needed: it would only matter for repos that aren't synced.

How we know it works: the cloud sessions working on notes from the app have been following the rules on their own, e.g. tracking leftover work in issues (see the comments on #155 and #139).

---

## Mandarin_App #113: Idea: one shared copy of the global AI rules for Claude and Codex

- State when archived: **closed** (closed 2026-11-26)
- Opened: 2026-11-26 · Labels: idea · Original: https://github.com/stevemanone/Mandarin_App/issues/113

### Body

Needs the owner's go-ahead.

The global rules now exist twice: \`~/.claude/CLAUDE.md\` (Claude) and an appended copy in \`~/.codex/AGENTS.md\` (Codex, ChatGPT), made 26 Nov 2026. Editing one and forgetting the other lets the two AIs drift apart.

## Technical details
- Make \`~/.codex/AGENTS.md\` the single source (Codex can't import other files, but Claude can), and replace the copied section of \`~/.claude/CLAUDE.md\` with one line: \`@~/.codex/AGENTS.md\`.
- Keep the Claude-only and Codex-only bits (e.g. the steve-chat-voice line, the \`model:\` tag rule) where each belongs.
- Backup of the Codex file before the copy: \`~/.codex/AGENTS.md.bak-20261126\`.
- Done when a rule edited in one file reaches both Claude and Codex.

---

## Mandarin_App #114: Idea: put Claude's remembered Mandarin_App rules in AGENTS.md so Codex follows them too

- State when archived: **closed** (closed 2026-11-26)
- Opened: 2026-11-26 · Labels: idea · Original: https://github.com/stevemanone/Mandarin_App/issues/114

### Body

Needs the owner's go-ahead.

Some working rules for this app live only in Claude's private memory on the Mac, so Codex (ChatGPT) and cloud Claude sessions don't know them, for example: no "try the new feature and give feedback" next steps; the app must run smoothly offline on the phone; never suggest resetting the app's data; QR codes with long phone links; the phone is an adb-paired Samsung.

## Technical details
- Source: \`/Users/steve/.claude/projects/-Users-steve-Documents-Mandarin-App/memory/*.md\`.
- Add the project-specific ones as a short section in the repo's \`AGENTS.md\` (which both Claude and Codex read), shipped by PR and merge as usual. Never commit \`CLAUDE.md\`.
- Done when the rules are in \`AGENTS.md\` on \`main\`.

---

## Mandarin_App #115: Idea: one set of AI rules shared by Claude and Codex, on the Mac and in the cloud

- State when archived: **closed** (closed 2026-11-26)
- Opened: 2026-11-26 · Labels: idea, needs owner · Original: https://github.com/stevemanone/Mandarin_App/issues/115

### Body

Needs the owner's go-ahead.

Goal: when the owner says "update the rules to do XYZ" in T3, Claude Code or the Codex app, the change reaches every future Claude Code and Codex session, local and cloud, in every repo (including new ones), with no manual steps.

## Plan
- One rules file in its own GitHub repo (e.g. \`ai-rules\`), cloned on the Mac. \`~/.claude/CLAUDE.md\` and \`~/.codex/AGENTS.md\` both point at it.
- A rule in that file: "to change a rule, edit this file, commit and push it in the same turn"; project-only rules go in that repo's \`AGENTS.md\`; nothing rule-like goes only into Claude's private memory.
- Cloud: a one-time setup script in each cloud service's environment downloads the rules file at session start, so new repos get it automatically.

## Gaps to settle
- Cloud sessions can't see the Mac, so the rules must live online. A public repo needs no password but anyone can read the rules; a private one needs a read-only token in each cloud service.
- One-time setup per cloud service (Claude cloud environment, Codex cloud environment). Codex cloud may need an environment per repo, which would be a small step per new repo; check before building.
- Syncing relies on the AI pushing after it edits; a file edited by hand needs a small auto-push job on the Mac.
- Cloud sessions pick up rules when they start, not mid-session.
- Regular chats in the Claude and ChatGPT apps don't read these files.
- Rules must be written for both tools; Mac-only rules (Chrome, adb, file paths) simply won't apply in the cloud.

## Technical details
- Supersedes #113 and #114 if adopted. Related: #53 (cloud rules for Claude).
- Current files: \`~/.claude/CLAUDE.md\`, \`~/.codex/AGENTS.md\` (backup \`~/.codex/AGENTS.md.bak-20261126\`), memories in \`~/.claude/projects/-Users-steve-Documents-Mandarin-App/memory/\`.

### Comment 1 (2026-11-26 20:26 UTC)

Owner's decisions (26 Nov 2026):
- Rules repo is **private**; a read-only key per cloud service is fine.
- One-time and per-new-repo setup is fine as long as it's light and built into the rules: when the owner asks Claude or Codex to start a new repo or project, it sets all of this up itself and walks him step by step through anything only he can do.
- No auto-push job: the owner never edits the rules file by hand.
- Accepted: cloud sessions load rules at start only; regular chat apps aren't covered; Mac-only rules won't apply in the cloud.

Still open (see thread summary): who may change rules (local only, or cloud too); pulling the latest rules at the start of each local session; key expiry; setting up existing repos once.

### Comment 2 (2026-11-26 20:30 UTC)

More decisions (26 Nov 2026):
- Cloud sessions may change rules too (leaning yes; not hard). Needs a **read/write** key limited to the rules repo, set to never expire. Codex cloud blocks internet for the agent by default, so its environment must allow github.com.
- Because rules can change outside the Mac, every local session pulls the latest rules first (only one Mac is used, but cloud edits make this necessary). Follow up when building.
- Removing a rule must sync like adding one: deleted from the shared file and pushed. When migrating, clear every old copy (the rules in \`~/.claude/CLAUDE.md\`, the appended section in \`~/.codex/AGENTS.md\`, Claude memories) so the shared file is the only place a rule lives and a removed rule can't survive elsewhere.
- Two sessions editing at once: pull before editing and retry the push; history allows undo.

### Comment 3 (2026-11-26 20:42 UTC)

Alternative raised by the owner (26 Nov 2026), awaiting his pick: no separate rules repo. Each project's \`AGENTS.md\` carries a marked shared section with the global rules, identical in every repo, and the Mac's \`~/.claude/CLAUDE.md\` / \`~/.codex/AGENTS.md\` hold the same text. Cloud sessions already see their repo, so no keys, cloud setup scripts or Codex internet access are needed. Cost: copies in several repos; a rule changed locally is pushed to every active repo in the same turn, but one changed in a cloud session reaches the other repos only when the next session on the Mac spreads it. Active repos today: Mandarin_App, claude-tools.

### Comment 4 (2026-11-26 20:50 UTC)

Built with copies in each project repo, not a separate rules repo (owner's choice, 26 Nov 2026), in PR #116. Copies: `~/.codex/AGENTS.md` on the Mac (loaded by `~/.claude/CLAUDE.md`) and the marked section of this repo's `AGENTS.md`. claude-tools is excluded. No manual steps were needed. The section itself documents syncing, removal, new repos, and how to move to a single rules repo later. Backups of every old copy: `~/Documents/ai-rules-backup-20261126`.

---

## Mandarin_App #123: Rule: nothing runs on my laptop (shared rules)

- State when archived: **closed** (closed 2026-11-27)
- Opened: 2026-11-27 · Labels: none · Original: https://github.com/stevemanone/Mandarin_App/issues/123

### Body

## What it does for you

A new rule for every project: nothing you build may need your Mac to run it. Jobs, automations and data processing run in the cloud, so the laptop can be closed or off and everything keeps working.

Said by the owner on 26 Nov 2026, first about the video feed (#122) ("I don't want anything to run on my laptop"), then confirmed as "a rule for this project and all projects going forward".

## Technical details

The rule goes in the shared rules (the text between the `shared-rules` markers), as a new section "Nothing runs on my laptop" after "Keep everything at $0", with the version line updated. Every copy must match:

- [x] `~/.codex/AGENTS.md` on the Mac
- [x] `stevemanone/Mandarin_App` `AGENTS.md` (pull request, merged)
- [x] `stevemanone/Better-Everyday` `AGENTS.md` (pull request, merged)

The wording says agents working in a session on the Mac still edit code and run checks there; that part is the agent's reading of the rule, not the owner's words.

---

## Mandarin_App #132: Rule: reword "Nothing runs on my laptop" to what the owner meant

- State when archived: **closed** (closed 2026-11-27)
- Opened: 2026-11-27 · Labels: none · Original: https://github.com/stevemanone/Mandarin_App/issues/132

### Body

## What it does for you

The "Nothing runs on my laptop" rule (added in #123) is reworded to say what the owner means by it. On 27 Nov 2026 he clarified: "the rule is that I don't want processing to happen on my laptop, ie. I don't ever want to worry about closing the laptop lid." Apps he uses at the Mac while he is there, such as the capture helper, are fine as long as they don't run continual processes that closing the lid would disrupt.

The first wording listed "helper apps" among the things not allowed, which was the agent's reading and was wrong.

## Technical details

The section between the `shared-rules` markers changes in every copy, with the version line updated:

- [x] `~/.codex/AGENTS.md` on the Mac
- [x] `stevemanone/Mandarin_App` `AGENTS.md` (pull request, merged)
- [x] `stevemanone/Better-Everyday` `AGENTS.md` (pull request, merged)

This also settles #126 (the Mac capture helper stays).

### Comment 1 (2026-11-27 06:56 UTC)

All three copies now carry the reworded rule and match: `~/.codex/AGENTS.md`, Mandarin_App (pull request #133) and Better-Everyday (pull request stevemanone/Better-Everyday#28).

---

## Better-Everyday #68: Idea: add an 'sbs' shortcut to the shared rules (one step at a time)

- State when archived: **closed** (closed 2026-11-28)
- Opened: 2026-11-28 · Labels: idea · Original: https://github.com/stevemanone/Better-Everyday/issues/68

### Body

Steve asked on 27 Nov 2026 whether 'sbs' (step by step) is already a shortcut. It isn't. The shared rules only have ` (do all steps), step numbers, `t?`, `go` and, in this repo, `build`.

Proposed meaning: when Steve replies `sbs`, take the current list of steps or tasks and walk him through them one at a time. Present one step, wait for his reply, and only then move to the next.

**Needs Steve's go-ahead** before adding it.

## Technical details
- This is a shared-rules change. Add it under "Offering to do next steps", set the `Shared rules version:` line to the current UTC time, and write it to every copy in the same turn: `~/.codex/AGENTS.md` and the shared section of `AGENTS.md` in both `stevemanone/Better-Everyday` and `stevemanone/Mandarin_App`, shipping each repo by PR.
- Decide how it combines with step numbers (e.g. `sbs 2 3` walks through only those steps) and what a reply means mid-walk (` = do this step and continue).

---

## Better-Everyday #70: Add Steve's other GitHub repos to the synced rules list

- State when archived: **closed** (closed 2026-11-28)
- Opened: 2026-11-28 · Labels: needs owner · Original: https://github.com/stevemanone/Better-Everyday/issues/70

### Body

Steve's rule (added 28 Nov 2026, "Every repo is synced"): no repo should be missing from the synced rules list. Until a repo is added, every session in it starts each reply with a ‼️ reminder.

Only Mandarin_App and Better-Everyday are synced. Steve's other non-archived repos under stevemanone are: ai-spend-report, claude-tools, cloudinary-intro-nodejs, Raspberry_Pi_Atlas, WebScapper, stevemanone.github.io, reviewing-a-pull-request, pymongo-fastapi-crud, scrapy and conversations.

**Needs Steve to say which to add** (all of them, or only the ones he still works in). Some may be old forks or experiments.

## Technical details
For each repo:
- Put the shared section (from `<!-- shared-rules:start -->` to `<!-- shared-rules:end -->`, copied from `~/.codex/AGENTS.md`) in its `AGENTS.md`.
- Add a `CLAUDE.md` that holds just `@AGENTS.md` if there isn't one.
- Ship both the way that repo ships changes (default: branch, PR, merge).
- Add the repo to the synced list in the "Where the copies live" bullet, set the version line to now, and update every copy (`~/.codex/AGENTS.md` and every synced repo).
- Clone any repo that isn't on the Mac yet into `/Users/steve/Documents/<repo>` and record that path in the list.

### Comment 1 (2026-11-28 02:14 UTC)

Steve said on 28 Nov 2026 to add no other repos. The rule stays: a session in an unsynced repo still opens each reply with the ‼️ reminder.

---

## Better-Everyday #72: Central shared rules with automatic distribution

- State when archived: **closed** (closed 2026-11-28)
- Opened: 2026-11-28 · Labels: none · Original: https://github.com/stevemanone/Better-Everyday/issues/72

### Body

Make shared agent rules reliable across local Codex, local Claude Code, and cloud sessions in Mandarin_App and Better-Everyday. Steve approved the central-source migration and explicitly limited distribution to those two projects.

- [x] Reconcile current copies; all five local/remote sections matched before migration.
- [x] Create private authoritative repo stevemanone/agent-rules and preserve unrelated rules.
- [x] Implement conflict-safe proposals, generated locks, conservative local refresh, bounded distribution and failure reporting.
- [x] Obtain two Claude Opus 5.5 reviews and fix their blockers.
- [x] Merge central implementation (agent-rules#3) and Mandarin integration (#186).
- [x] Adopt local shared file; Claude still imports the same ~/.codex/AGENTS.md.
- [x] Merge Better-Everyday#74 after its final checks passed (merge 4cdaa90).
- [x] Configure dedicated publisher and Actions-only relay Apps; verify no paid overages. Completed setup: stevemanone/agent-rules#2.
- [x] Enable sync and verify central changes plus both project proposal routes, both distributed locks, build skipping and local refresh. Clean up test rules.

## Technical details

Automatic shared-rule sync is active for Mandarin_App and Better-Everyday only. No owner action remains.

## Technical details

- Publisher App stevemanone-shared-rules, ID 5961958, installation 186704689: Contents/Pull requests/Issues write; Checks/Commit statuses/Metadata read. Installed only on agent-rules, Mandarin_App and Better-Everyday. RULES_APP_ID and RULES_APP_PRIVATE_KEY are stored only in agent-rules.
- Relay App stevemanone-rules-relay, ID 5961892, installation 186704315: Actions write and Metadata read only. Installed only on agent-rules. RULES_RELAY_APP_ID and RULES_RELAY_APP_PRIVATE_KEY are stored in both projects. Publisher key is absent from projects.
- Both Apps are private with webhooks disabled. Central RULES_SYNC_ENABLED=true.
- Recovery: inspect central synchronization failure issues, reconcile conflicts without replacing unrelated rules, then run gh workflow run sync.yml --repo stevemanone/agent-rules --ref main. Local refresh: python3 scripts/rules-client.py refresh from either project, then reread ~/.codex/AGENTS.md. Full operating instructions are in central README.md.

Activation completed on 2026-11-28. Both project locks and clients match canonical source revision ebb6139f073a82b4a52dd02e26e0b72a38dfea14, checksum 8e614acf0bad64f602822796bb17ff398aa786d9c91659829281c6f701f010c0. Local Codex rules match; Claude imports that same local file.

Live evidence:
- Initial distribution exposed Vercel author and GitHub merge-method errors; central PR #5 fixed both. Retry run 46107652570 succeeded, delivering via Mandarin #191 and Better Everyday #83.
- Mandarin proposal #192 and Better Everyday #85 triggered their Actions-only relays successfully (runs 46107779585 and 46107789405). Central PRs #6 and #7 recorded receipts without changing RULES.md. Run 46107800135 and subsequent no-op runs succeeded.
- Better Everyday rules deliveries run only lightweight rule checks, not Android; proposal/lock updates do not enter the phone queue.
- Mandarin production merge 1172e51022ee5b9675ddbde3d0b997cb4e9e8b5d has Vercel SUCCESS, Canceled by Ignored Build Step. Mandarin #193 disables preview deployments for reserved rules-sync/** branches. Validation PR #194 passed rules-check without any Vercel deployment or status, confirmed in the deployment dashboard; closed without merging and its branch deleted.
- Temporary proposals removed by Mandarin #193 and Better Everyday #86. Central processed receipts retained for audit/replay protection. Temporary PEM downloads removed after successful App authentication; keys exist only in the intended Actions secrets.

Cost safeguards: account-wide GitHub Actions paid budget $0 with Usage blocked; included-usage alerts On. Vercel SM team remains Hobby with no payment method and auto-reload Off. No schedules, AI API calls, paid upgrades or Mac background processes added. Sync check/relay jobs are bounded at 2 minutes and central distribution at 15 minutes.

All changes are pushed and merged; local checkouts are clean on main. No local-only implementation remains.

### Comment 1 (2026-11-28 03:04 UTC)

Steve requested logic to avoid triggering build workflows for rules distribution. Include this in the proposed implementation: shared-rule/documentation-only updates must skip expensive application build jobs; mixed changes containing app/build inputs must still run the normal checks. Inspect each repo workflow and branch-protection requirements before choosing path filters versus an always-running lightweight change-detection job with conditional build jobs, so required checks do not stay pending. Do not globally suppress CI or bypass validation. Verify rules-only, app-only, and mixed-change cases. This adds a requirement to the proposal; the overall migration is still awaiting approval.

### Comment 2 (2026-11-28 03:09 UTC)

Steve approved implementation in this thread, limited to Mandarin_App and Better-Everyday plus the local shared file. All five current local/remote shared sections match byte-for-byte at version 2026-11-28 02:14 UTC. Preserve unrelated rules and project sections. Claude Opus 5.5 will review before completion. Cross-repository automation credentials are not yet configured; do not put the existing broad personal CLI token in Actions.

### Comment 3 (2026-11-28 03:24 UTC)

Implementation is pushed in Better-Everyday#74, Mandarin_App#186 and agent-rules#3. Both project checks pass locally; Claude Opus 5.5 review found and prompted fixes for publisher-key isolation, phone-queue exclusions and independent failure handling. A focused review recheck is running. Set merge defaults on the three repos to PR_TITLE + PR_BODY so tool-driven merges retain detailed descriptions. Activation remains disabled and tracked in agent-rules#2, including two scoped Apps and live free-usage verification.

### Comment 4 (2026-11-28 03:33 UTC)

Better-Everyday#74 is merged at 4cdaa90. Local main is updated and clean; the feature branch was deleted. The generated rules check passes, and the phone-update queue is empty. All three implementation PRs are merged. No local-only implementation remains. The migration remains incomplete solely pending the scoped GitHub App setup/free-usage verification and live end-to-end activation tracked in stevemanone/agent-rules#2; publishing is still disabled.

---
