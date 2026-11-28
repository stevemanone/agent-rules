import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import sync
from rules import TARGETS
RULES=(Path(__file__).resolve().parents[1]/'RULES.md').read_text()

class ProposalTest(unittest.TestCase):
    def test_one_bad_proposal_does_not_block_other_proposals_or_repo(self):
        visited=[]
        def clone(repo,dest):
            (dest/'.rules-proposals').mkdir(parents=True)
            for name in ('a.json','b.json'): (dest/'.rules-proposals'/name).write_text('{}')
        def apply(repo,file):
            visited.append((repo,file.name))
            if file.name=='a.json':raise ValueError('conflict')
        with patch.object(sync,'clone',side_effect=clone),patch.object(sync,'apply_proposal',side_effect=apply):
            with self.assertRaises(ValueError):sync.proposals()
        self.assertEqual(len(visited),4)
        self.assertIn((TARGETS[1],'b.json'),visited)

    def test_receipt_prevents_replay(self):
        with patch.object(sync,'revision',return_value=('a'*40,RULES,{})),patch.object(sync.subprocess,'run',return_value=Mock(returncode=0)),patch.object(sync,'commit_and_pr') as publish:
            sync.apply_proposal(TARGETS[0],Path('already.json'))
            publish.assert_not_called()

    def test_invalid_proposals_never_publish(self):
        for payload in ('not json',json.dumps({'base':'bad','rules':RULES}),json.dumps({'base':'a'*40,'rules':42})):
            with self.subTest(payload=payload[:30]),tempfile.TemporaryDirectory() as d:
                file=Path(d)/'test.json';file.write_text(payload)
                with patch.object(sync,'revision',return_value=('a'*40,RULES,{})),patch.object(sync.subprocess,'run',return_value=Mock(returncode=1)),patch.object(sync,'source_at',return_value=RULES),patch.object(sync,'commit_and_pr') as publish:
                    with self.assertRaises(ValueError):sync.apply_proposal(TARGETS[0],file)
                    publish.assert_not_called()

if __name__=='__main__':unittest.main()
