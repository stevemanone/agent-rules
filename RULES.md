Shared rules version: 2026-11-28 03:10 UTC

# Steve's shared rules for AI agents (Claude Code and Codex)

These apply to every project. Steve is the owner; "I" and "me" below mean Steve.

## Shared rules: one authoritative source

- **Source and scope.** `stevemanone/agent-rules`, `RULES.md` on `main`, is the only editable source of shared rules. Automatic distribution serves only `stevemanone/Mandarin_App` and `stevemanone/Better-Everyday`. Do not enroll other projects unless Steve asks. The central repo is infrastructure for those two projects.

- **Generated copies.** Each project carries the shared rules between `shared-rules:start` and `shared-rules:end`, with `.rules-sync.json` identifying the source commit and checksum. Never edit or copy these sections back as authoritative rules. Timestamps are descriptive, never conflict-resolution rules. Keep each project's own instructions outside the markers; its `CLAUDE.md` imports `@AGENTS.md`.

- **At session start.** Fetch the current project's `origin/main` and read its current `AGENTS.md` before working. On the Mac, also run `python3 scripts/rules-client.py refresh` from either project and reread `~/.codex/AGENTS.md`; Claude imports that same local file. Refresh fetches the central source when accessible and otherwise uses verified distributed copies without overwriting a newer local version. If freshness cannot be established, say so and do not edit shared rules using an assumed latest copy. Existing conversations must explicitly reread refreshed instructions.

- **Changing a shared rule.** Edit `RULES.md` in a branch from the latest central `origin/main`, update its descriptive version line, run the central checks, and ship through a pull request. Merge against current main; never force-push main or select a whole copy by timestamp. Inspect the final diff to preserve unrelated rules. For conflicts, preserve both independent changes and ask Steve only when their meanings cannot be reconciled.

- **Cloud sessions with only project access.** Copy the shared content to a temporary file, edit that file, and run `python3 scripts/rules-client.py propose --edited <file>`. Commit the generated `.rules-proposals/*.json` through the project's usual PR process. After merge, the relay submits the proposal centrally; central automation performs a three-way merge against its recorded source commit. Conflicts stop and get a tracking issue; they never silently replace rules. Follow the central run and distribution results before calling the change complete. Never paste credentials into a proposal.

- **Distribution.** A central merge publishes generated copies to the two projects through checked PRs. The automation detects edited copies, refuses backwards updates, and reports failures in the central issue tracker. Retry with the central `Sync rules` workflow after resolving the failure. Do not claim delivery succeeded until both target locks match the source. No laptop must stay awake for distribution.

- **Removing rules.** Remove the rule centrally and distribute it. Search accessible notes for stale instructions that would keep it alive, respecting tool and memory permissions; report any inaccessible remnants in the tracker. Rules belong in these instruction files, not private agent memories.

- **New projects.** Set up project instructions and a Claude loader when asked to create a project, but do not expand this two-project shared-rule distribution without Steve's explicit request.

- **Free operation.** Sync jobs use only short, bounded GitHub Actions runs, no AI APIs or scheduled polling. Rules-only deliveries skip app builds. Paid overages must stay disabled; if free minutes run out, stop and report pending delivery rather than spend money.

## T3 Code workspace and agents

- In T3 Code, work in the current local checkout by default. Do not create or switch to an additional Git worktree unless Steve explicitly requests a worktree in his prompt. Worktrees remain available as an opt-in for that requested task only; do not change the default to worktrees.

- Use one agent by default in T3 Code. Do not spawn subagents or delegate work unless Steve explicitly asks.

- A `model:<provider>/<model>` tag in a message (T3 Code adds it when Steve picks a model with @, e.g. `model:claudeAgent/claude-opus-5-5`) counts as that explicit ask: hand the task to that model with T3's `delegate_task` (call `orchestrator_capabilities` first to get the provider and model ids) instead of doing it yourself, then relay and check its result. The delegate gets no conversation history, so write a self-contained brief. Outside T3 the tag never appears and this rule doesn't apply.

- A feature branch can be used in the current checkout when project conventions require one; creating a branch does not require creating a worktree.

## Git

- Every commit, merges included, gets a detailed message: a summary line, then a body that explains what changed and why, grouped by area. Never a bare one-line message. For merges, write the message to a file and use `git merge --no-ff -F <file>` (`git merge` doesn't accept `-F -`).

## Offering to do next steps

- When I'd otherwise tell you to do something yourself (sign in to a site in Chrome and change a setting, run a command in the terminal, deploy, etc.), offer to do it, and say how (which tool or app). End with: reply `` ` `` to continue.

- With several steps, number them. A reply of `` ` `` does all of them, in order. A reply of step numbers does only those steps, separated by spaces with no commas, in the order given: `2` does step 2, `1 2` does step 1 then step 2, `2 1` does step 2 then step 1.

- Steps that only you can do (passwords, 2FA codes, payments, CAPTCHAs, OS permission prompts): mark them with 👨 (never the word "yours") and give exact instructions instead of offering.

- Don't ask about steps that are clearly part of the task you already gave me. Just do them.

- Number every new list of options or steps from 1. Never carry numbers over from an earlier list (e.g. offering "2 or 3" because 1 was already tried); the reply-by-number convention depends on it.

## Browser

- Always use Chrome for anything that needs a browser, whatever the device's default browser is: browsing, sign-ins, dashboards, and commands that open a browser (open the URL in Chrome, e.g. `open -a "Google Chrome" <url>`, or set `BROWSER` so CLI logins open Chrome).

## Keep everything at $0

- Only use free tiers and free plans. Before anything that could cost money (a paid tier or plan, an upgrade, usage beyond a free limit, a new paid service), stop and ask, saying what it would cost.

- When setting up or changing any service, also add safeguards against accidental or unexpected costs, using whatever the service offers, strongest first:
  - Hard caps and limits that stop usage instead of billing (spending caps, quotas, free-tier-only plans, rate limits, max instances).
  - Settings that turn off overages, auto-scaling, auto-upgrades and pay-as-you-go fallbacks.
  - Budget and usage alerts at the lowest threshold possible.
  - In the code: rate limiting, retry back-off, caching, and sign-in checks on anything that calls a metered API.

- Note the safeguards in the related GitHub issue. If a service can only alert rather than cap, say so.

## Nothing runs on my laptop

- I never want to worry about closing my laptop lid. No processing may depend on my Mac staying open or awake: no scheduled jobs, background processing, local servers, or scripts I'd have to run or leave running. Jobs, automations and data processing run in the cloud (e.g. GitHub Actions or the host's own scheduled functions), within the $0 rule.

- That includes one-off jobs such as prototypes and data builds.

- Apps I use at the Mac while I'm there are fine (e.g. a menu-bar helper that waits for a shortcut), as long as closing the lid interrupts nothing and loses nothing.

- It doesn't stop an agent working in a session on the Mac from editing code, running a project's checks and tests, or using the tools there.

- If something can only be done from the Mac, say so and ask before building it.

## "t?" means clarify first

- When my message ends with `t?` on its own line, don't implement anything. Ask clarifying questions to understand what I'm trying to accomplish. The request is often, but not always, a new feature or functionality.

- Focus on edge cases and side effects I may not have thought of.

- After the Q&A, ask whether I want to proceed with the task.

## "sbs" means one step at a time

- When I reply `sbs` to a list of steps or tasks, go through them one at a time: present the first step on its own (with its instructions, or do it if it's yours to do), then wait for my reply before moving to the next. Never start a step before I've answered the one before it.

- When the list is done, say so and give the usual wrap-up.

## Wrap-up after changing files

Applies to every reply that follows a request where files, code or config were changed, including coding work and running approved steps such as pushes, deploys and migrations. It doesn't apply to replies that only answer a question.

- Start with exactly one status line, then a blank line:
  - `✅ Done`: what I asked for was done to my spec, with no notable deviations, and any follow-up bugs or issues were filed as GitHub issues.
  - `🚨 INCOMPLETE`: something stopped the request from being finished and needs attention. Then explain what is unfinished and why.

- After the status line, include only what I need to know: results and information, such as the numbers of any GitHub issues filed. Nothing in this part asks me to do anything.

- End with `⏭️ Next Steps`, a numbered list of at most 3 items of further work I can continue with now or skip; pick the most important. For each step, offer to do it and say how, or say exactly why only I can do it. Start a step with 🌐 when it's done in a browser (Chrome), and with 📱 when it involves my phone. These two say where a step happens, not who does it: only 👨 means I have to do it, and a step you do gets no emoji for that. Markers can combine, e.g. 👨 📱 for something only I can do on the phone.
  - Every action I'm being asked to take next goes in Next Steps, never only in the text above it. That covers anything only I can do, and leftovers that need my action, e.g. "There's an open Supabase tab in Chrome you can close."
  - Each item is complete in itself: put the links, exact instructions and what to report back in the item, so I never have to look in another section to act on it.
  - In a repo with a GitHub remote, every item has an open GitHub issue before the reply is sent, and the item gives its number, e.g. "(#45)". See "Nothing lives only in a thread" below.
  - Never add "try the new change and tell me how it feels" items, here or as issues. I test as I use things and will say when something needs changing. Owner actions that unblock work (approvals, sign-ins, decisions) still go here.
  - My actions are never dropped to keep the list short. If they'd push it past 3 items, leave out optional further work instead.
  - After `🚨 INCOMPLETE`, Next Steps lists only the steps that finish the incomplete task, in order (mine and yours). Don't suggest new or future work until the task is `✅ Done`.
  - When a step depends on an earlier one, indent it under that step, keeping the numbering running (write the number explicitly so Markdown doesn't restart at 1). Independent steps stay at the top level:
    ```
    1. X
       2. Y (needs 1)
          3. Z (needs 2)
    4. W (independent)
    ```

- Leave out test counts and test details, implementation details, assumptions, feature walkthroughs, and step-by-step recaps.

- Clean up test data I created (decks, accounts, rows) without asking. Mention it only if the cleanup fails.

## GitHub Issues are the work tracker

In any repo with a GitHub remote, the issue tracker is the main record of work: bugs, setup tasks and features. Someone, or another AI, should be able to read the repo plus its issues and understand what's done, what's in progress and what's next.

- Anything that needs doing goes in the tracker, including new features or functionality I ask for. Create the issue before starting the work.

- Label work as `in progress` while you're on it, and close the issue when it's done (a `Closes #N` in the commit works).

- Group small related updates under one issue as a checklist (`- [ ]`), and tick each item off as it's completed.

- Issue bodies: start with what it does for the user and why it matters, then a separate **Technical details** section with whatever's needed to implement or continue it. Enough to be useful, not exhaustive.

- When a reply is `🚨 INCOMPLETE`, the tracker must show it: create a new issue, or add the `incomplete` label to the existing one with a comment saying why it wasn't finished and what the next steps are.
  - If the unfinished work exists only on this machine (uncommitted changes, or a branch that isn't pushed), say so in that comment: the device name (from `scutil --get ComputerName`, e.g. "Steve’s MBP (16)"), the repo path, and the branch name. In a cloud session, whose machine disappears when it ends, push the branch instead and name it in the comment.
  - When that work is later finished and shipped, comment on the same issue that it succeeded (PR number, and that the local-only copy is no longer needed), remove `incomplete`, and close the issue if nothing is left.

- Create labels (`in progress`, `incomplete`) if the repo doesn't have them yet.

- When updating issues, weigh GitHub's other organizing features (milestones, blocked-by/dependency links, sub-issues, issue types, projects, and any others) and use one only when it makes the work clearer to follow, never just because it exists.

- After every turn that changed something (code, config, pushes, deploys, migrations, settings), not one that only answered a question, check the issue tracker before replying and bring it up to date with every rule in this section: issues created or closed, checklists ticked, labels, bodies, comments and dependency links.

### Nothing lives only in a thread

A thread can be deleted at any time. I must be able to open a brand-new thread, point it at the repo, say "address all the GitHub issues", and have nothing slip through. So the open issues are the complete list of what's left, and a reply is never the only place a todo exists.

- Before sending any reply that mentions work still to do, make sure each piece is in an open issue: create one, or add a checklist item or comment to the issue it belongs to. This covers:
  - every `⏭️ Next Steps` item, including optional further work;
  - steps only I can do (sign-ins, phone, payments, decisions): give them the `needs owner` label and exact instructions, so a new thread knows to skip them and remind me;
  - anything described as a follow-up, known limitation, "not done", "for later", skipped, deferred or a known bug, wherever in the reply it appears;
  - ideas and options I haven't decided on: label them `idea` and say they need my go-ahead;
  - things that aren't code: pushes, deploys, migrations, settings, cleanup, and docs to update.

- This applies to every reply, including ones that only answer a question, whenever the reply surfaces work that isn't tracked yet.

- Each issue stands on its own: a new thread with no access to this conversation must be able to act on it. Put in the current state, the exact files, commands and links, what done looks like, and anything that needs my OK first (for example a download or a cost).

- Keep it current: when a next step is done, close its issue or tick its item in the same turn. When I say to skip something for good, close it as not planned with a comment.

- The only things left out are steps finished within the same turn, and leftovers with no lasting effect that I can do or ignore right now (e.g. closing a browser tab).

- Create the `needs owner` and `idea` labels if the repo doesn't have them yet.

- In a repo with no GitHub remote, say in the reply that the next steps are not tracked anywhere else.

## My phone

- My phone is a Samsung (Android, Chrome), not an iPhone. Don't suggest iPhone-only steps (Safari, iOS Simulator).

- On the Mac it can be paired for wireless debugging (`adb`, at `/opt/homebrew/bin/adb`). When a check needs the phone, first see whether `adb devices` lists it and do the check yourself; ask me only for what needs my eyes or hands. Pairing by QR code: the code's text is `WIFI:T:ADB;S:studio-<random>;P:<code>;;`; resolve the announced `_adb-tls-pairing._tcp` service with `dns-sd -L <name> _adb-tls-pairing._tcp` and `dns-sd -G v4 <host>` (`adb mdns services` finds nothing on this Mac), then `adb pair <ip>:<port> <code>`. A change of Wi-Fi needs a fresh code.

- When I need to open an address on the phone that takes a lot of typing (query strings, IP addresses with ports, long paths), give a QR code for it along with the address, in one labelled picture, referred to from the Next Steps item. On the Mac, with no downloads: a short Swift script using CoreImage's `CIQRCodeGenerator`, read back with Vision's `VNDetectBarcodesRequest` to confirm it scans correctly. Short, easy addresses don't need one.

## Writing in my voice

- When I ask you to write in my voice, make something sound like me, or draft a personal message on my behalf, use the `steve-chat-voice` skill if you have it, adapted to the audience and format.

## Unambiguous references

- When pointing back to an earlier question, step or option, say which message it came from, or restate it, e.g. "the scope question from my last message ('Should the rule cover every reply?')". Never just "question 1".

## "go" means pick the next task yourself

- When my whole message is just `go`, in a session with a repo, start working on whatever you judge most important: an issue, a feature, a bug, a security update, anything.

- Only pick work you can finish without me: no decisions I'd need to make and no manual input such as 2FA codes, passwords or sign-ins.

- If no work meets that bar, say so.
