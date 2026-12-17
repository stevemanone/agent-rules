"""Exercise both session handlers and the Mac migration without a real user profile."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "setup"))
import install_mac as installer
import session_rules as rules

OLD = "Rules version: aaa0001, 2026-12-01\n\n# Rules\nUse the old name.\n"
NEW = "Rules version: bbb0002, 2026-12-02\n\n# Rules\nUse the new name.\n"


def repo(text):
    file = None if text is None else {"type": "blob", "object": {"text": text, "isTruncated": False}}
    return {"defaultBranchRef": {"target": {"oid": "c" * 40, "file": file}}}


class SessionRulesTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        home = Path(folder.name).resolve()
        self.home = home
        self.profile = home / ".claude-personal"
        self.profile.mkdir()
        self.checkout = home / "project"
        self.checkout.mkdir()
        self.agents = self.checkout / "AGENTS.md"
        self.agents.write_text("Project rules.\n")
        self.git("init", "-q")
        self.git("remote", "add", "origin", "https://github.com/stevemanone/demo.git")
        self.git("add", "AGENTS.md")
        self.git("commit", "-qm", "Baseline")
        state = home / ".config/agent-rules"
        codex = home / ".codex"
        codex.mkdir()
        replacements = [
            patch.dict(os.environ, HOME=str(home)),
            patch.multiple(rules, HOME=home, STATE=state, SHARED=state / "shared.md",
                           CODEX=codex, PERSONAL=codex / "personal-instructions.md",
                           GLOBAL=codex / "AGENTS.md"),
            patch.object(installer, "HANDLER", state / "session_rules.py"),
        ]
        for item in replacements:
            item.start()
            self.addCleanup(item.stop)
        self.remote = patch.object(rules, "fetch", return_value=(NEW, repo("Project rules.\n")))
        self.fetch = self.remote.start()
        self.addCleanup(self.remote.stop)
        rules.replace(rules.SHARED, OLD)
        rules.replace(rules.GLOBAL, OLD)

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.com",
                        *args], cwd=self.checkout, check=True, capture_output=True)

    def hook(self, client):
        event = io.StringIO(json.dumps({"cwd": str(self.checkout)}))
        with contextlib.redirect_stdout(io.StringIO()) as output:
            rules.main(client, event)
        return output.getvalue()

    def test_first_codex_chat_gets_both_edits_without_claude_or_pull(self):
        rules.PERSONAL.write_text("My Codex rules.\n")
        self.fetch.return_value = NEW, repo("Updated project rules.\n")
        before = self.agents.read_bytes()
        output = self.hook("codex")
        self.fetch.assert_called_once_with("demo")
        self.assertIn("-Use the old name.", output)
        self.assertIn("+Use the new name.", output)
        self.assertIn("+Updated project rules.", output)
        self.assertEqual(before, self.agents.read_bytes())
        self.assertEqual(rules.GLOBAL.read_text(), "My Codex rules.\n" + rules.HEADING + NEW)
        self.assertEqual(rules.SHARED.read_text(), NEW)
        self.assertNotIn("project rules", rules.GLOBAL.read_text())
        self.assertIn("Updated project rules.", self.hook("claude"))

    def test_claude_first_chat_and_codex_fallback(self):
        self.assertIn("+Use the new name.", self.hook("claude"))
        self.assertEqual(rules.GLOBAL.read_text(), NEW)
        self.assertEqual(self.hook("claude"), "")
        self.assertEqual(self.hook("codex"), "")

    def test_foreign_remote_cannot_supply_project_rules(self):
        self.git("remote", "set-url", "origin", "https://github.com/elsewhere/demo.git")
        self.assertNotIn("AGENTS.md", self.hook("claude"))
        self.fetch.assert_called_once_with(None)

    def test_missing_remote_project_keeps_shared_change(self):
        self.fetch.return_value = NEW, None
        output = self.hook("codex")
        self.assertIn("Could not verify", output)
        self.assertIn("+Use the new name.", output)

    def test_project_deletion_and_local_edits(self):
        self.fetch.return_value = OLD, repo(None)
        self.assertIn("no AGENTS.md", self.hook("claude"))
        self.fetch.return_value = OLD, repo("Merged project rules.\n")
        self.agents.write_text("Pending local edits.\n")
        self.assertIn("local edits", self.hook("claude"))
        self.assertEqual(self.agents.read_text(), "Pending local edits.\n")

    def test_long_neighbors_do_not_hide_a_short_project_rule(self):
        neighbor = "Unchanged paragraph. " * 170 + "\n"
        before = neighbor + "Old instruction.\n" + neighbor
        self.agents.write_text(before)
        self.git("commit", "-qam", "Add long paragraphs around the project rule")
        self.fetch.return_value = OLD, repo(before.replace("Old instruction.", "New instruction."))
        for client in ("claude", "codex"):
            with self.subTest(client=client):
                output = self.hook(client)
                self.assertIn("-Old instruction.", output)
                self.assertIn("+New instruction.", output)
                self.assertNotIn(neighbor, output)
                self.assertEqual(self.agents.read_text(), before)

    def test_oversize_updates_use_whole_files(self):
        self.fetch.return_value = NEW + "new wording\n" * 900, repo("large change\n" * 900)
        output = self.hook("codex")
        self.assertLess(len(output), 1000)
        self.assertIn(str(rules.SHARED), output)
        self.assertIn("contents/AGENTS.md?ref=", output)
        self.assertTrue(rules.GLOBAL.read_text().endswith("new wording\n" * 900))

    def test_failure_keeps_the_last_copy_and_does_not_print_diagnostics(self):
        self.fetch.side_effect = subprocess.TimeoutExpired("private details", 8)
        output = self.hook("claude")
        self.assertIn("may be stale", output)
        self.assertNotIn("private details", output)
        self.assertEqual(rules.GLOBAL.read_text(), OLD)
        self.assertEqual(rules.SHARED.read_text(), OLD)

    def test_install_migrates_personal_profile_once_and_preserves_other_hooks(self):
        user = "Personal instructions.\n"
        rules.PERSONAL.write_text(user)
        rules.GLOBAL.write_text(user + rules.HEADING + "Steve's shared rules from a clone:\n\n" + OLD)
        doc = self.profile / "CLAUDE.md"
        doc.write_text("Personal Claude.\n@~/.claude-personal/rules-version.md\n@~/Documents/agent-rules/RULES.md\n")
        previous = "git -C ~/Documents/agent-rules pull; bash ~/.claude-personal/scripts/codex-rules.sh"
        settings = self.profile / "settings.json"
        settings.write_text(json.dumps({"theme": "dark", "hooks": {"SessionStart": [
            {"hooks": [{"command": previous}, {"command": "other"}]}]}}))
        config = rules.CODEX / "config.toml"
        config.write_text("project_doc_max_bytes = 120000\n")
        with contextlib.redirect_stdout(io.StringIO()):
            installer.install(self.profile)
            installer.install(self.profile)
        self.assertEqual(doc.read_text(), "Personal Claude.\n\n" + installer.IMPORT + "\n")
        self.assertEqual(json.loads(settings.read_text())["theme"], "dark")
        self.assertIn('"other"', settings.read_text())
        self.assertNotIn("git -C", settings.read_text())
        self.assertEqual(settings.read_text().count("session_rules.py"), 1)
        self.assertEqual((rules.CODEX / "hooks.json").read_text().count("session_rules.py"), 1)
        self.assertEqual(rules.GLOBAL.read_text(), user + rules.HEADING + NEW)
        self.assertEqual(config.read_text(), "project_doc_max_bytes = 120000\n")
        self.assertFalse((self.home / ".claude").exists())
        self.assertEqual(len(list(rules.STATE.glob("backup-*"))), 1)

    def test_standard_mac_install(self):
        profile = self.home / ".claude"
        profile.mkdir()
        (profile / "CLAUDE.md").write_text("@~/.claude/rules-version.md\n@~/agent-rules/RULES.md\n")
        with contextlib.redirect_stdout(io.StringIO()):
            installer.install(profile)
        self.assertEqual((profile / "CLAUDE.md").read_text(), installer.IMPORT + "\n")
        self.assertEqual(rules.GLOBAL.read_text(), NEW)
        self.assertIn("98304", (rules.CODEX / "config.toml").read_text())

    def test_install_refuses_unmanaged_instructions_before_writing(self):
        rules.GLOBAL.write_text("Hand-written rules.\n")
        with self.assertRaises(ValueError):
            installer.install(self.profile)
        self.assertEqual(rules.GLOBAL.read_text(), "Hand-written rules.\n")
        self.assertFalse(installer.HANDLER.exists())
