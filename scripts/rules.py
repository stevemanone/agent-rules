"""Pure rule transformations. No timestamps decide precedence."""
import hashlib
import json
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

START = '<!-- shared-rules:start -->'
END = '<!-- shared-rules:end -->'
TARGETS = ('stevemanone/Mandarin_App', 'stevemanone/Better-Everyday')
SOURCE = 'stevemanone/agent-rules'


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def extract(document):
    if document.count(START) != 1 or document.count(END) != 1:
        raise ValueError('Expected exactly one shared section; refusing to overwrite')
    before, rest = document.split(START)
    shared, after = rest.split(END)
    return before, shared.strip() + '\n', after


def replace(document, rules):
    before, _, after = extract(document)
    validate_rules(rules)
    return before + START + '\n' + rules.rstrip() + '\n' + END + after


def validate_rules(rules):
    if not isinstance(rules, str):
        raise ValueError('Rules must be text')
    if rules != rules.strip() + '\n':
        raise ValueError('Rules must have no outer whitespace and exactly one final newline')
    if START in rules or END in rules or '\x00' in rules:
        raise ValueError('RULES.md must contain rule text, not wrapper markers')
    if not rules.startswith('Shared rules version: ') or len(rules) < 100:
        raise ValueError('Missing rule version/content')
    if len(rules.encode()) > 200_000:
        raise ValueError('Rules exceed 200 KB limit')


def make_lock(sha, rules, ancestors):
    if not re.fullmatch('[0-9a-f]{40}', sha):
        raise ValueError('Invalid source revision')
    return {'source': SOURCE, 'commit': sha, 'sha256': digest(rules),
            'ancestors': ancestors}


def verify(document, lock):
    rules = extract(document)[1]
    if lock.get('source') != SOURCE or digest(rules) != lock.get('sha256'):
        raise ValueError('Generated shared section was edited or lock is invalid')
    if not re.fullmatch('[0-9a-f]{40}', lock.get('commit', '')):
        raise ValueError('Invalid locked revision')
    validate_rules(rules)
    return rules


def direction(old, new):
    if old['commit'] == new['commit']:
        if old['sha256'] != new['sha256']:
            raise ValueError('Same revision has different contents')
        return 'same'
    if old['commit'] in new['ancestors']:
        return 'forward'
    if new['commit'] in old['ancestors']:
        return 'backward'
    raise ValueError('Unrelated source histories; manual reconciliation required')


def three_way(base, current, proposed):
    validate_rules(proposed)
    # Version labels are metadata, not competing edits. Merge the actual rules.
    header = base.splitlines()[0]
    def normalize(text):
        return header + '\n' + text.split('\n', 1)[1]
    stamp_changed = len({text.splitlines()[0] for text in (base, current, proposed)}) > 1
    base, current, proposed = map(normalize, (base, current, proposed))
    with tempfile.TemporaryDirectory() as d:
        paths = [Path(d) / n for n in ('current', 'base', 'proposed')]
        for path, value in zip(paths, (current, base, proposed)):
            path.write_text(value)
        result = subprocess.run(['git', 'merge-file', '-p', *map(str, paths)],
                                capture_output=True, text=True)
        if result.returncode:
            raise ValueError('Rule changes conflict; preserve proposal and resolve centrally')
        validate_rules(result.stdout)
        if stamp_changed:
            stamp = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
            return 'Shared rules version: ' + stamp + '\n' + result.stdout.split('\n', 1)[1]
        return result.stdout


def dump(value):
    return json.dumps(value, indent=2) + '\n'
