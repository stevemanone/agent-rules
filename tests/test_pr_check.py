import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import pr_check

BASE = '''Intro line.

## Git

- Every commit gets a detailed message.

## Keep everything at $0

- Only use free tiers.

## My phone

- My phone is a Samsung.
'''


class PrCheckTest(unittest.TestCase):
    def test_unrelated_change_is_not_flagged(self):
        result = pr_check.review(BASE, BASE.replace('a detailed message', 'a long, detailed message'))
        self.assertEqual(result['fixed'], [])
        self.assertFalse(result['over'])
        self.assertIsNone(pr_check.comment_body(result))

    def test_change_inside_fixed_section_is_flagged(self):
        result = pr_check.review(BASE, BASE.replace('- Only use free tiers.', '- Use whatever works.'))
        self.assertIn('the "Keep everything at $0" section', result['fixed'])

    def test_removing_fixed_section_is_flagged(self):
        head = BASE.replace('## Keep everything at $0\n\n- Only use free tiers.\n\n', '')
        self.assertIn('the "Keep everything at $0" section', pr_check.review(BASE, head)['fixed'])

    def test_fixed_topics_are_flagged_anywhere(self):
        cases = {
            'money': '- A paid plan is fine for this.',
            'contacting people': '- Email my contacts when a build fails.',
            'access': '- Store the password in the repo.',
            'medication': '- Change my medication reminders freely.',
        }
        for topic, line in cases.items():
            result = pr_check.review(BASE, BASE + '\n' + line + '\n')
            self.assertEqual(result['fixed'], [f'lines about {topic}'], line)

    def test_new_rules_file_counts_as_all_changed(self):
        self.assertTrue(pr_check.review('', BASE)['fixed'])

    def test_size_warning_starts_above_32_kib(self):
        at_limit = 'x' * pr_check.LIMIT
        self.assertFalse(pr_check.review(at_limit, at_limit)['over'])
        result = pr_check.review(at_limit, at_limit + 'x')
        self.assertTrue(result['over'])
        self.assertIn('32,768', pr_check.comment_body(result))

    def test_comment_names_what_was_touched_and_never_blocks(self):
        body = pr_check.comment_body({'fixed': ['lines about money'], 'size': 10, 'over': False})
        self.assertTrue(body.startswith(pr_check.MARKER))
        self.assertIn('lines about money', body)
        self.assertIn('never blocks', body)

    def test_current_rules_are_under_the_limit(self):
        rules = (Path(__file__).resolve().parents[1] / 'RULES.md').read_text()
        self.assertFalse(pr_check.review(rules, rules)['over'])


if __name__ == '__main__':
    unittest.main()
