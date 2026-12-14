"""Install both personal SessionStart hooks from a reviewed agent-rules checkout."""
import argparse
import json
from pathlib import Path
import re
import shlex
import shutil
import tempfile

import session_rules as rules

HANDLER = rules.STATE / "session_rules.py"
IMPORT = "@~/.config/agent-rules/shared.md"


def read(path):
    return path.read_text() if path.exists() else ""


def claude_import(text):
    legacy = {rules.HOME / name for name in (".claude/rules-version.md",
                                            ".claude-personal/rules-version.md",
                                            "agent-rules/RULES.md",
                                            "Documents/agent-rules/RULES.md")}
    lines = []
    for line in text.splitlines(keepends=True):
        if line.startswith(("@~/", "@/")) and Path(line.strip()[1:]).expanduser() in legacy:
            continue
        if line.startswith("Steve's shared rules from ") and "one version behind, like the main Mac setup" in line:
            continue
        lines.append(line)
    existing = "".join(lines)
    if IMPORT in existing.splitlines():
        return existing
    return (existing.rstrip() + "\n\n" if existing.strip() else "") + IMPORT + "\n"


def settings(path, client):
    data = json.loads(read(path) or "{}")
    groups = data.setdefault("hooks", {}).setdefault("SessionStart", [])
    command = shlex.join(["/usr/bin/python3", "-I", str(HANDLER), client])
    new_hook = {"type": "command", "command": command, "timeout": 20}
    for group in groups:
        for index, hook in enumerate(group["hooks"]):
            old = hook.get("command", "")
            if hook == new_hook:
                return read(path)
            legacy = client == "claude" and old.startswith("git -C ") and (
                "agent-rules/setup/mac.sh" in old or ".claude-personal/scripts/codex-rules.sh" in old
            )
            if old == command or legacy:
                group["hooks"][index] = new_hook
                return json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    groups.append({"hooks": [new_hook]})
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def files(claude, shared):
    existing = read(rules.GLOBAL)
    if (rules.CODEX / "AGENTS.override.md").exists():
        raise ValueError("A global AGENTS.override.md would hide the shared instructions.")
    if existing and not existing.startswith("Rules version: "):
        personal = read(rules.PERSONAL).rstrip()
        if not personal or not existing.startswith(personal):
            raise ValueError("Save the existing personal Codex instructions in personal-instructions.md first.")
        suffix = existing[len(personal):].strip()
        if suffix and not suffix.startswith(rules.HEADING.strip()):
            raise ValueError("Unrecognized text after the personal Codex instructions.")
    config = rules.CODEX / "config.toml"
    text = read(config)
    documents = {
        HANDLER: Path(rules.__file__).read_text(),
        rules.SHARED: shared,
        rules.GLOBAL: rules.codex_document(shared),
        claude / "CLAUDE.md": claude_import(read(claude / "CLAUDE.md")),
        claude / "settings.json": settings(claude / "settings.json", "claude"),
        rules.CODEX / "hooks.json": settings(rules.CODEX / "hooks.json", "codex"),
    }
    if not re.search(r"(?m)^\s*project_doc_max_bytes\s*=", text):
        documents[config] = "project_doc_max_bytes = 98304\n" + text
    return documents


def install(claude):
    shared, _ = rules.fetch()
    documents = files(claude, shared)
    changes = {}
    for path, text in documents.items():
        if path.is_symlink():
            raise ValueError(f"Review symlink before installing: {path}")
        if read(path) != text:
            changes[path] = text
    if not changes:
        print("Both startup hooks are already configured.")
        return
    rules.STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix="backup-", dir=rules.STATE))
    for path in changes:
        if path.exists():
            copy = backup / path.relative_to(rules.HOME)
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, copy)
    print(f"Previous files saved under {backup}")
    written = []
    try:
        for path, text in changes.items():
            rules.replace(path, text)
            written.append(path)
    except Exception:
        for path in reversed(written):
            copy = backup / path.relative_to(rules.HOME)
            if copy.exists():
                rules.replace(path, copy.read_text())
            else:
                path.unlink(missing_ok=True)
        raise
    print(f"Installed for {claude} and {rules.CODEX}. Review the SessionStart command in Codex /hooks.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--claude-dir", type=Path, default=rules.HOME / ".claude")
    args = parser.parse_args()
    profile = args.claude_dir.expanduser().resolve()
    if profile not in (rules.HOME / ".claude", rules.HOME / ".claude-personal"):
        parser.error("Choose the personal Claude directory under your home folder.")
    if profile == rules.HOME / ".claude" and (rules.HOME / ".claude-personal").is_dir():
        parser.error("A separate personal profile exists. Pass --claude-dir ~/.claude-personal.")
    install(profile)
