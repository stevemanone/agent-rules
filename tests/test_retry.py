import base64
import copy
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import sync

class RetryTest(unittest.TestCase):
    def test_only_exact_bot_generated_retry_is_accepted(self):
        repo='stevemanone/Better-Everyday'
        pr={'number':1,'head':{'sha':'a'*40}}
        expected={'AGENTS.md':'expected rules','.rules-sync.json':'expected lock'}
        detail={'user':{'login':'rules[bot]'},'head':{'sha':'a'*40,'repo':{'full_name':repo}},'base':{'ref':'main'},'changed_files':2}
        for fault in ('none','author','fork','sha','extra-file','contents'):
            value=copy.deepcopy(detail)
            if fault=='author':value['user']['login']='stevemanone'
            if fault=='fork':value['head']['repo']['full_name']='someone/Better-Everyday'
            if fault=='sha':value['head']['sha']='b'*40
            if fault=='extra-file':value['changed_files']=3
            def api(path):
                if path.endswith('/pulls/1'):return value
                if '/files?' in path:return [{'filename':p} for p in expected]
                name=path.split('/contents/')[1].split('?')[0]
                text='tampered' if fault=='contents' else expected[name]
                return {'type':'file','encoding':'base64','content':base64.b64encode(text.encode()).decode()}
            with self.subTest(fault=fault),patch.dict(os.environ,{'RULES_BOT_LOGIN':'rules[bot]'}),patch.object(sync,'api',side_effect=api):
                self.assertEqual(sync.valid_retry(repo,pr,expected),fault=='none')

if __name__=='__main__':unittest.main()
