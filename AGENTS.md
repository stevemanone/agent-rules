# Agent rules infrastructure

`RULES.md` holds Steve's shared rules for every agent and repo. README.md explains how Claude Code loads it on the Mac and in the cloud, the setup scripts, and the new-environment checklist. Codex is not covered (dropped 11 Dec 2026, #65).

- Change `RULES.md` only as its "Changing rules" section says. Work on a feature branch, run `python3 -m unittest discover -s tests -v`, push, open a PR, wait for `rules-check`, and merge with a detailed message.
- Keep `setup/*.sh` safe to pipe from curl: never fail a session, stay silent when a recent copy exists, and keep the tests in `tests/test_setup.py` passing.
- This repo serves Mandarin_App and Better-Everyday. Never add secrets or automation keys here.
- The daily owner-alert task records receipts on issue #8. Preserve them.
