"""Runs setup/claude.sh and setup/codex.sh against a throwaway rules repo."""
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

    def project(self, agents='Project rules.\n'):
        repo = self.tmp / 'project'
        repo.mkdir()
        git(repo, 'init', '-q')
        if agents is not None:
            (repo / 'AGENTS.md').write_text(agents)
            git(repo, 'add', '.')
            git(repo, 'commit', '-q', '-m', 'project')
        return repo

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

    def test_claude_hook_offline_is_quiet_only_with_recent_verified_copy(self):
        self.assertIn('missing', self.run_script('claude.sh', '--hook', **self.offline()))
        self.run_script('claude.sh')
        self.assertEqual(self.run_script('claude.sh', '--hook', **self.offline()), '')
        target = self.home / '.claude' / 'CLAUDE.md'
        before = target.read_text()
        self.make_old(target)
        self.assertIn('over 7 days', self.run_script('claude.sh', '--hook', **self.offline()))
        self.assertEqual(target.read_text(), before)
        self.assertEqual(self.run_script('claude.sh', '--hook'), '')
        self.assertEqual(self.run_script('claude.sh', '--hook', **self.offline()), '')

    # Codex

    def test_codex_builds_override_with_shared_rules_first(self):
        repo = self.project('Project rules.\n<!-- shared-rules:start -->\nold copy\n<!-- shared-rules:end -->\nTail.\n')
        self.assertEqual(self.run_script('codex.sh', cwd=repo), '')
        text = (repo / 'AGENTS.override.md').read_text()
        self.assertTrue(text.startswith('Rules version: '))
        self.assertLess(text.index('- Rule one.'), text.index('Project rules.'))
        self.assertIn('Tail.', text)
        self.assertNotIn('old copy', text)
        self.assertNotIn('Shared rules version:', text)
        status = subprocess.run(['git', '-C', str(repo), 'status', '--porcelain'], capture_output=True, text=True)
        self.assertEqual(status.stdout, '')

    def test_codex_is_repeatable(self):
        repo = self.project()
        self.run_script('codex.sh', cwd=repo)
        first = (repo / 'AGENTS.override.md').read_text()
        self.run_script('codex.sh', cwd=repo)
        self.assertEqual((repo / 'AGENTS.override.md').read_text(), first)
        self.assertEqual((repo / '.git' / 'info' / 'exclude').read_text().count('/AGENTS.override.md'), 1)
        self.assertEqual((self.home / '.codex' / 'config.toml').read_text().count('project_doc_max_bytes'), 1)

    def test_codex_raises_limit_without_breaking_existing_config(self):
        config = self.home / '.codex' / 'config.toml'
        config.parent.mkdir()
        config.write_text('model = "x"\n\n[features]\nfast = true\n')
        self.run_script('codex.sh', cwd=self.project())
        text = config.read_text()
        self.assertTrue(text.startswith('project_doc_max_bytes = 98304\n'))
        self.assertTrue(text.endswith('model = "x"\n\n[features]\nfast = true\n'))

    def test_codex_keeps_an_existing_limit(self):
        config = self.home / '.codex' / 'config.toml'
        config.parent.mkdir()
        config.write_text('project_doc_max_bytes = 200000\n')
        self.run_script('codex.sh', cwd=self.project())
        self.assertEqual(config.read_text(), 'project_doc_max_bytes = 200000\n')

    def test_codex_works_without_a_project_agents_file(self):
        repo = self.project(agents=None)
        self.run_script('codex.sh', cwd=repo)
        self.assertIn('- Rule one.', (repo / 'AGENTS.override.md').read_text())

    def test_codex_accepts_checkout_paths_and_codex_home(self):
        repo = self.project()
        self.run_script('codex.sh', str(repo), CODEX_HOME=str(self.tmp / 'codex-home'))
        self.assertTrue((repo / 'AGENTS.override.md').exists())
        self.assertTrue((self.tmp / 'codex-home' / 'config.toml').exists())

    def test_codex_leaves_a_committed_override_alone(self):
        repo = self.project()
        (repo / 'AGENTS.override.md').write_text('Mine.\n')
        git(repo, 'add', '.')
        git(repo, 'commit', '-q', '-m', 'override')
        output = self.run_script('codex.sh', cwd=repo)
        self.assertIn('left untouched', output)
        self.assertEqual((repo / 'AGENTS.override.md').read_text(), 'Mine.\n')

    def test_codex_failed_download_rebuilds_from_recent_copy_silently(self):
        repo = self.project()
        self.run_script('codex.sh', cwd=repo)
        (repo / 'AGENTS.md').write_text('Newer project rules.\n')
        self.assertEqual(self.run_script('codex.sh', cwd=repo, **self.offline()), '')
        text = (repo / 'AGENTS.override.md').read_text()
        self.assertIn('- Rule one.', text)
        self.assertIn('Newer project rules.', text)

    def test_codex_failed_download_warns_once_when_copy_is_old_or_missing(self):
        repo = self.project()
        output = self.run_script('codex.sh', cwd=repo, **self.offline())
        self.assertEqual(len(output.splitlines()), 1)
        self.assertIn('no copy', output)
        self.assertFalse((repo / 'AGENTS.override.md').exists())
        self.run_script('codex.sh', cwd=repo)
        self.make_old(self.home / '.codex' / 'agent-rules.md')
        output = self.run_script('codex.sh', cwd=repo, **self.offline())
        self.assertEqual(len(output.splitlines()), 1)
        self.assertIn('over 7 days old', output)
        self.assertIn('- Rule one.', (repo / 'AGENTS.override.md').read_text())

    def test_codex_outside_a_checkout_says_so_and_succeeds(self):
        output = self.run_script('codex.sh', cwd=self.home)
        self.assertIn('not a git checkout', output)

    def test_codex_covers_checkouts_inside_a_workspace_folder(self):
        workspace = self.tmp / 'workspace'
        repos = []
        for name in ('one', 'two'):
            repo = workspace / name
            repo.mkdir(parents=True)
            git(repo, 'init', '-q')
            (repo / 'AGENTS.md').write_text(f'Rules for {name}.\n')
            repos.append(repo)
        (workspace / 'scratch').mkdir()
        self.assertEqual(self.run_script('codex.sh', str(workspace)), '')
        for name, repo in zip(('one', 'two'), repos):
            text = (repo / 'AGENTS.override.md').read_text()
            self.assertIn('- Rule one.', text)
            self.assertIn(f'Rules for {name}.', text)
        self.assertFalse((workspace / 'AGENTS.override.md').exists())

    def test_codex_print_writes_the_stamped_rules_to_stdout(self):
        project = self.project()
        exclude = project / '.git' / 'info' / 'exclude'
        before = exclude.read_bytes() if exclude.exists() else None
        result = subprocess.run(['bash', str(SETUP / 'codex.sh'), '--print', str(project)],
                                cwd=self.tmp, env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, '')
        self.assertRegex(result.stdout, r'\ARules version: [0-9a-f]{7,}, \d{4}-\d{2}-\d{2}\n')
        self.assertIn('- Rule one.', result.stdout)
        self.assertFalse((project / 'AGENTS.override.md').exists())
        self.assertFalse((self.home / '.codex').exists())
        self.assertEqual(exclude.read_bytes() if exclude.exists() else None, before)

    def test_codex_read_only_offline_warns_and_preserves_existing_files(self):
        project = self.project()
        self.run_script('codex.sh', cwd=project)
        override = project / 'AGENTS.override.md'
        override.write_text('Old override.\n')
        output = self.run_script('codex.sh', '--print', str(project), **self.offline())
        self.assertIn('may be stale', output)
        self.assertIn('- Rule one.', output)
        self.assertEqual(override.read_text(), 'Old override.\n')

    # Mac

    def test_mac_writes_version_line_and_codex_rules(self):
        self.assertEqual(self.run_script('mac.sh', AGENT_RULES_DIR=str(self.source)), '')
        version = (self.home / '.claude' / 'rules-version.md').read_text()
        self.assertRegex(version, r'\ARules version: [0-9a-f]{7,}, \d{4}-\d{2}-\d{2}\n\Z')
        codex = (self.home / '.codex' / 'AGENTS.md').read_text()
        self.assertEqual(codex, version + '\n# Shared rules\n\n- Rule one.\n')

    def test_mac_replaces_a_symlinked_codex_file_without_touching_its_target(self):
        target = self.tmp / 'elsewhere.md'
        target.write_text('Keep me.\n')
        (self.home / '.codex').mkdir()
        (self.home / '.codex' / 'AGENTS.md').symlink_to(target)
        self.run_script('mac.sh', AGENT_RULES_DIR=str(self.source))
        self.assertEqual(target.read_text(), 'Keep me.\n')
        self.assertIn('- Rule one.', (self.home / '.codex' / 'AGENTS.md').read_text())

    def test_mac_without_a_clone_does_nothing(self):
        self.assertEqual(self.run_script('mac.sh', AGENT_RULES_DIR=str(self.tmp / 'gone')), '')
        self.assertFalse((self.home / '.claude').exists())
        self.assertFalse((self.home / '.codex').exists())


if __name__ == '__main__':
    unittest.main()
