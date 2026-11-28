import json
import subprocess
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from rules import *

BASE = 'Shared rules version: test\n\n' + '\n\n'.join(f'Rule {n}: keep this instruction unchanged.' for n in range(20)) + '\n'

class RulesTest(unittest.TestCase):
    def test_repository_source_valid(self):
        validate_rules((Path(__file__).resolve().parents[1] / 'RULES.md').read_text())

    def test_preserves_project_instructions(self):
        doc = 'Project before\n' + START + '\n' + BASE + END + '\nProject after\n'
        changed = replace(doc, BASE.replace('Rule 1:', 'Rule one:'))
        self.assertTrue(changed.startswith('Project before\n'))
        self.assertTrue(changed.endswith('\nProject after\n'))

    def test_duplicate_sections_stop(self):
        with self.assertRaises(ValueError):
            extract(START + END + START + END)

    def test_independent_stale_changes_both_survive(self):
        current = BASE.replace('Rule 1:', 'New local rule:')
        proposed = BASE.replace('Rule 18:', 'New cloud rule:')
        result = three_way(BASE, current, proposed)
        self.assertIn('New local rule:', result)
        self.assertIn('New cloud rule:', result)

    def test_independent_changes_with_different_version_labels(self):
        current = BASE.replace('version: test', 'version: local').replace('Rule 1:', 'Local:')
        proposed = BASE.replace('version: test', 'version: cloud').replace('Rule 18:', 'Cloud:')
        result = three_way(BASE, current, proposed)
        self.assertIn('Local:', result)
        self.assertIn('Cloud:', result)

    def test_adjacent_edits_fail_explicitly_not_silently(self):
        base = BASE + '- Neighbor A: original\n- Neighbor B: original\n'
        with self.assertRaises(ValueError):
            three_way(base, base.replace('A: original', 'A: local'), base.replace('B: original', 'B: cloud'))

    def test_noncanonical_text_rejected(self):
        for text in (BASE.rstrip(), BASE+'\n', ' '+BASE, None, 42):
            with self.assertRaises(ValueError): validate_rules(text)

    def test_conflict_stops(self):
        with self.assertRaises(ValueError):
            three_way(BASE, BASE.replace('Rule 1:', 'Local:'), BASE.replace('Rule 1:', 'Cloud:'))

    def test_modified_copy_stops(self):
        lock = make_lock('a'*40, BASE, [])
        with self.assertRaises(ValueError):
            verify(START + '\n' + BASE.replace('Rule 1:', 'Oops:') + END, lock)

    def test_delivery_order(self):
        old = make_lock('a'*40, BASE, [])
        new = make_lock('b'*40, BASE, ['a'*40])
        self.assertEqual(direction(old, new), 'forward')
        self.assertEqual(direction(new, old), 'backward')
        self.assertEqual(direction(new, new), 'same')
        with self.assertRaises(ValueError):
            direction(old, make_lock('c'*40, BASE, []))

    def test_identical_proposal_is_idempotent(self):
        proposed = BASE.replace('Rule 1:', 'Changed:')
        self.assertEqual(three_way(BASE, proposed, proposed), proposed)

    def test_removal_preserves_other_edit(self):
        proposed = BASE.replace('Rule 1: keep this instruction unchanged.\n\n', '')
        current = BASE.replace('Rule 18:', 'Cloud addition:')
        result = three_way(BASE, current, proposed)
        self.assertNotIn('Rule 1:', result)
        self.assertIn('Cloud addition:', result)

if __name__ == '__main__':
    unittest.main()
