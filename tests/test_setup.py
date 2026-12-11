"""Runs setup/claude.sh and setup/mac.sh against a throwaway rules repo."""
import json
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

SETUP = Path(__file__).resolve().parents[1] / 'setup'
RULES = 'Shared rules version: old style\n\n# Shared rules\n\n- Rule one.\n'
WEEK_AND_A_BIT = 8 * 24 * 3600


def git(directory, *args):
    subprocess.run(['git', '-C', str(directory), '-c', 'user.name=Test', '-c', 'user.email=test@example.com',
                    *args], check=True, capture_output=True)


class SetupTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: subprocess.run(['rm', '-rf', str(self.tmp)]))
        self.source = self.tmp / 'agent-rules'
        self.source.mkdir()
        git(self.source, 'init', '-q')
        (self.source / 'RULES.md').write_text(RULES)
        git(self.source, 'add', '.')
        git(self.source, 'commit', '-q', '-m', 'rules')
        self.home = self.tmp / 'home'
        self.home.mkdir()
        self.env = dict(os.environ, HOME=str(self.home), AGENT_RULES_SOURCE=str(self.source),
                        AGENT_RULES_RAW='file://' + str(self.tmp / 'missing.md'))
        self.env.pop('CODEX_HOME', None)

    def run_script(self, name, *args, cwd=None, **env):
        result = subprocess.run(['bash', str(SETUP / name), *args], cwd=cwd or self.tmp,
                                env=dict(self.env, **env), capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout + result.stderr

    def offline(self):
        return {'AGENT_RULES_SOURCE': str(self.tmp / 'gone')}

    def make_old(self, path):
        old = time.time() - WEEK_AND_A_BIT
        os.utime(path, (old, old))

    # Claude

    def test_claude_writes_stamped_rules(self):
        self.assertEqual(self.run_script('claude.sh'), '')
        text = (self.home / '.claude' / 'CLAUDE.md').read_text()
        self.assertRegex(text, r'\ARules version: [0-9a-f]{7,}, \d{4}-\d{2}-\d{2}\n\n# Shared rules\n\n- Rule one\.\n\Z')

    def test_claude_falls_back_to_plain_download(self):
        raw = self.tmp / 'raw.md'
        raw.write_text(RULES)
        self.run_script('claude.sh', AGENT_RULES_RAW='file://' + str(raw), **self.offline())
        text = (self.home / '.claude' / 'CLAUDE.md').read_text()
        self.assertTrue(text.startswith('Rules version: unknown commit, downloaded '))
        self.assertIn('- Rule one.', text)

    def test_claude_failed_download_keeps_recent_copy_silently(self):
        self.run_script('claude.sh')
        target = self.home / '.claude' / 'CLAUDE.md'
        before = target.read_text()
        self.assertEqual(self.run_script('claude.sh', **self.offline()), '')
        self.assertEqual(target.read_text(), before)

    def test_claude_failed_download_warns_once_when_copy_is_old_or_missing(self):
        output = self.run_script('claude.sh', **self.offline())
        self.assertEqual(len(output.splitlines()), 1)
        self.assertIn('no copy', output)
        self.run_script('claude.sh')
        self.make_old(self.home / '.claude' / 'CLAUDE.md')
        output = self.run_script('claude.sh', **self.offline())
        self.assertEqual(len(output.splitlines()), 1)
        self.assertIn('over 7 days old', output)

    def test_claude_setup_adds_the_session_hook_once_and_keeps_settings(self):
        settings = self.home / '.claude' / 'settings.json'
        settings.parent.mkdir()
        settings.write_text('{"theme": "dark"}')
        self.run_script('claude.sh')
        self.run_script('claude.sh')
        data = json.loads(settings.read_text())
        self.assertEqual(data['theme'], 'dark')
        commands = [h['command'] for g in data['hooks']['SessionStart'] for h in g['hooks']]
        self.assertEqual(len(commands), 1)
        self.assertIn('setup/claude.sh | bash -s -- --hook', commands[0])

    def test_claude_hook_is_silent_while_the_loaded_copy_is_current(self):
        self.run_script('claude.sh')
        self.assertEqual(self.run_script('claude.sh', '--hook'), '')

    def test_claude_hook_prints_changed_rules_and_refreshes_the_copy(self):
        self.run_script('claude.sh')
        (self.source / 'RULES.md').write_text(RULES + '- Rule two.\n')
        git(self.source, 'commit', '-qam', 'more rules')
        output = self.run_script('claude.sh', '--hook')
        self.assertIn('now holds the current version', output)
        self.assertNotIn('- Rule', output)
        self.assertEqual(len(output.splitlines()), 1)
        self.assertIn('- Rule two.', (self.home / '.claude' / 'CLAUDE.md').read_text())
        self.assertEqual(self.run_script('claude.sh', '--hook'), '')

    def test_claude_hook_ignores_commits_that_leave_the_rules_alone(self):
        self.run_script('claude.sh')
        (self.source / 'README.md').write_text('Docs.\n')
        git(self.source, 'add', '.')
        git(self.source, 'commit', '-qm', 'docs')
        self.assertEqual(self.run_script('claude.sh', '--hook'), '')

    def test_claude_hook_offline_is_silent(self):
        self.run_script('claude.sh')
        self.assertEqual(self.run_script('claude.sh', '--hook', **self.offline()), '')

    # Mac

    def test_mac_writes_the_version_line_and_nothing_for_codex(self):
        self.assertEqual(self.run_script('mac.sh', AGENT_RULES_DIR=str(self.source)), '')
        version = (self.home / '.claude' / 'rules-version.md').read_text()
        self.assertRegex(version, r'\ARules version: [0-9a-f]{7,}, \d{4}-\d{2}-\d{2}\n\Z')
        self.assertFalse((self.home / '.codex').exists())

    def test_mac_deletes_the_rules_copy_it_used_to_write_for_codex(self):
        codex = self.home / '.codex' / 'AGENTS.md'
        codex.parent.mkdir()
        codex.write_text('Rules version: abc1234, 2026-12-06\n\n# Shared rules\n\n- Rule one.\n')
        (codex.parent / 'config.toml').write_text('model = "x"\n')
        self.assertEqual(self.run_script('mac.sh', AGENT_RULES_DIR=str(self.source)), '')
        self.assertFalse(codex.exists())
        self.assertEqual((codex.parent / 'config.toml').read_text(), 'model = "x"\n')
        self.assertEqual(self.run_script('mac.sh', AGENT_RULES_DIR=str(self.source)), '')

    def test_mac_leaves_the_users_own_codex_instructions_alone(self):
        codex = self.home / '.codex' / 'AGENTS.md'
        codex.parent.mkdir()
        codex.write_text('# My instructions\n\nRules version: not ours\n')
        self.run_script('mac.sh', AGENT_RULES_DIR=str(self.source))
        self.assertEqual(codex.read_text(), '# My instructions\n\nRules version: not ours\n')

    def test_mac_deletes_a_symlinked_copy_without_touching_its_target(self):
        target = self.tmp / 'elsewhere.md'
        target.write_text('Rules version: abc1234, 2026-12-06\n')
        (self.home / '.codex').mkdir()
        (self.home / '.codex' / 'AGENTS.md').symlink_to(target)
        self.run_script('mac.sh', AGENT_RULES_DIR=str(self.source))
        self.assertFalse((self.home / '.codex' / 'AGENTS.md').is_symlink())
        self.assertEqual(target.read_text(), 'Rules version: abc1234, 2026-12-06\n')

    def test_mac_honours_codex_home(self):
        codex = self.tmp / 'codex-home' / 'AGENTS.md'
        codex.parent.mkdir()
        codex.write_text('Rules version: abc1234, 2026-12-06\n')
        self.run_script('mac.sh', AGENT_RULES_DIR=str(self.source), CODEX_HOME=str(codex.parent))
        self.assertFalse(codex.exists())

    def test_mac_without_a_clone_does_nothing(self):
        self.assertEqual(self.run_script('mac.sh', AGENT_RULES_DIR=str(self.tmp / 'gone')), '')
        self.assertFalse((self.home / '.claude').exists())
        self.assertFalse((self.home / '.codex').exists())


if __name__ == '__main__':
    unittest.main()
