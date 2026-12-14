"""Advisory size check for a pull request that changes RULES.md.

It labels and comments when RULES.md is over Codex's default 32 KiB
instruction limit. It never blocks: agents merge every rule change, and the
merging agent tells Steve what the check flagged.
"""
import json
import os
import subprocess
import sys
from urllib.parse import quote

LIMIT = 32 * 1024
MARKER = '<!-- rules-review -->'
SIZE_LABEL = 'rules over 32 KiB'


def review(rules):
    """The size of the rules in bytes, and whether it is over the limit."""
    size = len(rules.encode())
    return {'size': size, 'over': size > LIMIT}


def comment_body(result):
    """The advisory comment, or None when there is nothing to flag."""
    if not result['over']:
        return None
    return (f'{MARKER}\n\n**`RULES.md` is {result["size"]:,} bytes, over Codex\'s default limit of '
            f'{LIMIT:,}.** Codex may drop part of the instructions unless `project_doc_max_bytes` '
            'is raised.\n\nThis check never blocks the merge. The merging agent tells Steve.')


def gh(*args, check=True):
    return subprocess.run(['gh', *args], check=check, capture_output=True, text=True).stdout


def main():
    repo, number = os.environ['GITHUB_REPOSITORY'], os.environ['PR']
    with open('RULES.md', encoding='utf-8') as handle:
        result = review(handle.read())
    print(json.dumps(result))

    # Adding a label through the REST API creates it when the repo lacks it.
    if result['over']:
        gh('api', '-X', 'POST', f'repos/{repo}/issues/{number}/labels', '-f', 'labels[]=' + SIZE_LABEL)
    else:
        gh('api', '-X', 'DELETE', f'repos/{repo}/issues/{number}/labels/{quote(SIZE_LABEL)}', check=False)

    body = comment_body(result)
    comments = json.loads(gh('api', f'repos/{repo}/issues/{number}/comments?per_page=100'))
    previous = next((c for c in comments if MARKER in c['body']), None)
    if previous:
        text = body or MARKER + '\n\n`RULES.md` is back under the limit.'
        gh('api', '-X', 'PATCH', f'repos/{repo}/issues/comments/{previous["id"]}', '-f', 'body=' + text)
    elif body:
        gh('api', '-X', 'POST', f'repos/{repo}/issues/{number}/comments', '-f', 'body=' + body)


if __name__ == '__main__':
    sys.exit(main())
