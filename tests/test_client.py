import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
spec = importlib.util.spec_from_file_location('client', Path(__file__).resolve().parents[1] / 'scripts/rules-client.py')
client = importlib.util.module_from_spec(spec)
spec.loader.exec_module(client)
RULES = (Path(__file__).resolve().parents[1] / 'RULES.md').read_text()

class ClientTest(unittest.TestCase):
    def test_offline_older_copy_cannot_replace_local(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            folder = home / '.codex'
            folder.mkdir()
            old = {'source': client.SOURCE, 'commit': 'a'*40, 'sha256': client.hash_text(RULES), 'ancestors': []}
            new = dict(old, commit='b'*40, ancestors=['a'*40])
            doc = client.START + '\n' + RULES + client.END + '\n'
            (folder / 'AGENTS.md').write_text(doc)
            (folder / 'rules-sync.json').write_text(json.dumps(new))
            def run(*args):
                if args[:2] == ('git', 'fetch'): return ''
                if args[-1].endswith('.rules-sync.json'): return json.dumps(old)
                return doc
            with patch.object(Path, 'home', return_value=home), \
                 patch.object(client.subprocess, 'run', side_effect=FileNotFoundError), \
                 patch.object(client, 'run', side_effect=run):
                with self.assertRaises(ValueError): client.refresh()
            self.assertEqual(json.loads((folder / 'rules-sync.json').read_text())['commit'], 'b'*40)
            self.assertEqual((folder / 'AGENTS.md').read_text(), doc)

if __name__ == '__main__':
    unittest.main()
