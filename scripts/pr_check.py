"""Advisory review of a pull request that changes RULES.md.

It labels and comments when the change touches the fixed rules (money,
contacting people, access, medication) or when RULES.md is over Codex's
default 32 KiB instruction limit. It never blocks: agents merge every rule
change, and the merging agent tells Steve what the check flagged.
"""
import difflib
import json
import os
import re
import subprocess
import sys
from urllib.parse import quote

LIMIT = 32 * 1024
MARKER = '<!-- rules-review -->'
FIXED_LABEL = 'fixed rules'
SIZE_LABEL = 'rules over 32 KiB'

# Any change inside these `##` sections counts as touching a fixed rule.
FIXED_SECTIONS = ('Keep everything at $0',)

# Changed lines anywhere else count when they mention one of these topics.
FIXED_TOPICS = {
    'money': r'\$\d|\bcosts?\b|\bpaid\b|\bpay(s|ing|ment|ments)?\b|\bbilling\b|\bspend(ing)?\b'
             r'|\bprices?\b|\bfree (tier|plan)s?\b|\boverages?\b|\bsubscriptions?\b|\bbudgets?\b',
    'contacting people': r'\be-?mail|\bcontact(s|ing)?\b|\bon my behalf\b|\bSMS\b|\bWhatsApp\b'
                         r'|\bsend(s|ing)? (a |an |the )?(message|text|reply|invite)'
                         r'|\bmessag(e|ing) (someone|people|anyone)',
    'access': r'\bpasswords?\b|\b2FA\b|\btokens?\b|\bcredentials?\b|\bsecrets?\b|\bAPI keys?\b'
              r'|\bpermissions?\b|\bsign-?ins?\b|\blog-?ins?\b|\bvisibility\b'
              r'|\b(public|private) repo|\b(write|read|push) access\b',
    'medication': r'\bmedic|\bdos(e|es|age)\b|\bprescri|\bpills?\b|\bsupplements?\b',
}


def section_of_each_line(text):
    """The `##` section title each line belongs to ('' before the first)."""
    current, result = '', []
    for line in text.splitlines():
        if line.startswith('## '):
            current = line[3:].strip()
        result.append(current)
    return result


def changed_lines(base, head):
    """(section, line) for every line the change removes, adds or rewrites."""
    old, new = base.splitlines(), head.splitlines()
    old_sections, new_sections = section_of_each_line(base), section_of_each_line(head)
    changed = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if tag == 'equal':
            continue
        changed += [(old_sections[i], old[i]) for i in range(i1, i2)]
        changed += [(new_sections[j], new[j]) for j in range(j1, j2)]
    return [(section, line) for section, line in changed if line.strip()]


def review(base, head):
    """What the change touches: fixed-rule reasons, and the new size."""
    reasons = []
    changed = changed_lines(base, head)
    for name in FIXED_SECTIONS:
        if any(section == name or line == '## ' + name for section, line in changed):
            reasons.append(f'the "{name}" section')
    for topic, pattern in FIXED_TOPICS.items():
        if any(re.search(pattern, line, re.IGNORECASE) for _, line in changed):
            reasons.append(f'lines about {topic}')
    size = len(head.encode())
    return {'fixed': reasons, 'size': size, 'over': size > LIMIT}


def comment_body(result):
    """The advisory comment, or None when there is nothing to flag."""
    parts = []
    if result['fixed']:
        parts.append('**This change touches the fixed rules:** ' + '; '.join(result['fixed'])
                     + '. Check that Steve asked for exactly this, in his own words.')
    if result['over']:
        parts.append(f'**`RULES.md` is {result["size"]:,} bytes, over Codex\'s default limit of '
                     f'{LIMIT:,}.** Codex may drop part of the instructions unless '
                     '`project_doc_max_bytes` is raised.')
    if not parts:
        return None
    return '\n\n'.join([MARKER, *parts, 'This check never blocks the merge. '
                        'The merging agent tells Steve what was flagged.'])


def gh(*args, check=True):
    return subprocess.run(['gh', *args], check=check, capture_output=True, text=True).stdout


def main():
    repo, number = os.environ['GITHUB_REPOSITORY'], os.environ['PR']
    base_sha = os.environ.get('BASE') or 'HEAD^1'
    shown = subprocess.run(['git', 'show', f'{base_sha}:RULES.md'], capture_output=True, text=True)
    base = shown.stdout if shown.returncode == 0 else ''
    with open('RULES.md', encoding='utf-8') as handle:
        result = review(base, handle.read())
    print(json.dumps(result, indent=2))

    # Adding a label through the REST API creates it when the repo lacks it.
    for label, wanted in ((FIXED_LABEL, bool(result['fixed'])), (SIZE_LABEL, result['over'])):
        if wanted:
            gh('api', '-X', 'POST', f'repos/{repo}/issues/{number}/labels', '-f', 'labels[]=' + label)
        else:
            gh('api', '-X', 'DELETE', f'repos/{repo}/issues/{number}/labels/{quote(label)}', check=False)

    body = comment_body(result)
    comments = json.loads(gh('api', f'repos/{repo}/issues/{number}/comments?per_page=100'))
    previous = next((c for c in comments if MARKER in c['body']), None)
    if previous:
        text = body or MARKER + '\n\nNothing is flagged on the current version of this change.'
        gh('api', '-X', 'PATCH', f'repos/{repo}/issues/comments/{previous["id"]}', '-f', 'body=' + text)
    elif body:
        gh('api', '-X', 'POST', f'repos/{repo}/issues/{number}/comments', '-f', 'body=' + body)


if __name__ == '__main__':
    sys.exit(main())
