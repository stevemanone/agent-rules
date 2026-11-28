# Community tools and repo patterns for syncing AI agent rules across repos and machines

Scope: tools and patterns that keep CLAUDE.md, AGENTS.md, Cursor rules, Copilot instructions and Codex instructions in step across many repositories and machines, with a focus on 2025-2026, and on whether each reaches cloud agent sessions (which clone only the repo).

Research limits: about 17 tool calls. Star counts come from GitHub pages fetched on 28 Nov 2026. Reddit and Hacker News threads did not come up in search (results were dominated by blogs, dev.to and docs), so community sentiment below comes from blogs and READMEs. coding-with-ai.dev (a post comparing three ways to sync Claude Code, Codex and Cursor memory) could not be fetched because this session's network does not allow that host.

## 1. Rule-generator / sync CLIs (one source, many per-tool files)

### Takeaway
The two dominant open-source generators are **Ruler** (~3.0k stars) and **rulesync** by dyoshikawa (~1.7k stars). Both keep a source directory inside each repo and generate per-tool files. Both work one way (source to outputs). rulesync adds an `import` command, which lets you start from existing tool files, but neither offers real two-way sync. They solve "many tools, one repo". On their own they do not solve "many repos": each repo still needs its own copy of the source, or a global config that cloud sessions cannot see.

### Cited Findings
**Ruler (intellectronica/ruler, npm `@intellectronica/ruler`, MIT)**
- Source is a `.ruler/` directory with Markdown rule files, a `ruler.toml` config, and optional `skills/` and `agents/` folders. The rule files are concatenated in a set order, and a root `AGENTS.md` takes precedence. — [GitHub: intellectronica/ruler](https://github.com/intellectronica/ruler)
- Targets about 30 agents, including Claude Code (`CLAUDE.md`), Copilot, Codex CLI, Cursor, Windsurf, Aider, Gemini CLI and Kiro. It also writes MCP config (`[mcp_servers.<name>]` in `ruler.toml`, with per-agent overrides). — [ruler README](https://github.com/intellectronica/ruler)
- Commands: `ruler init` and `ruler apply` (options `--agents`, `--dry-run`, `--verbose`), and `ruler revert`, which restores from `.bak` backups. — [ruler README](https://github.com/intellectronica/ruler)
- One-way only. Manual edits to generated files are overwritten. The README says generated files should either be left out of git or committed as a deliberate choice. — [ruler README](https://github.com/intellectronica/ruler)
- Gitignore handling is on by default: generated files go into a managed block between Ruler markers. `--gitignore-local` writes them to `.git/info/exclude` instead. — [ruler README](https://github.com/intellectronica/ruler)
- Global mode: `ruler init --global` creates `~/.config/ruler` (or `$XDG_CONFIG_HOME/ruler`), which is used when no local `.ruler/` exists. `--local-only` skips it. — [ruler README](https://github.com/intellectronica/ruler)
- Nested `.ruler/` directories per subdirectory, for monorepos (`--nested`), are labelled experimental. — [ruler README](https://github.com/intellectronica/ruler)
- How it is run: the README has a GitHub Actions example that runs `ruler apply` and fails if the generated files differ from the commit (a drift check), plus an npm-script example for running it before commit. — [ruler README](https://github.com/intellectronica/ruler)
- Adoption: about 3.0k stars, 174 forks and 1,080 commits. Labelled a "Beta Research Preview". No release version was visible on the fetched page. — [GitHub: intellectronica/ruler](https://github.com/intellectronica/ruler)

**rulesync (dyoshikawa/rulesync)**
- Node CLI ("A Utility CLI for AI Coding Agents"). Source of truth is `.rulesync/`, created by `rulesync init`. It covers rules, commands, MCP servers, ignore files, subagents and skills. — [GitHub: dyoshikawa/rulesync](https://github.com/dyoshikawa/rulesync)
- `--targets` picks tools (`"*"` for all), out of dozens, including Claude Code, Cursor, Copilot, Codex CLI, Kiro and Cline. — [rulesync README](https://github.com/dyoshikawa/rulesync)
- `rulesync import` pulls existing CLAUDE.md or .cursorrules files into `.rulesync/`, and `rulesync convert` converts between tools without writing `.rulesync/`. The README does not call this "two-way". It is better described as bootstrapping or migration. — [rulesync README](https://github.com/dyoshikawa/rulesync)
- `--global` targets home-directory locations such as `~/.gemini/` and `~/.kiro/`. — [rulesync README](https://github.com/dyoshikawa/rulesync)
- `rulesync fetch <owner/repo>` installs skills from a GitHub repo. It is the only remote-source feature documented. Arbitrary remote rule sources were not confirmed. — [rulesync README](https://github.com/dyoshikawa/rulesync)
- Install: npm global, a Homebrew tap, or a single binary. — [rulesync README](https://github.com/dyoshikawa/rulesync)
- Adoption: about 1.7k stars, 176 forks and about 9,076 commits, with dated notes into late 2026 (actively maintained). It is deprecating its `ignore` feature in favour of `permissions`. — [GitHub: dyoshikawa/rulesync](https://github.com/dyoshikawa/rulesync)

**Name collision: "RuleSync" (rulesync.dev, npm `rulesync-cli`), a separate hosted product**
- A beta SaaS with a web dashboard plus CLI. You write shared files (CLAUDE.md, .cursorrules, settings.json) in the dashboard, then run `npx rulesync-cli login` and `npx rulesync-cli pull`, which can also go in `postinstall` or in CI with an API key secret. `rulesync check` verifies without writing. Conflicting files are composed in a set order, with later content taking precedence. — [rulesync.dev](https://www.rulesync.dev/)
- Free during beta. Paid team plans are "planned", with no prices given. No company is named. Self-reported figures: "200+ repos connected". — [rulesync.dev](https://www.rulesync.dev/)
- The page does not mention dyoshikawa/rulesync. They appear unrelated. — [rulesync.dev](https://www.rulesync.dev/)

**Smaller tools**
- **trick77/agents-md-sync** builds each repo's `AGENTS.md` from a central template repo of Markdown fragments, grouped by profile (such as `spring-boot-maven` or `angular`) plus `common/`. For each `<!-- include: NAME.md -->` marker, the repo's own `.agents/NAME.md` is placed above the central fragment. It writes only `AGENTS.md`, and leaves git operations to CI. Its example GitHub Actions workflow commits and pushes directly rather than opening a PR. `--check` exits 1 on drift. Adoption is low: 3 stars and 158 commits. — [GitHub: trick77/agents-md-sync](https://github.com/trick77/agents-md-sync)
- **ai-rules-sync** syncs rules into projects through symlinks and supports several agents. It was mentioned only in a search summary and not verified. — [search summary citing dev.to guide](https://dev.to/pederaa/how-to-sync-cursor-rules-claudemd-and-agentsmd-across-projects-without-config-drift-23f8)

### Inferences
- These generators are mostly run by hand (`apply`) and guarded by a CI diff check. Pre-commit and postinstall hooks are suggested, but there is no evidence they are the norm.
- Because Ruler and rulesync generate files into the repo, they reach cloud sessions only when the generated outputs (or at least `CLAUDE.md` / `AGENTS.md`) are committed. Ruler's default of gitignoring outputs means a cloud clone would not see them, unless the session's setup runs `ruler apply`, which needs network access to npm.
- Their "global" modes write to the home directory, so they do not reach cloud sessions.

### Gaps
- No download counts (npm weekly downloads) were gathered for either tool.
- Latest release versions and dates for Ruler and rulesync were not visible on the fetched pages.

## 2. Distribution patterns across many repos and machines

### Takeaway
Six families are in use: (a) a central repo pushing copies into project repos through CI or PRs; (b) git submodules or subtrees; (c) symlinks or `@`-imports pointing at a shared checkout; (d) dotfile managers (chezmoi and similar) for `~/.claude`; (e) packages, plugins and marketplaces; (f) MCP servers that serve rules at runtime. Platform-native org-level options also exist: Copilot organization instructions, and Claude server-managed settings. Only patterns that put files into the repo's own tree (committed copies, or submodules that are actually checked out), or that the platform delivers server-side, reliably reach cloud sessions.

### Cited Findings
**Overview / taxonomy**
- AgentPatterns.ai lists five distribution mechanisms with trade-offs:
  - symlinks from a shared checkout (versioned by git ref; suits small teams on one machine);
  - `@`-imports (no versioning; tool-specific);
  - "canonicalize then fan out", where pre-commit or CI generates tool files from one source (called the most robust cross-tool option);
  - npm or pip packages (semver);
  - plugin systems such as Claude Code plugins and Copilot extensions (platform-managed versioning; single vendor).
  It recommends centralizing uniform standards (style, commit format, security rules, shared skills) and keeping architecture, build commands and domain knowledge local. — [AgentPatterns.ai: Central repo for shared agent standards](https://agentpatterns.ai/workflows/central-repo-shared-agent-standards/)
- The same source warns against monolithic instruction files, copy-paste distribution, unversioned rollouts and "centralizing everything". It says the pattern backfires for single-repo teams, fast-changing experiments and contested conventions. — [AgentPatterns.ai](https://agentpatterns.ai/workflows/central-repo-shared-agent-standards/)

**Git submodule (Qred bank case study)**
- Qred keeps a central `ai-development-instructions` repo (org principles plus JS, Java and Python guidance), added to every repo as a git submodule. Each repo's `agents.md` is a manifest that pulls in the central files plus `agents-repo-specific.md`, and `claude.md` contains only `@agents.md`. — [dev.to: How Qred Bank uses AGENTS.md at scale](https://dev.to/qred-bank/how-qred-bank-to-use-agentsmd-on-scale-g54)
- Updates spread because `agents.md` tells the agent to run `git submodule update --remote --merge` at the start of each session. New repos come from blueprints that already include the submodule. — [Qred dev.to](https://dev.to/qred-bank/how-qred-bank-to-use-agentsmd-on-scale-g54)
- Problems they hit:
  - Copilot's central-instruction limit of 1,000 characters (later 4,000);
  - teams that never added instruction files when asked to copy them;
  - a script to deploy files across repos ran into many edge cases.
  The article does not discuss cloud agents. — [Qred dev.to](https://dev.to/qred-bank/how-qred-bank-to-use-agentsmd-on-scale-g54)

**Symlinks and imports**
- Claude Code's `.claude/rules/` directory supports symlinks, so a shared rule set can be linked into several projects. `@path` imports in CLAUDE.md can point into a central repo. (This is a blog summary of the Anthropic docs and was not checked against the docs directly.) — [hjarni.com: CLAUDE.md for multiple projects](https://hjarni.com/blog/claude-md-for-multiple-projects); [learnAIDoc: @ imports](https://weihaoqu.github.io/learnAIDoc/wiki/claude-code-import-syntax/)
- The common way to give Claude Code an AGENTS.md is `ln -s AGENTS.md CLAUDE.md` or a CLAUDE.md containing `@AGENTS.md`. Claude Code reads CLAUDE.md, not AGENTS.md. — [yurukusa gist on Claude Code and AGENTS.md (#6235 cluster)](https://gist.github.com/yurukusa/d36197848911f025add142abefcde685)
- One multi-repo write-up keeps a shared `claude/` directory of "satellite" files that every repo references. When asked to "remember" something globally, the agent commits the change to it through a PR. — [dev.to: managing Claude Code context across 20+ repos](https://dev.to/tallgray1/how-i-manage-claude-code-context-across-20-repositories-5b16) (from the search summary; not fetched in full)

**Dotfile managers (machines, not repos)**
- chezmoi is used to manage `~/.claude/CLAUDE.md` and `~/.claude/rules/` at their real paths (for example, the source `home/dot_claude/CLAUDE.md`). One gist adds an auto-backup hook that runs `chezmoi re-add` when Claude edits those files. — [gist: rymiwe chezmoi + Claude](https://gist.github.com/rymiwe/2e5b940ae1ba981551450d318a2ee6c5); [dev.to: one skills brain for Codex, Claude, Cursor and Copilot with chezmoi](https://dev.to/dotwee/one-skills-brain-for-codex-claude-cursor-and-copilot-with-chezmoi-2p3k); [getleo.ai: cross-machine Claude memory with chezmoi](https://www.getleo.ai/blog/unified-cross-machine-claude-memory-using-chezmoi)
- Caveat: Claude Code itself rewrites `~/.claude/settings.json` (for example on plugin install), which causes drift unless it is re-added. — [search summary of claude-code dotfiles repos](https://github.com/elizabethfuentes12/claude-code-dotfiles)
- Claude Code's docs warn that if `~/.claude/settings.json` is generated by another tool or linked to a read-only copy, choices saved from inside Claude Code (such as `/model`) are lost in the next session. — [Claude Code docs: Settings](https://code.claude.com/docs/en/settings)
- Purpose-built cross-machine sync tools:
  - jotura syncs CLAUDE.md, AGENTS.md and skills both ways, with a `--prefer` flag for conflicts;
  - claude-memsync uses a custom git merge driver that unions MEMORY.md entries and covers `~/.claude/CLAUDE.md`.
  — [Jotura guide](https://jotura.io/guides/sync-claude-md-between-machines/); [Lhotka: Syncing Claude memory across workstations](https://blog.lhotka.net/2026/05/08/Claude-Memory-Sync)
- Claude Code never syncs CLAUDE.md, rules or personal skills across machines by itself. — [search summary citing Jotura](https://jotura.io/guides/sync-claude-md-between-machines/)

**Packages / plugins / marketplaces**
- Claude Code plugins and marketplaces can carry skills, agents and commands. In Anthropic-hosted cloud sessions, marketplaces declared in a repo's `.claude/settings.json` (`extraKnownMarketplaces`) are not added, and plugins enabled only in user settings do not load. Skills enabled on the claude.ai account do load in cloud sessions automatically. — [Claude Code docs: Cloud environments, "What carries over from your setup"](https://code.claude.com/docs/en/cloud-environments)
- Locally, `extraKnownMarketplaces` in a committed `.claude/settings.json` takes effect only after each teammate trusts the folder. — [Claude Code docs: Settings](https://code.claude.com/docs/en/settings)

**MCP servers serving rules at runtime**
- Several small open-source MCP servers serve rules from one GitHub repo or folder on demand:
  - Agent Rules MCP ("keep all coding rules in one GitHub repository");
  - Coding Standards MCP (manasvi-turing, Python);
  - instruction-mcp (Markdown files to MCP tools through YAML);
  - MarkdownLM (also checks code against rules and logs decisions).
  Maturity was not verified. — [LobeHub: 4regab agent-rules-mcp](https://lobehub.com/ru/mcp/4regab-agent-rules-mcp); [LobeHub: coding-standards-mcp](https://lobehub.com/nl/mcp/manasvi-turing-coding-standards-mcp); [Turing blog: Solving AI coding chaos with MCP](https://www.turing.com/blog/solving-ai-coding-chaos-with-mcp)
- Unblocked warns that per-developer MCP setups bring duplicated secrets on laptops and no audit trail, and suggests a central MCP gateway or registry. — [Unblocked: centralize context for coding agents](https://getunblocked.com/blog/centralize-context-for-coding-agents/)
- In Claude cloud sessions, MCP servers added at user or local scope do not carry over. Only a committed `.mcp.json` (single-repo sessions) or claude.ai connectors do. — [Claude Code docs: Cloud environments](https://code.claude.com/docs/en/cloud-environments)

**Org-level, platform-native**
- GitHub Copilot organization custom instructions became generally available on 2 Apr 2026 for Copilot Business and Enterprise. They are set in org settings, not in a file, and apply to Copilot Chat on github.com, code review and the cloud agent, but not to local IDE sessions. They have the lowest precedence, below path instructions, `.github/copilot-instructions.md` and AGENTS.md. — [GitHub changelog 2026-04-02](https://github.blog/changelog/2026-04-02-copilot-organization-custom-instructions-are-generally-available/); [GitHub docs: custom instructions](https://docs.github.com/en/copilot/concepts/prompting-and-context/custom-instructions)
- Copilot coding agent supports AGENTS.md (changelog of 23 Jun 2026) and also reads CLAUDE.md and GEMINI.md. Org-level custom agents live in the org's `.github-private` repo (`agents/NAME.md`). — [GitHub changelog 2026-06-23](https://github.blog/changelog/2026-06-23-copilot-coding-agent-now-supports-agents-md-custom-instructions/); [Copilot customization cheat sheet](https://docs.github.com/en/copilot/reference/customization-cheat-sheet)
- Claude Code server-managed settings (from the claude.ai admin console) reach cloud sessions. Device MDM or `managed-settings.json` does not. — [Claude Code docs: Settings, "Settings in cloud sessions"](https://code.claude.com/docs/en/settings)

### Inferences
- The "central repo, then CI opens PRs into each project" pattern is mostly built by hand. agents-md-sync is the only packaged tool found, and it pushes directly rather than opening PRs. No widely adopted GitHub Action that opens rules-sync PRs across repos turned up (repo-file-sync style actions exist in general but were not researched here).
- Submodules reach a cloud session only if the session's clone initializes them and its network allows fetching the submodule repo. Qred's "run `git submodule update` at session start" depends on the agent obeying and on network access. Not verified for Claude cloud sessions.
- Symlinks to a path outside the repo (such as `~/agent-rules`) break in cloud sessions. Symlinks inside the repo (CLAUDE.md to AGENTS.md) work.

### Gaps
- No adoption figures for chezmoi-for-Claude setups, MCP rule servers or ai-rules-sync.
- Whether Claude cloud sessions initialize git submodules by default was not checked.

## 3. Global vs project split, and getting personal preferences into cloud sessions

### Takeaway
Most people keep personal, cross-project preferences in `~/.claude/CLAUDE.md` (synced across machines with dotfiles) and project facts in the repo. Anthropic's docs confirm that the user `~/.claude/CLAUDE.md`, user skills and agents, user-only plugins, user MCP servers and user `settings.json` do **not** reach cloud sessions. The official workaround is a cloud-environment **setup script** that writes `~/.claude/CLAUDE.md`. Community dotfiles repos do the same with SessionStart hooks or bootstrap scripts that clone a dotfiles repo.

### Cited Findings
- Anthropic's carry-over table:
  - Available: the repo's `CLAUDE.md`, `.claude/rules/`, `.claude/skills|agents|commands/` and (in single-repo sessions) `.claude/settings.json` hooks and `.mcp.json`.
  - Not available: the user's `~/.claude/CLAUDE.md` ("Lives on your machine, not in the repo"), user skills, agents and commands, user-only plugins, and user or local-scope MCP servers.
  — [Claude Code docs: Cloud environments](https://code.claude.com/docs/en/cloud-environments)
- Official workaround, quoted: "In an Anthropic-hosted environment, add a setup script that writes `~/.claude/CLAUDE.md` for preferences you'd rather not put in a shared repository." The docs advise putting it on a personal environment, not a shared one, and checking with `/context` that `/root/.claude/CLAUDE.md` appears under Memory files. — [Claude Code docs: Cloud environments, "Add personal preferences without committing to the repo"](https://code.claude.com/docs/en/cloud-environments)
- User `~/.claude/settings.json` and `.claude/settings.local.json` are not read in cloud sessions. Server-managed org settings are. In multi-repo sessions, only `enabledPlugins` and `extraKnownMarketplaces` are read from each repo's settings. — [Claude Code docs: Settings](https://code.claude.com/docs/en/settings)
- Skills enabled on claude.ai load in cloud sessions automatically, which is one vendor-side channel for personal content that does reach the cloud. — [Claude Code docs: Cloud environments](https://code.claude.com/docs/en/cloud-environments)
- Community bootstraps:
  - y-marui/dotfiles PR #140 adds a "Claude Code cloud session bootstrap" that links `~/.claude/CLAUDE.md`, registers a SessionStart hook, and pulls the dotfiles repo at session start;
  - it-all-playpark/dotfiles issue #513 manages cloud-session setup and settings from dotfiles.
  — [y-marui/dotfiles PR #140](https://github.com/y-marui/dotfiles/pull/140); [it-all-playpark/dotfiles #513](https://github.com/it-all-playpark/dotfiles/issues/513)
- Hooks can check `CLAUDE_CODE_REMOTE` to run only in cloud sessions, which several repos use for web-only, idempotent setup. — [search summary of PRs, e.g. PublicDataWorks/verdad #77](https://github.com/PublicDataWorks/verdad/pull/77)
- A blog post warns that SessionStart hooks in user-level `~/.claude/settings.json` do not reach the cloud. Only repo-level `.claude/settings.json` hooks do. — [MemoryLake: Claude Code cloud sessions, what stays on your laptop](https://www.memorylake.ai/en/blogs/claude-code-cloud-sessions-local-setup)
- Advice on what goes where: centralize style, commit and security rules. Keep architecture, build commands and domain knowledge per repo. — [AgentPatterns.ai](https://agentpatterns.ai/workflows/central-repo-shared-agent-standards/); [dev.to: CLAUDE.md global vs project](https://dev.to/0xmariowu/claudemd-global-vs-project-what-goes-where-3hnk)
- Copilot is the mirror image: org instructions reach only cloud and github.com sessions, not local ones. — [GitHub docs: custom instructions](https://docs.github.com/en/copilot/concepts/prompting-and-context/custom-instructions)

### Inferences
- Personal rules reach cloud agents in three ways: (1) copy them into each repo (committed, often inside generated or marked sections); (2) have the environment setup script write `~/.claude/CLAUDE.md`, either inline or by fetching from a repo (setup scripts are capped at about 100 lines and need network access to the source); (3) use vendor account-level features (claude.ai skills, Copilot org instructions, server-managed settings for orgs).
- Setup-script content lives in the environment config, not git, so it is a second copy that can drift from the dotfiles repo unless the script fetches the latest copy at boot.

### Gaps
- How setup scripts handle fetching a private dotfiles repo (credentials) was not covered in detail. The docs note elsewhere that a token will not fetch a private repo from a setup script, but I did not cite that from a fetched page.
- Codex cloud and Cursor background agents' handling of user-level rules was not researched.

## 4. Write-back: promoting a rule learned in one project to the central source

### Takeaway
Write-back is rare and immature. There is no packaged two-way tool for multi-repo rule sync. What exists: (a) "lessons learned" skills that propose additions to the *local* CLAUDE.md; (b) cross-machine sync tools with merge drivers or conflict flags (jotura, claude-memsync); (c) hand-built "remember globally" flows that open a PR on the shared repo. The one tool that tried cross-environment learning (jepchr/claude-code-sync) has been abandoned.

### Cited Findings
- **jepchr/claude-code-sync** ("lets multiple Claude Code environments learn from each other", inspired by Karpathy's LLM knowledge-base pattern) scanned each machine's config, including CLAUDE.md, and merged patterns between them. The author says it is no longer maintained or used, and the code stays up for reference. — [GitHub: jepchr/claude-code-sync](https://github.com/jepchr/claude-code-sync)
- **claude-memsync** uses a git merge driver that unions MEMORY.md entries instead of merging line by line, to avoid conflicts when two machines add memories. — [Lhotka blog](https://blog.lhotka.net/2026/05/08/Claude-Memory-Sync)
- **jotura** syncs both ways between machines, with `--prefer` for conflicts, and has no lesson-capture step. — [Jotura guide](https://jotura.io/guides/sync-claude-md-between-machines/)
- **Lessons-learned skills:**
  - one analyzes session history for fixed errors, pivots and user corrections, then proposes CLAUDE.md entries;
  - another updates CLAUDE.md from build summaries.
  Neither syncs across repos. — [MCP Market: CLAUDE.md Lessons Manager](https://mcpmarket.com/tools/skills/claude-md-lessons-manager); [MCP Market: Lessons Learned skill](https://mcpmarket.com/tools/skills/lessons-learned-retrospectives)
- **PR-based "remember globally":** one multi-repo setup tells the agent to put global memories in a shared `claude/` directory "as a committed change via PR". — [dev.to: tallgray1](https://dev.to/tallgray1/how-i-manage-claude-code-context-across-20-repositories-5b16)
- rulesync's `import` reads tool files back into `.rulesync/` within one repo, but not across repos. — [rulesync README](https://github.com/dyoshikawa/rulesync)
- AgentPatterns.ai treats the "central PR, review, downstream sync" cycle as overhead, and as the reason the pattern suits slow-changing standards rather than fast experiments. — [AgentPatterns.ai](https://agentpatterns.ai/workflows/central-repo-shared-agent-standards/)

### Inferences
- Likely failure modes, based on the cited designs rather than reported incidents:
  - edits to generated copies are silently overwritten by the next one-way run (Ruler says so explicitly);
  - line-based git merges of instruction files conflict, which is why memsync built a union merge driver;
  - unreviewed auto-promotion lets project-specific or wrong rules leak into every repo;
  - abandonment, as with claude-code-sync.
- A proposal-file flow (a copy edited in the project, turned into a proposal, then a three-way merge centrally) is uncommon in public tools. I found no open-source equivalent.

### Gaps
- No reported postmortems or Reddit or HN discussions of write-back going wrong were found.

## 5. Drift detection in CI

### Takeaway
Drift checks are standard in the generator tools: they regenerate, then diff or exit non-zero. They are usually wired into a PR job. Version pinning (tag or SHA) plus staged rollouts is the recommended discipline for central sources.

### Cited Findings
- Ruler's README gives a GitHub Actions example that runs `ruler apply` and fails when the output differs from the commit. — [ruler README](https://github.com/intellectronica/ruler)
- agents-md-sync `--check` compares without writing and exits 1 on drift. It is meant for a PR job to catch hand edits or template changes. — [GitHub: trick77/agents-md-sync](https://github.com/trick77/agents-md-sync)
- The hosted RuleSync has `rulesync check` (verify without writing) for CI. — [rulesync.dev](https://www.rulesync.dev/)
- AgentPatterns.ai recommends:
  - pinning downstream repos to a tag, semver or SHA;
  - a CI job that diffs local generated files against the pinned canonical output and fails on mismatch, catching both local edits and missed updates;
  - canary-first rollouts.
  Its example uses a submodule pinned to a tag, a pre-commit copy step and a GitHub Actions `diff`. — [AgentPatterns.ai](https://agentpatterns.ai/workflows/central-repo-shared-agent-standards/)
- A search summary of a guide suggests a CI check that fails when a repo's base CLAUDE.md differs from the central copy. — [dev.to: pederaa, syncing without config drift](https://dev.to/pederaa/how-to-sync-cursor-rules-claudemd-and-agentsmd-across-projects-without-config-drift-23f8) (not fetched in full)
- rulesync (dyoshikawa) does not document a CI check mode on its README. — [rulesync README](https://github.com/dyoshikawa/rulesync)

### Inferences
- "Regenerate and `git diff --exit-code`" is the common idiom. A checksum or lock file recording the source commit (so the check needs no network) is a sensible extension, but I found no public tool that does exactly this.

### Gaps
- No data on how often teams actually enable these checks.
