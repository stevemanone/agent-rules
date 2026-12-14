import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import pr_check


class PrCheckTest(unittest.TestCase):
    def test_nothing_flagged_at_or_under_32_kib(self):
        result = pr_check.review('x' * pr_check.LIMIT)
        self.assertFalse(result['over'])
        self.assertIsNone(pr_check.comment_body(result))

    def test_warning_starts_above_32_kib_and_never_blocks(self):
        result = pr_check.review('x' * (pr_check.LIMIT + 1))
        self.assertTrue(result['over'])
        body = pr_check.comment_body(result)
        self.assertTrue(body.startswith(pr_check.MARKER))
        self.assertIn('32,769', body)
        self.assertIn('32,768', body)
        self.assertIn('never blocks', body)

    def test_size_counts_bytes_not_characters(self):
        self.assertEqual(pr_check.review('👨')['size'], 4)

    def test_current_rules_are_under_the_limit(self):
        rules = (Path(__file__).resolve().parents[1] / 'RULES.md').read_text()
        self.assertFalse(pr_check.review(rules)['over'])


if __name__ == '__main__':
    unittest.main()
