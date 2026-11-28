#!/usr/bin/env python3
"""Project-local client: validate generated rules, propose edits, refresh Mac copy."""
import argparse
import fcntl
import hashlib
import json
import re
import subprocess
import tempfile
import uuid
from pathlib import Path

SOURCE = 'stevemanone/agent-rules'
START, END = '<!-- shared-rules:start -->', '<!-- shared-rules:end -->'
ROOT = Path(__file__).resolve().parents[1]
LEGACY_SHA256 = '4da4d58fdd5285cf2f9a7b81f22ab88f1464e12ed66d65d868d57dc606b003cd'


def run(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True).strip()


def extract(text):
    if text.count(START) != 1 or text.count(END) != 1:
        raise ValueError('Expected exactly one shared rules section')
    return text.split(START)[1].split(END)[0].strip() + '\n'


def hash_text(text):
    return hashlib.sha256(text.encode()).hexdigest()


def verify(text, lock):
    rules = extract(text)
    if lock.get('source') != SOURCE or hash_text(rules) != lock.get('sha256'):
        raise ValueError('Generated rules were edited; preserve changes as a proposal')
    if not re.fullmatch('[0-9a-f]{40}', lock.get('commit', '')):
        raise ValueError('Invalid source commit')
    if not isinstance(lock.get('ancestors'), list):
        raise ValueError('Missing source ancestry')
    return rules


def read_current():
    lock = json.loads((ROOT / '.rules-sync.json').read_text())
    return verify((ROOT / 'AGENTS.md').read_text(), lock), lock


def refresh(adopt=False):
    folder = Path.home() / '.codex'
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / 'rules-refresh.lock').open('w') as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        _refresh(adopt)


def _refresh(adopt=False):
    # No persistent daemon. Only invoked during an active local agent session.
    candidate = None
    try:
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(['gh', 'repo', 'clone', SOURCE, d, '--', '--quiet'],
                           check=True, capture_output=True, text=True)
            sha = subprocess.check_output(['git', '-C', d, 'log', '-1', '--format=%H', 'HEAD', '--', 'RULES.md', 'scripts/rules-client.py'], text=True).strip()
            ancestors = subprocess.check_output(['git', '-C', d, 'log', '--full-history', '--format=%H', sha, '--', 'RULES.md', 'scripts/rules-client.py'], text=True).splitlines()[1:]
            rules = (Path(d) / 'RULES.md').read_text()
            if rules != rules.strip() + '\n' or not rules.startswith('Shared rules version: ') or START in rules or END in rules:
                raise ValueError('Invalid canonical rules; preserving local copy')
            candidate = (rules, {'source': SOURCE, 'commit': sha, 'sha256': hash_text(rules), 'ancestors': ancestors})
    except (subprocess.CalledProcessError, FileNotFoundError):
        print('Central source unavailable; checking distributed origin/main copy.')
        run('git', 'fetch', 'origin', 'main')
        lock = json.loads(run('git', 'show', 'origin/main:.rules-sync.json'))
        candidate = (verify(run('git', 'show', 'origin/main:AGENTS.md'), lock), lock)
    rules, lock = candidate
    folder = Path.home() / '.codex'
    dest, lockfile = folder / 'AGENTS.md', folder / 'rules-sync.json'
    old_text = dest.read_text() if dest.exists() else ''
    if lockfile.exists():
        old = json.loads(lockfile.read_text())
        verify(old_text, old)
        if old['commit'] == lock['commit']:
            if old['sha256'] != lock['sha256']:
                raise ValueError('Same revision with different contents')
            print('Local shared rules are current:', lock['commit'])
            return
        if old['commit'] not in lock['ancestors']:
            raise ValueError('Cannot prove refresh is newer; keeping existing local rules')
    elif old_text and not (adopt and hash_text(extract(old_text)) == LEGACY_SHA256):
        raise ValueError('Existing local rules have no lock; reconcile before first installation')
    if old_text:
        before = old_text.split(START)[0]
        after = old_text.split(END)[1]
    else:
        before, after = '', '\n'
    updated = before + START + '\n' + rules.rstrip() + '\n' + END + after
    folder.mkdir(parents=True, exist_ok=True)
    # Keep a recovery pair. Each replace is atomic; mismatched pairs fail closed.
    if dest.exists():
        (folder / 'AGENTS.md.before-rules-refresh').write_text(old_text)
        if lockfile.exists():
            (folder / 'rules-sync.before-refresh.json').write_text(lockfile.read_text())
    for path, value in [(dest, updated), (lockfile, json.dumps(lock, indent=2) + '\n')]:
        with tempfile.NamedTemporaryFile(mode='w', dir=folder, delete=False) as handle:
            handle.write(value)
            temp = Path(handle.name)
        temp.replace(path)
    print('Refreshed local shared rules:', lock['commit'], 'Reread ~/.codex/AGENTS.md now.')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['check', 'propose', 'refresh', 'adopt'])
    parser.add_argument('--edited', type=Path)
    parser.add_argument('--base')
    args = parser.parse_args()
    if args.command in ('refresh', 'adopt'):
        refresh(adopt=args.command == 'adopt')
        return
    current, lock = read_current()
    if args.command == 'check':
        if lock.get('client_sha256') and lock['client_sha256'] != hash_text(Path(__file__).read_text()):
            raise ValueError('Generated client differs from its lock')
        if args.base:
            if not re.fullmatch('[0-9a-f]{40}', args.base):
                raise ValueError('Invalid base commit')
            result = subprocess.run(['git', 'show', f'{args.base}:.rules-sync.json'], cwd=ROOT, capture_output=True, text=True)
            if result.returncode == 0:
                old = json.loads(result.stdout)
                if old['commit'] != lock['commit'] and old['commit'] not in lock['ancestors']:
                    raise ValueError('PR would roll back or replace unrelated rules')
                if old['commit'] == lock['commit'] and old['sha256'] != lock['sha256']:
                    raise ValueError('Same source revision cannot change rule contents')
        print('Generated shared rules match their lock:', lock['commit'])
        return
    if args.edited is None:
        parser.error('propose needs --edited <file> containing only shared rule text')
    edited = args.edited.read_text()
    if START in edited:
        edited = extract(edited)
    edited = edited.strip() + '\n'
    if not edited.startswith('Shared rules version: ') or END in edited or len(edited.encode()) > 200_000:
        raise ValueError('Invalid proposed rules')
    if edited == current:
        raise ValueError('No rule change')
    folder = ROOT / '.rules-proposals'
    folder.mkdir(exist_ok=True)
    path = folder / (uuid.uuid4().hex + '.json')
    path.write_text(json.dumps({'base': lock['commit'], 'rules': edited}, indent=2) + '\n')
    print('Commit this proposal through the normal project PR process:', path.relative_to(ROOT))


if __name__ == '__main__':
    main()
