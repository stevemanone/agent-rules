"""SessionStart handler installed outside the development checkout on each Mac."""
import difflib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile

HOME = Path.home()
STATE = HOME / ".config/agent-rules"
SHARED = STATE / "shared.md"
CODEX = HOME / ".codex"
PERSONAL = CODEX / "personal-instructions.md"
GLOBAL = CODEX / "AGENTS.md"
HEADING = "\n\n## 10. Shared agent rules\n\n"
# Both clients cap hook context. Keep enough room for warnings and file names.
MAX_DIFF_BYTES = 3200


def executable(name):
    # GUI apps can start with a minimal PATH. Ignore binaries in the working tree.
    for directory in ("/opt/homebrew/bin", "/usr/local/bin", "/usr/bin"):
        path = Path(directory) / name
        if os.access(path, os.X_OK):
            return str(path)
    raise FileNotFoundError(name)


QUERY = """
query($project: String!, $checkProject: Boolean!) {
  shared: repository(owner: "stevemanone", name: "agent-rules") {
    ref(qualifiedName: "refs/heads/main") {
      target { ... on Commit { oid committedDate file(path: "RULES.md") { ...ruleFile } } }
    }
  }
  project: repository(owner: "stevemanone", name: $project) @include(if: $checkProject) {
    defaultBranchRef {
      target { ... on Commit { oid file(path: "AGENTS.md") { ...ruleFile } } }
    }
  }
}
fragment ruleFile on TreeEntry {
  type
  object { ... on Blob { text isTruncated } }
}
"""


def replace(path, text):
    """Atomic, even when several clients start together."""
    if path.is_symlink():
        raise ValueError(f"Refusing to overwrite a symlink at {path}")
    if path.exists() and path.read_text() == text:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as temp:
        try:
            temp.write(text)
            temp.close()
            os.replace(temp.name, path)
        finally:
            Path(temp.name).unlink(missing_ok=True)


def git(folder, *args):
    result = subprocess.run([executable("git"), "--no-optional-locks", "-C", str(folder), *args],
                            capture_output=True, text=True, timeout=8)
    return result.stdout.strip() if result.returncode == 0 else ""


def project_at(cwd):
    root = git(cwd, "rev-parse", "--show-toplevel")
    if not root:
        return None, None
    url = git(root, "config", "--local", "--get", "remote.origin.url")
    match = re.fullmatch(r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
                         r"stevemanone/([A-Za-z0-9_.-]+?)(?:\.git)?/?", url, re.I)
    return (Path(root), match[1]) if match else (None, None)


def fetch(project=None):
    result = subprocess.run(
        [executable("gh"), "api", "--hostname", "github.com", "graphql", "-f", "query=" + QUERY,
         "-f", "project=" + (project or "agent-rules"),
         "-F", "checkProject=" + ("true" if project else "false")],
        cwd=HOME, capture_output=True, text=True, timeout=8,
        env=dict(os.environ, GH_PROMPT_DISABLED="1", GH_NO_UPDATE_NOTIFIER="1"))
    # A private project may be unavailable while the shared result is valid.
    data = json.loads(result.stdout)["data"]
    commit = data["shared"]["ref"]["target"]
    rules = contents(commit)
    if not rules.strip():
        raise ValueError("Empty RULES.md")
    stamp = f"Rules version: {commit['oid'][:7]}, {commit['committedDate'][:10]}"
    return stamp + "\n\n" + rules, data.get("project")


def contents(commit):
    entry = commit["file"]
    if entry is None:
        return ""
    blob = entry["object"]
    if entry["type"] != "blob" or blob["isTruncated"] or not isinstance(blob["text"], str):
        raise ValueError("Unreadable rules file")
    return blob["text"]


def codex_document(shared):
    if not PERSONAL.exists():
        return shared
    personal = PERSONAL.read_text()
    if not personal.strip():
        raise ValueError("Empty personal instructions")
    return personal + HEADING + shared


def shared_part(text):
    if HEADING in text:
        text = text.split(HEADING, 1)[1]
        # The previous Mac-specific generator also added a sentence before the stamp.
        if text.startswith("Steve's shared rules from "):
            text = text.partition("\n\n")[2]
    return text if text.startswith("Rules version: ") else ""


def change(label, before, after, fallback):
    old_lines = before.splitlines()
    new_lines = after.splitlines()
    if old_lines == new_lines:
        return ""
    # A single unchanged Markdown line can contain an entire paragraph.
    for context_lines in (2, 1, 0):
        delta = "\n".join(difflib.unified_diff(
            old_lines, new_lines, fromfile="loaded", tofile="current", n=context_lines, lineterm=""))
        if len(delta.encode()) <= MAX_DIFF_BYTES:
            return (f"{label} changed. Apply the current wording in this session. "
                    "Discard removed lines (-) and use added lines (+).\n" + delta)
    return f"{label} changed substantially. Read the complete current file before working. Use {fallback}"


def project_update(root, name, repo, client):
    if not repo or not repo.get("defaultBranchRef"):
        return f"Could not verify {name}/AGENTS.md on GitHub."
    commit = repo["defaultBranchRef"]["target"]
    current = contents(commit)
    path = root / "AGENTS.md"
    if client == "codex" and (root / "AGENTS.override.md").exists():
        return f"{name}/AGENTS.override.md takes precedence. Check it against the current AGENTS.md."
    if path.is_symlink():
        return f"{name}/AGENTS.md is a symlink. Verify the project rules manually."
    raw = path.read_bytes() if path.exists() else b""
    local = raw.decode()
    if local == current:
        return ""
    # Compare the worktree with HEAD without refreshing the index or running filters.
    blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() if path.exists() else ""
    if commit["file"] is None:
        return (f"{name} has no AGENTS.md on its default branch. Preserve local edits. "
                "Do not treat the local file as current merged rules.")
    fallback = (f"gh api 'repos/stevemanone/{name}/contents/AGENTS.md?ref={commit['oid']}' "
                "-H 'Accept: application/vnd.github.raw+json'")
    if git(root, "rev-parse", "--verify", "HEAD:AGENTS.md") != blob:
        return (f"{name}/AGENTS.md has local edits. Preserve them and check for conflicts "
                f"with the merged instructions using {fallback}")
    return change(f"{name}/AGENTS.md at {commit['oid'][:7]}", local, current, fallback)


def refresh(client, cwd):
    # Read before taking the lock so simultaneous starts can both see a change.
    loaded = GLOBAL if client == "codex" else SHARED
    previous = shared_part(loaded.read_text()) if loaded.exists() and not loaded.is_symlink() else ""
    try:
        root, name = project_at(cwd)
    except (OSError, subprocess.SubprocessError):
        print("Project lookup failed. Tell Steve once that the repo rules could be stale.")
        root, name = None, None
    with (STATE / "refresh.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        shared, repo = fetch(name)
        replace(SHARED, shared)
        # Keep Claude's existing fallback for machines awaiting Codex hook trust.
        old_global = GLOBAL.read_text() if GLOBAL.exists() and not GLOBAL.is_symlink() else ""
        if GLOBAL.is_symlink() or (GLOBAL.exists() and not shared_part(old_global)):
            print("Codex instructions are unmanaged. Check ~/.codex/AGENTS.md before replacing them.")
        elif HEADING in old_global and not PERSONAL.exists():
            print("Codex personal instructions are missing. Kept the existing AGENTS.md.")
        else:
            replace(GLOBAL, codex_document(shared))
    if client == "codex" and (CODEX / "AGENTS.override.md").exists():
        print(f"A global override hides Codex instructions. Check {SHARED} for the current rules.")
    if previous != shared:
        print(change("Shared RULES.md", previous, shared, str(SHARED)))
    if name:
        notice = project_update(root, name, repo, client)
        if notice:
            print(notice)


def main(client, event_stream):
    try:
        event = json.load(event_stream)
        refresh(client, event.get("cwd") or os.getcwd())
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError, AttributeError) as error:
        # Do not echo raw responses, paths or tokens into another agent's prompt.
        print(f"Rules refresh incomplete ({type(error).__name__}). Tell Steve once that "
              "the loaded rules may be stale. Check GitHub before changing rules.")


def deadline(signum, frame):
    raise TimeoutError("Startup deadline")


if __name__ == "__main__":
    # Leave time for the client to receive a warning even on lock contention.
    signal.signal(signal.SIGALRM, deadline)
    signal.alarm(16)
    main(sys.argv[1], sys.stdin)
