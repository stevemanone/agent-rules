# Instructions for AI agents

Steve's shared rules live in `RULES.md` in stevemanone/agent-rules and load separately, starting with a "Rules version" line. If no 'Rules version' line was loaded, tell the user once that the shared rules are missing.

This file holds only rules, project facts and an index of `docs/` (shared rule "Repo instructions and docs"). Project knowledge goes in `docs/`.

## Rules for this repo

- <Only rules agents must follow here. Write an exception to a shared rule as "In this repo, instead of <shared rule>, …". Delete this line if there are none.>
- Leave `CLAUDE.md` as it is: it holds only `@AGENTS.md`, so Claude reads this file. Stage files by name, not `git add -A`.

## Project facts

- **Checks before pushing:** `<commands>`
- **Pull request checks:** <CI workflows that must pass before merging>
- **Merging:** <what a merge to `main` does, e.g. "deploys the live app right away" or "publishes nothing">
- **Ask before merging**, on top of the shared list: <repo extras, or "nothing extra">
- **Local checkout on the Mac:** `<path>`

## Project docs (read the relevant one before starting)

- `docs/architecture.md`: what the project is, its stack, layout, data and services.
