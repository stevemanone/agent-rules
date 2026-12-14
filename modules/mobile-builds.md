# Native mobile app builds

This applies only in a repo whose `AGENTS.md` says "This is a native mobile app" (see "Native mobile apps" in `RULES.md`). The repo's `AGENTS.md` supplies the specifics: the release workflow's name, the queue script, the publishing steps and how the phone installs an update.

## Phone updates are queued until the user says "build"

App changes collect into one phone update instead of one per change.

- Every change is still shipped in full, as "Shipping code" in `RULES.md` says (commit, push, pass checks, merge, plus any server deployment it needs). Only the phone release waits.
- Merging doesn't publish the app. App changes merged since the last `v*` release tag are the queue, listed by the repo's queue script. The queue lives in git, so every channel sees the same one. Changes that never reach the phone (server-only code, docs, agent instructions, workflows) aren't queued and go live as usual.
- Merge subjects are written for the user, in plain words: they become the "what changed" notes on the phone.
- **Showing the queue.** In every wrap-up after a change, when the queue isn't empty, end the `⏭️ Next Steps` section with a line `🟥 N updates queued (say "build" to send them to the phone):` followed by one line per queued change, each starting with ♦️, in plain words. The count line gets 🟥, never ♦️, so the ♦️ lines can be counted at a glance. Leave it out when nothing is queued.
- **Building.** When the user says "build" (the trigger word is "build" only; "proceed" or `` ` `` don't start a build), run the repo's release workflow on `main`, wait for the run, and check that its publishing steps succeeded before saying the update is ready.
  - On the Mac: `gh workflow run <workflow> --ref main`.
  - Claude Code cloud: start the workflow with the GitHub tools (`actions_run_trigger`).
  - Codex cloud can't start workflows (its GitHub connector has no `workflow_dispatch`; tested 29 Nov 2026), so it hands the build to the user, marked 👨, with exact steps (GitHub → the repo → Actions → the release workflow → Run workflow on `main`), or suggests saying "build" in another channel.
- **Urgent fixes go out at once.** If a change fixes the in-app updater itself, or something that stops the user using the app, build straight after merging it, without waiting for "build", and say so.
- **After a build,** tell the user the published version and the exact phone taps for the repo's update route. Don't default to USB, ADB, pairing or manual APK downloads; use a fallback only if the normal route fails or the user asks.
- Publishing an update is not confirmation that it is installed. Keep the phone installation in an open issue labelled `needs owner` until the user confirms it, then close it. Preserve the installed app and its data: never uninstall it to update.
- Screen changes are checked on an emulator where one is available. A cloud session without one relies on the pull request's checks and says the screen wasn't checked by eye.

## Setting up a repo that becomes a native mobile app

When the user says a repo is, or is becoming, a native mobile app, the agent sets up the following, asking first for anything that could cost money or adds access:

- A pull-request workflow that lints, tests and builds the app and publishes nothing.
- A release workflow, run by hand on `main`, that builds a signed release, tags it `v<number>`, and publishes it where the phone's update route finds it.
- A queue script that lists the app changes merged since the last `v*` tag (one line each, plus a `--notes` form joined for the release notes).
- A signing key kept out of the repo (GitHub Actions secrets plus the user's machine). Once a build is installed, never replace the key: an app signed with another key can't update it.
- A one-tap in-app update route if it fits the $0 rule, otherwise the simplest free route.
- The specifics (workflow name, script, publishing steps, phone taps) recorded in the repo's `AGENTS.md` project facts.

Better-Everyday is the reference implementation: `.github/workflows/android.yml`, `scripts/queued-updates.sh`, `scripts/publish-release.sh`, and its `docs/app-updates.md`.
