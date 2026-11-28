import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import sync
from rules import *

RULES = (Path(__file__).resolve().parents[1] / 'RULES.md').read_text()
OLD, NEW = 'a' * 40, 'b' * 40

class DistributionTest(unittest.TestCase):
    def fake_clone(self, repo, dest):
        dest.mkdir()
        (dest / 'scripts').mkdir()
        (dest / 'AGENTS.md').write_text('Project-specific text\n' + START + '\n' + RULES + END + '\nTail\n')
        (dest / '.rules-sync.json').write_text(dump(make_lock(OLD, RULES, [])))

    def test_partial_failure_still_delivers_other_target(self):
        delivered = []
        def commit(repo, directory, *args):
            if repo == TARGETS[0]:
                raise ValueError('simulated target unavailable')
            delivered.append(repo)
            self.assertTrue((directory / 'AGENTS.md').read_text().endswith('\nTail\n'))
            self.assertEqual(json.loads((directory / '.rules-sync.json').read_text())['commit'], NEW)
        with patch.object(sync, 'revision', return_value=(NEW, RULES, make_lock(NEW, RULES, [OLD]))), \
             patch.object(sync, 'clone', side_effect=self.fake_clone), \
             patch.object(sync, 'source_at', return_value=RULES), \
             patch.object(sync, 'run'), patch.object(sync, 'api', return_value=[]), \
             patch.object(sync.subprocess, 'check_output', return_value='client code'), \
             patch.object(sync, 'commit_and_pr', side_effect=commit):
            with self.assertRaises(ValueError):
                sync.distribute()
        self.assertEqual(delivered, [TARGETS[1]])

    def test_edited_copy_never_published(self):
        def clone(repo, dest):
            self.fake_clone(repo, dest)
            p = dest / 'AGENTS.md'
            p.write_text(p.read_text().replace('## Git\n', '## Unsubmitted change\n'))
        with patch.object(sync, 'revision', return_value=(NEW, RULES, make_lock(NEW, RULES, [OLD]))), \
             patch.object(sync, 'clone', side_effect=clone), \
             patch.object(sync, 'commit_and_pr') as publish:
            with self.assertRaises(ValueError):
                sync.distribute()
            publish.assert_not_called()

    def test_completed_delivery_retry_does_nothing(self):
        with patch.object(sync, 'revision', return_value=(OLD, RULES, make_lock(OLD, RULES, []))), \
             patch.object(sync, 'clone', side_effect=self.fake_clone), \
             patch.object(sync, 'commit_and_pr') as publish:
            sync.distribute()
            publish.assert_not_called()

if __name__ == '__main__':
    unittest.main()
