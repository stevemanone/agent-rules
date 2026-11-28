import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import sync

class MergeTest(unittest.TestCase):
    def test_success_uses_put_and_checked_head(self):
        head = 'a' * 40
        def api(path, data=None, method=None):
            if '/pulls?' in path:
                return [{'state': 'open', 'head': {'sha': head}, 'number': 1,
                         'html_url': 'test', 'merged_at': None}]
            if '/check-runs?' in path:
                return {'check_runs': [{'name': 'rules-check', 'status': 'completed', 'conclusion': 'success'}]}
            if path.endswith('/status'):
                return {'state': 'success', 'statuses': []}
            self.assertEqual(path, 'repos/repo/pulls/1/merge')
            self.assertEqual(method, 'PUT')
            self.assertEqual(data['sha'], head)
            self.assertEqual(data['commit_message'], 'body')
            return {'merged': True}
        with patch.object(sync, 'api', side_effect=api):
            self.assertEqual(sync.merge_pr('repo', 'branch', head, 'title', 'body', 'rules-check'), 'test')

    def test_closed_or_changed_pr_is_not_merged(self):
        for state,head in [('closed','a'*40),('open','b'*40)]:
            pr={'state':state,'head':{'sha':head},'merged_at':None}
            with patch.object(sync,'api',return_value=[pr]):
                with self.assertRaises(ValueError):sync.merge_pr('repo','branch','a'*40,'title','body','rules-check')

    def test_failed_cancelled_and_pending_checks_never_merge(self):
        for outcome in ('failure','cancelled','stale','pending'):
            calls=[]
            def api(path,data=None,method=None):
                calls.append(path)
                if '/pulls?' in path:return [{'state':'open','head':{'sha':'a'*40},'number':1,'html_url':'test','merged_at':None}]
                if '/check-runs?' in path:
                    return {'check_runs':[{'name':'rules-check','status':'completed','conclusion':'success'}, {'name':'other','status':'in_progress' if outcome=='pending' else 'completed','conclusion':None if outcome=='pending' else outcome}]}
                if path.endswith('/status'):return {'state':'pending','statuses':[]}
                raise AssertionError('Unexpected call: '+path)
            with patch.object(sync,'api',side_effect=api),patch.object(sync.time,'sleep'):
                with self.assertRaises(ValueError):sync.merge_pr('repo','branch','a'*40,'title','body','rules-check')
            self.assertFalse(any(p.endswith('/merge') for p in calls))

if __name__=='__main__':unittest.main()
