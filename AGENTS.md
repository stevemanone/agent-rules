# Agent rules infrastructure

Read RULES.md for Steve's shared instructions. This repo serves only Mandarin_App and Better-Everyday.

Work on a feature branch, run `python3 -m unittest discover -s tests -v`, push, open a PR, wait for rules-check, and merge with a detailed message. The initial empty-repository bootstrap is the sole exception to feature branches. Never expose automation keys or enroll another project. Do not edit generated project sections directly. See README.md for setup, recovery, and operation.

When triaging rule-sync issues in any of the three repositories, resolve agent-actionable problems yourself. If only Steve can unblock a problem, apply `needs owner` and `rule-sync` and write the exact action needed in its body. Remove `needs owner` when his intervention is no longer required. The daily email reads those labels; never label ordinary failures as owner work merely to raise an alert. Preserve bot notification-state comments on central issue #8. See README.md before retrying an uncertain email delivery.
