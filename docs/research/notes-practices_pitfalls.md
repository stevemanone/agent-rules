# Practitioner best practices and pitfalls for managing AI coding agent instruction files (solo developer, local + cloud, many repos)

Research date: 28 Nov 2026. Sources are mostly 2025-2026. "Evidence" means a study or measurement; "opinion" means practitioner or vendor advice. Some numbers came only from secondary write-ups; those are marked.

## 1. How much instruction text is too much?

### Takeaway
Measured evidence and vendor guidance agree: every always-loaded line costs some attention on every task. Adherence drops as instruction count grows, and broad "overview" content does not help. The consensus is a short always-loaded core (Anthropic: under 200 lines per file; HumanLayer: under 300 lines, theirs under 60), with procedures moved into skills, path-scoped rules and pointers.

### Cited Findings
**Evidence (studies)**
- IFScale ("How Many Instructions Can LLMs Follow at Once?", Distyl AI, NeurIPS 2025): 20 frontier models given 10–500 simultaneous instructions. The best models reached only about 68% accuracy at 500 instructions. Models favour earlier instructions, and that bias peaks around 150–200 instructions. — [arXiv 2507.11538](https://arxiv.org/abs/2507.11538); [NeurIPS page](https://neurips.cc/virtual/2025/122417)
- Gloaguen et al. (ETH Zurich, ICLR 2026), "Evaluating AGENTS.md": across several agents and LLMs, context files "do not generally improve task success rates" and raise inference cost by over 20%. Repository overviews "were not helpful". Agents do follow the instructions, and context files help mainly for non-standard practices. Recommendation: human-written files should state only minimal requirements. — [arXiv 2602.11988](https://arxiv.org/abs/2602.11988); [ICLR 2026](https://iclr.cc/virtual/2026/10018749)
  - A secondary summary gives the effect sizes: developer-written files about +4% on average, LLM-generated files slightly negative. I did not verify this in the paper itself. — [search summary of arXiv 2602.11988v1](https://arxiv.org/html/2602.11988v1)
- Galster et al., "On the Impact of AGENTS.md Files on the Efficiency of AI Coding Agents" (Codex, 10 repos, 124 PRs): with an AGENTS.md, median runtime was about 28.6% lower and output tokens about 16.6% lower, with comparable completion. This partly contradicts the cost finding above: a focused file can make the agent more efficient. — [arXiv 2601.20404](https://arxiv.org/abs/2601.20404)
- Studies reported by Addy Osmani (Aug 2026) and not checked against the original papers:
  - "Configuration smells" in 100 popular repos: lint leakage 62%, context bloat 42%, skill leakage 35% (arXiv 2606.15828).
  - Context files across 288 runs and 17 tasks gave no clear correctness gain but changed agent behaviour (arXiv 2607.27250).
  - Prose summaries answered 4 of 45 behavioural questions where the source code answered 27 (arXiv 2607.09691).
  - Anthropic reportedly removed over 80% of Claude Code's system prompt for Claude 5-generation models with no measurable eval loss (internal, not public).
  - [Audit your Agent files – Addy Osmani](https://addyosmani.com/blog/audit-your-agent-files/)

**Vendor guidance**
- Anthropic best practices, "Keep CLAUDE.md short": "every line in it takes a little of Claude's attention on *every* task, whether it's relevant or not." Keep only commands to verify work, misleading spots in the code, decisions not visible in the repo, and "anything you've had to correct twice already". Don't describe architecture or file layout: "Claude reads the repo itself." — [Claude Code best practices](https://code.claude.com/docs/en/best-practices)
- Anthropic memory docs: "target under 200 lines per CLAUDE.md file. Longer files consume more context and reduce adherence." Imports "help you organize a long file but don't reduce its context cost." Contradictory instructions mean "Claude may pick one arbitrarily". User-level and project rules don't override each other ("Claude may follow either one"). Multi-step procedures belong in skills or path-scoped rules. `/doctor prompt-audit` flags outdated or contradicting instructions. — [How Claude remembers your project](https://code.claude.com/docs/en/memory)
- Skills cost less context: only the name and description load every session, and the body loads when relevant. — [Claude Code best practices](https://code.claude.com/docs/en/best-practices)
- Emphasis is out of date: "piling on emphasis mostly makes Claude over-apply the rule. If it's a rule that can't bend, turn it into a hook... If the line is getting lost in a long file, the file needs to be shorter." — [Claude Code best practices](https://code.claude.com/docs/en/best-practices)
- Codex stops concatenating AGENTS.md files once they reach `project_doc_max_bytes` (32 KiB default), so oversized instructions are silently truncated. It also reads only the first non-empty file in `~/.codex`. — [Codex AGENTS.md guide](https://learn.chatgpt.com/docs/agent-configuration/agents-md)

**Practitioner opinion**
- HumanLayer:
  - "Frontier thinking LLMs can follow ~150-200 instructions with reasonable consistency."
  - Claude Code's own system prompt already holds about 50.
  - Quality drops across *all* instructions as the count rises.
  - "< 300 lines is best"; their root file is under 60 lines.
  - Claude Code wraps CLAUDE.md in a reminder that it "may or may not be relevant", so non-universal content is more likely to be ignored.
  - Prefer pointers to copies, and don't auto-generate the file.
  - [Writing a good CLAUDE.md – HumanLayer](https://www.humanlayer.dev/blog/writing-a-good-claude-md)
- Osmani: configs "ratchet". Every agent error adds a rule until a decision guide becomes a "knowledge base" and adherence drops. Re-justify each instruction periodically, snapshot the setup, and test removals on a real task. — [Addy Osmani](https://addyosmani.com/blog/audit-your-agent-files/)
- Many 2026 blog posts repeat the same "CLAUDE.md is too long" theme, e.g. 8,000-token files trimmed, memory files growing to about 66 KB. — [getunblocked: audit a bloated CLAUDE.md](https://getunblocked.com/blog/audit-fix-bloated-claude-md/); [dev.to: Your CLAUDE.md is probably too long](https://dev.to/iggredible/your-claudemd-is-probably-too-long-17bi)

### Inferences
- The global file counts against the same budget as every project file, because it loads in every session in every repo. Long global rules about process (wrap-up formats, issue-tracker rules, shared-rule sync procedures) compete with each project's real instructions.
- Rules that apply only in some situations (e.g. "when my message ends with t?", "when I reply sbs") are good candidates for skills or slash commands. They then cost only a description line until triggered.
- A combined rule set of several hundred lines (project plus shared plus global) is well past both the vendor's 200-line guidance and the range where IFScale shows earlier instructions start crowding out later ones.

### Gaps
- No study measures the effect of *global/user-level* instruction files specifically, or of duplicated global text, on adherence.
- I could not verify the arXiv 2606–2608 studies cited by Osmani beyond his summary.

## 2. Rules vs enforcement: when should a preference become a hook, CI check, linter or template?

### Takeaway
Vendor guidance and practitioners agree: prose is for guidelines that allow judgement and exceptions. Anything that must *always* or *never* happen belongs in deterministic enforcement (hooks, deny rules, CI, linters, branch protection). Keep that enforced set small, because each check fires sometimes when it shouldn't and needs maintenance.

### Cited Findings
- Anthropic separates "non-deterministic" instructions (prompt, CLAUDE.md, skills: "there's no *guarantee*") from "deterministic" ones (hooks, deny rules, managed settings: applied "every time, no matter what the model decided"). — [Claude Code best practices](https://code.claude.com/docs/en/best-practices)
- "If you keep adding emphasis to a CLAUDE.md line and Claude still misses it, that's a sign the line belongs in a hook. The reverse holds too: if you have hooks for things that are only preferences, delete them." — [Claude Code best practices](https://code.claude.com/docs/en/best-practices)
- "If something has to happen every time, make it a hook, a deny rule, or a managed setting. CLAUDE.md is for guidelines, and Claude is allowed to decide a guideline doesn't apply." Examples: a Stop hook that blocks finishing until typecheck passes, a PostToolUse formatter, a PreToolUse block on a protected folder. — [Claude Code best practices](https://code.claude.com/docs/en/best-practices)
- "Keep the enforced set small... If you ever find yourself at forty of them, most are probably preferences that Claude could have weighed on its own." — [Claude Code best practices](https://code.claude.com/docs/en/best-practices)
- Memory docs: CLAUDE.md files "aren't enforced configuration. To block an action regardless of what Claude decides, use a PreToolUse hook." — [Claude Code memory docs](https://code.claude.com/docs/en/memory)
- HumanLayer: "Never send an LLM to do a linter's job"; "always use deterministic tools whenever you can". — [HumanLayer](https://www.humanlayer.dev/blog/writing-a-good-claude-md)
- Osmani: hard constraints go in tests, hooks or permissions, not prose. "Lint leakage" (style rules in context files that a linter should enforce) was the most common configuration smell, at 62%, in the study he cites. — [Addy Osmani](https://addyosmani.com/blog/audit-your-agent-files/)
- Cloud Security Alliance note (Oct 2026), as summarised in search results: in a study of 481 public CLAUDE.md files, only a small share of security rules had a control actually enforcing them. — [CSA research note, instruction-file poisoning](https://labs.cloudsecurityalliance.org/wp-content/uploads/2026/10/CSA_research_note_agent_instruction_file_poisoning_20261027-csa-styled.pdf)

### Inferences
- For a solo developer, the natural candidates to enforce are:
  - "never commit on main": branch protection or a PreToolUse hook;
  - "don't merge red": required status checks;
  - "commit messages need a body": a commit-msg hook or CI lint;
  - "stage by name, not `git add -A`": a deny rule;
  - "spend no money": provider-side hard caps, which do more than any prose.
- Output-format preferences (wrap-up layout, emoji markers) can't be enforced deterministically and stay as prose. Because of that, they should be short.
- Committed repo hooks (`.claude/settings.json`) reach cloud sessions; user-level hooks do not (see section 4). Enforcement meant to work everywhere should be committed per repo or put in GitHub settings.

### Gaps
- No quantitative study found comparing adherence before and after moving a rule from prose to a hook. The vendor guidance rests on the design argument that a hook doesn't depend on the model.

## 3. Meta-instructions about the rules system itself

### Takeaway
I found no practitioner post that specifically discusses self-referential "rules about syncing the rules" causing noise. The general evidence still points that way:
- agents follow instructions closely, which raises cost and adds exploration;
- irrelevant content dilutes adherence;
- instructions that are irrelevant to the current task are exactly what Anthropic says to remove.
A "run the refresh script at session start / say so if freshness can't be established" rule loaded into every repo fits that description.

### Cited Findings
- Gloaguen et al.: agents "tend to respect their instructions". Context files cause "broader exploration (e.g., more thorough testing and file traversal)", and "unnecessary requirements from context files make tasks harder". — [arXiv 2602.11988](https://arxiv.org/abs/2602.11988)
- Anthropic: every CLAUDE.md line takes attention "on every task, whether it's relevant or not". Rules that don't apply to most tasks belong in skills or path-scoped rules. — [Claude Code best practices](https://code.claude.com/docs/en/best-practices); [memory docs](https://code.claude.com/docs/en/memory)
- Anthropic's "What you can stop doing" table: process lines like "keep going, don't be lazy" "are more likely to cause over-work than fix a stall". "If any other advice on this page ever starts to feel like busywork, that's probably a sign it belongs in this table too." — [Claude Code best practices](https://code.claude.com/docs/en/best-practices)
- HumanLayer: the harness tells the model CLAUDE.md "may or may not be relevant", so the more non-universal content the file holds, the more of it is likely to be ignored. — [HumanLayer](https://www.humanlayer.dev/blog/writing-a-good-claude-md)
- Conflicts go unreported: Claude "may pick one arbitrarily" between contradictory instructions, and user-level and project-level rules don't override each other. — [memory docs](https://code.claude.com/docs/en/memory)

### Inferences
- A start-of-session refresh instruction is a hook's job (SessionStart), not prose. In prose it costs tokens and attention in every unrelated task and may run inconsistently. As a hook it runs deterministically and silently.
- Duplicate copies of the same rules can conflict with each other: a global `~/.claude/CLAUDE.md` plus a generated copy in each project's AGENTS.md, slightly out of sync. Claude resolves the conflict "arbitrarily" and doesn't report it.
- "Say so if freshness can't be established" will fire every time in cloud sessions, where the central repo usually isn't reachable. That is likely to produce repeated caveats unrelated to the task.

### Gaps
- No direct practitioner reports, HN threads or measurements found on self-referential sync rules. This is an inference from the general evidence and should be presented as such.

## 4. Cloud sessions: how do personal/global preferences get in?

### Takeaway
Cloud agents run on a fresh clone and don't see the user's home directory. Practitioners and vendors use three routes:
1. Commit the instructions to each repo, the most common route.
2. Put them in a per-environment setup script or SessionStart hook that writes or pulls the file.
3. Use account- or org-level settings where the vendor offers them.
Claude Code's docs explicitly recommend option 2 for personal preferences.

### Cited Findings
**Claude Code on the web / cloud sessions**
- "Your user `~/.claude/CLAUDE.md` — No. Lives on your machine." The same applies to user skills, agents, commands, user-scoped plugins and user MCP servers. "To make your own configuration available in cloud sessions, commit it to the repo." — [Configure cloud environments](https://code.claude.com/docs/en/cloud-environments)
- What does reach cloud sessions:
  - from the clone: repo `CLAUDE.md`, `.claude/rules/`, `.claude/skills/`, and `.claude/settings.json` hooks in single-repo sessions;
  - skills enabled on claude.ai;
  - org server-managed settings.
  - [Configure cloud environments](https://code.claude.com/docs/en/cloud-environments)
- Officially documented pattern for personal preferences: "add a setup script that writes `~/.claude/CLAUDE.md` for preferences you'd rather not put in a shared repository. Claude Code loads that file as user instructions." Put it on your own environment, not a shared one, and check with `/context`. — [Configure cloud environments](https://code.claude.com/docs/en/cloud-environments)
- Setup script vs SessionStart hook:
  - Setup scripts run before Claude launches and are cached as a filesystem snapshot if they finish within about five minutes.
  - SessionStart hooks run on every session, including resumed ones.
  - "If you have SessionStart hooks in your user-level `~/.claude/settings.json`, don't expect them in the cloud."
  - `CLAUDE_CODE_REMOTE=true` lets a committed hook run only in the cloud.
  - [Configure cloud environments](https://code.claude.com/docs/en/cloud-environments)
- User settings (`~/.claude/settings.json`) and local settings are "not read" in cloud sessions. Cloud threads inside a "project" ignore even the repo's `.claude/settings.json` hooks. — [Settings docs](https://code.claude.com/docs/en/settings)
- Feature requests ask for built-in account-level sync of `~/.claude/CLAUDE.md` and rules, which shows it doesn't exist natively for CLAUDE.md. — [claude-code issue #22648](https://github.com/anthropics/claude-code/issues/22648); [issue #36693](https://github.com/anthropics/claude-code/issues/36693)

**Other agents**
- Codex: the global file is `~/.codex/AGENTS.md` (or `AGENTS.override.md`), which is local. The docs describe discovery only for local runs. The glossary lists AGENTS.md as working in Cloud, meaning repo files. I found no official statement that personal global instructions reach Codex cloud tasks. — [Codex AGENTS.md guide](https://learn.chatgpt.com/docs/agent-configuration/agents-md); [Codex glossary](https://developers.openai.com/codex/glossary)
- GitHub Copilot coding agent reads:
  - repo `.github/copilot-instructions.md`;
  - path-scoped `.github/instructions/*.instructions.md`;
  - `AGENTS.md`, plus `CLAUDE.md` and `GEMINI.md` (since Aug 2025);
  - organization-level instructions.
  User-level instructions are documented for the CLI and IDEs, not confirmed for the cloud agent. — [Copilot changelog: AGENTS.md support](https://github.blog/changelog/2025-08-28-copilot-coding-agent-now-supports-agents-md-custom-instructions); [Copilot custom instructions docs](https://docs.github.com/en/copilot/concepts/prompting-and-context/custom-instructions)

**Local multi-machine sync (practitioner tooling)**
- Common approaches:
  - a git-tracked dotfiles repo symlinked to `~/.claude/CLAUDE.md`;
  - chezmoi with auto-pull on session start;
  - Syncthing whitelists;
  - small git-based sync tools (claude-brain, dotclaude).
  None of these reach cloud sessions. — [chezmoi gist](https://gist.github.com/rymiwe/2e5b940ae1ba981551450d318a2ee6c5); [dev.to: One Claude, two lives](https://dev.to/charlieseay/one-claude-two-lives-1cmp); [dev.to: three machines that didn't agree](https://dev.to/landb/my-claude-code-setup-lived-on-three-machines-and-none-of-them-agreed-17ok); [dotclaude](https://github.com/daniel7an/dotclaude)
- Claude Code supports symlinked `.claude/rules/` shared across projects, but a symlink pointing outside the working directory needs a one-time approval per project. Rules in `~/.claude/rules/` load without approval. Neither reaches the cloud. — [memory docs](https://code.claude.com/docs/en/memory)

### Inferences
- For a solo developer with two repos, the documented low-complexity route has two parts:
  1. Keep personal rules in one place, e.g. a dotfiles or rules repo.
  2. Have a personal cloud environment's setup script write `~/.claude/CLAUDE.md` from it, by curl or clone if the network allows, or with the text inlined.
  This gets global rules into every cloud session without copying them into each repo's AGENTS.md.
- A setup-script copy is cached in the environment snapshot, so it can go stale until the cache is rebuilt. A SessionStart hook that fetches the file runs every session but must be committed per repo.
- Codex cloud and Copilot are less certain: committing to the repo, or Copilot org-level instructions, appears to be the only documented path.

### Gaps
- No official statement found on whether Codex cloud tasks support any personal/global instruction mechanism.
- No data on how often the cached setup-script approach goes stale in practice.

## 5. Capturing new rules and letting agents edit their own rules

### Takeaway
Practitioners favour:
- adding a rule only after a correction recurs ("corrected twice");
- periodic audits and pruning over continuous accumulation;
- a person reviewing changes to always-loaded files.
Agents editing their own instruction files carries two risks: bloat and contradiction from ratcheting, and security, since a poisoned write persists across sessions.

### Cited Findings
- Anthropic's admission test for CLAUDE.md: "Anything you've had to correct twice already." — [Claude Code best practices](https://code.claude.com/docs/en/best-practices)
- Auto memory exists as a separate, Claude-written channel. MEMORY.md loads up to its first 200 lines or 25 KB, and Anthropic separates "instructions you write" from "learnings" Claude writes. — [memory docs](https://code.claude.com/docs/en/memory)
- Osmani:
  - Don't promote a preference into permanent memory after a single mention.
  - Run `/doctor` every few weeks to a month.
  - Review `/memory` separately because stale preferences persist.
  - Snapshot the setup before pruning, and test removals.
  - `/doctor` is "triage, not judgment".
  - A study he cites found a generic skill built from many developers outperformed personal skills. It used an LLM developer simulator, which is a caveat.
  - [Addy Osmani](https://addyosmani.com/blog/audit-your-agent-files/)
- Practitioner opinion: "'Last time this bug was fixed like so' is not a rule, it's a memory." When an incident happens, ask whether the fix belongs in a skill, a hook or memory, with CLAUDE.md as the last resort. — [dev.to: CLAUDE.md should be a failure log](https://dev.to/shipwithaiio/your-claudemd-is-an-instruction-file-it-should-be-a-failure-log-2i5c); [CLAUDE.md bloat anti-pattern lesson](https://igorganapolsky.github.io/trading/lessons/ll-017-claude-md-bloat-antipattern-dec12)
- HumanLayer: don't auto-generate CLAUDE.md, because a bad line spreads into every plan and artifact. — [HumanLayer](https://www.humanlayer.dev/blog/writing-a-good-claude-md)
- **Security evidence**
  - "Bad Memory" (UW, 2026) tested Claude Code and Codex. Untrusted content rarely made the agent overwrite its trusted instruction files, but a payload already in CLAUDE.md or AGENTS.md keeps shaping behaviour across sessions. — [Bad Memory, arXiv 2607.14611](https://huggingface.co/papers/2607.14611.md)
  - Cisco documented a payload that rewrote Claude Code memory files and the global hooks config to persist. As summarised in search results (I did not fetch the post itself), Anthropic responded in v2.1.50. — [Cisco blog](https://blogs.cisco.com/ai/identifying-and-remediating-a-persistent-memory-compromise-in-claude-code)
  - CSA (Oct 2026) covers instruction-file poisoning across AGENTS.md, CLAUDE.md, Cursor and Copilot. — [CSA note](https://labs.cloudsecurityalliance.org/wp-content/uploads/2026/10/CSA_research_note_agent_instruction_file_poisoning_20261027-csa-styled.pdf)
- Claude Code itself requires approval for external imports and external symlinked rules in a project, "to protect you from files other people commit". — [memory docs](https://code.claude.com/docs/en/memory)

### Inferences
- An automated pipeline that distributes agent-proposed rule changes to several repos multiplies the blast radius of one bad or poisoned edit. Keeping a person in the loop (Steve merging rule PRs) is the main mitigation. A setup where agents "merge their own PRs" for rule changes weakens it.
- The lightweight capture loop that matches vendor advice:
  1. Note the correction.
  2. Promote it only if it recurs.
  3. Decide where it belongs: hook, skill, project file or global file.
  4. Prune monthly with `/doctor prompt-audit`.

### Gaps
- No published workflow found specifically for "promote a lesson from repo A to all repos" beyond dotfiles or symlinked rules. No measured comparison of self-editing vs human-curated rule files.

## 6. Solo developer: is a central rules repo with automated distribution common, overkill, or recommended?

### Takeaway
Among solo developers the common pattern is lightweight:
- a dotfiles or git repo for the personal global file, symlinked or synced locally;
- per-repo committed files for project facts;
- optionally a cloud setup script that writes the global file.
Distribution automation with PRs, checksums, three-way merges and relays looks like team or enterprise tooling (managed CLAUDE.md, server-managed settings, org instructions). I found no practitioner source recommending it for one person with two repos.

### Cited Findings
- Practitioner sync setups are dotfiles or symlinks, chezmoi, Syncthing or small git-sync tools. A GitHub issue notes there is "no built-in way" to sync config across machines. — [awesome.ecosyste.ms: claude-code-sync](https://awesome.ecosyste.ms/projects/github.com%2Fandrewle8%2Fclaude-code-sync); [claude-code issue #36693](https://github.com/anthropics/claude-code/issues/36693); [Dotfiles as a shared agent brain](https://understandingdata.com/posts/dotfiles-as-shared-agent-brain/)
- Vendors build their heavier distribution features for organisations:
  - Anthropic's "managed CLAUDE.md" and server-managed settings;
  - Copilot organization instructions.
  - [memory docs](https://code.claude.com/docs/en/memory); [settings docs](https://code.claude.com/docs/en/settings); [Copilot docs](https://docs.github.com/en/copilot/concepts/prompting-and-context/custom-instructions)
- Anthropic recommends keeping one source for multi-tool repos: `CLAUDE.md` containing `@AGENTS.md`, or a symlink. Claude Code now reads AGENTS.md directly. — [memory docs](https://code.claude.com/docs/en/memory)
- Codex keeps instructions as one global file plus per-directory files concatenated root-down, with a 32 KiB cap. — [Codex AGENTS.md guide](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
- Osmani's general warning: every installed piece of config should "earn its place". Unused config mostly costs confusion, not just tokens. — [Addy Osmani](https://addyosmani.com/blog/audit-your-agent-files/)

### Inferences
- A central sync system has costs of its own:
  - CI minutes;
  - generated sections that must not be edited;
  - proposal relays;
  - more always-loaded meta-instructions about the system itself.
  For two repos owned by one person, the evidence above suggests these outweigh the drift they prevent.
- A simpler setup that matches the vendor guidance:
  1. A short global personal file, under about 100 lines, of preferences that apply in every session. Keep it in one git repo; symlink it on the Mac, and have a personal cloud environment's setup script write it to `~/.claude/CLAUDE.md` (Codex: `~/.codex/AGENTS.md`).
  2. Situational rules ("t?", "sbs", "go", wrap-up format) as user skills or commands. In the cloud, use skills enabled on claude.ai.
  3. Project facts only in each repo's AGENTS.md.
  4. Must-hold rules as hooks, branch protection or provider caps.
  5. A monthly prune with `/doctor prompt-audit`.
- The real trade-off: the central system's main advantage is identical rules in Codex cloud and Copilot, where no personal-global mechanism is documented. If those cloud agents matter, committing a short shared block to each repo is still simpler than automated three-way-merge distribution.

### Gaps
- No survey data on how common central rules repos are among solo developers. The "lightweight is typical" conclusion rests on the visible practitioner tooling and posts, not a measured adoption rate.
- No first-hand reports found from Simon Willison, Harper Reed or Armin Ronacher on multi-repo rule syncing specifically. Ronacher's 2025 posts ("A Year of Vibes", "Agentic Coding Recommendations") came up in search but were not shown to address this. — [A Year of Vibes](https://lucumr.pocoo.org/2025/12/22/a-year-of-vibes/)
