import copy
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import owner_digest as d


class DigestTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 11, 28, 14, 7, tzinfo=timezone.utc)
        self.state = {'notified': {}, 'sent_day': None, 'pending': None}
        self.item = {'fingerprint': 'abc', 'title': 'Sign-in needed',
                     'url': 'https://github.com/stevemanone/agent-rules/issues/99'}
        self.items = {'stevemanone/agent-rules#99': self.item}

    def run_review(self, items=None, dry=False):
        saved = []
        with patch.object(d, 'collect', return_value=self.items if items is None else items), \
             patch.object(d, 'load_state', return_value=copy.deepcopy(self.state)), \
             patch.object(d, 'save_state', side_effect=lambda s: saved.append(copy.deepcopy(s))), \
             patch.object(d, 'send') as send:
            d.review(self.now, dry)
            return saved, send

    def test_only_owner_rule_sync_issues(self):
        issue = {'state': 'open', 'title': next(iter(d.TITLES)),
                 'labels': [{'name': 'needs owner'}]}
        self.assertTrue(d.eligible(issue))
        for changes in ({'state': 'closed'}, {'pull_request': {}}, {'labels': []},
                        {'title': 'Unrelated app sign-in'}):
            self.assertFalse(d.eligible(dict(issue, **changes)))
        issue.update(title='A manually tracked sync blocker',
                     labels=[{'name': 'needs owner'}, {'name': 'rule-sync'}])
        self.assertTrue(d.eligible(issue))

    def test_comment_noise_does_not_change_fingerprint(self):
        issue = {'title': 'A', 'body': 'B', 'comments': 1}
        self.assertEqual(d.fingerprint(issue), d.fingerprint(dict(issue, comments=100)))
        self.assertNotEqual(d.fingerprint(issue), d.fingerprint(dict(issue, body='C')))

    def test_empty_unchanged_and_dry_run_are_silent(self):
        for items, dry in (({}, False), (self.items, True)):
            saved, send = self.run_review(items, dry)
            self.assertEqual(saved, [])
            send.assert_not_called()
        self.state['notified'] = {next(iter(self.items)): 'abc'}
        saved, send = self.run_review()
        self.assertEqual(saved, [])
        send.assert_not_called()

    def test_persist_before_send_and_acknowledge_after(self):
        saved, send = self.run_review()
        self.assertIsNotNone(saved[0]['pending'])
        self.assertEqual(saved[1]['notified'], {next(iter(self.items)): 'abc'})
        self.assertIsNone(saved[1]['pending'])
        self.assertEqual(saved[1]['sent_day'], '2026-11-28')
        send.assert_called_once_with(saved[0]['pending'])

    def test_one_digest_per_new_york_day(self):
        # Still Nov 27 in New York, although UTC has moved to Nov 28.
        self.now = datetime(2026, 11, 28, 1, tzinfo=timezone.utc)
        self.state['sent_day'] = '2026-11-27'
        saved, send = self.run_review()
        send.assert_not_called()
        self.assertEqual(saved, [])

    def test_pending_retry_reuses_payload(self):
        saved, _ = self.run_review()
        self.state = saved[0]
        retry, send = self.run_review()
        send.assert_called_once_with(self.state['pending'])
        self.assertIsNone(retry[0]['pending'])

    def test_uncertain_old_or_changed_pending_fails_closed(self):
        saved, _ = self.run_review()
        self.state = saved[0]
        with self.assertRaisesRegex(RuntimeError, 'Pending issues changed'):
            self.run_review({})
        self.now += timedelta(days=1)
        with self.assertRaisesRegex(RuntimeError, 'Uncertain email delivery'):
            self.run_review()

    def test_send_failure_keeps_pending_and_does_not_acknowledge(self):
        saved = []
        with patch.object(d, 'collect', return_value=self.items), \
             patch.object(d, 'load_state', return_value=self.state), \
             patch.object(d, 'save_state', side_effect=lambda s: saved.append(copy.deepcopy(s))), \
             patch.object(d, 'send', side_effect=RuntimeError('offline')):
            with self.assertRaises(RuntimeError):
                d.review(self.now)
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0]['notified'], {})
        self.assertIsNotNone(saved[0]['pending'])

    def test_partial_repository_failure_does_not_send(self):
        with patch.object(d, 'collect', side_effect=RuntimeError('API failed')), \
             patch.object(d, 'send') as send, patch.object(d, 'save_state') as save:
            with self.assertRaises(RuntimeError):
                d.review(self.now)
            send.assert_not_called()
            save.assert_not_called()

    def test_state_ignores_comments_from_other_authors(self):
        comments = [{'user': {'login': 'someone'}, 'body': d.MARKER + 'invalid'},
                    {'user': {'login': 'trusted[bot]'},
                     'body': d.MARKER + d.json.dumps(self.state)}]
        with patch.dict(d.os.environ, {'RULES_BOT_LOGIN': 'trusted[bot]'}), \
             patch.object(d, 'pages', return_value=comments):
            self.assertEqual(d.load_state(), self.state)


if __name__ == '__main__':
    unittest.main()
