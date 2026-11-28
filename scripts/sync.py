"""Runs only in trusted central Actions. App token has access to three repos."""
import base64
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path
from rules import (SOURCE, TARGETS, digest, dump, extract, make_lock, replace,
                   three_way, verify, direction)

ROOT = Path(__file__).resolve().parents[1]


def run(*args, cwd=ROOT):
    return subprocess.check_output(args, cwd=cwd, text=True).strip()


def api(path, data=None, method=None):
    args = ['gh', 'api', path]
    if method:
        args += ['--method', method]
    if data is not None:
        result = subprocess.run(args + ['--input', '-'], input=json.dumps(data),
                                text=True, capture_output=True, check=True)
        return json.loads(result.stdout) if result.stdout else None
    result = run(*args)
    return json.loads(result) if result else None


def source_at(sha):
    # Only revisions in canonical history can be proposal bases.
    run('git', 'merge-base', '--is-ancestor', sha, 'origin/main')
    return run('git', 'show', f'{sha}:RULES.md') + '\n'


def revision():
    run('git', 'fetch', 'origin', 'main')
    sha = run('git', 'rev-parse', 'origin/main')
    rules = source_at(sha)
    ancestors = run('git', 'rev-list', sha).splitlines()[1:]
    return sha, rules, make_lock(sha, rules, ancestors)


def clone(repo, directory):
    run('gh', 'repo', 'clone', repo, str(directory), '--', '--quiet')
    run('git', 'config', 'user.name', 'Shared rules automation', cwd=directory)
    run('git', 'config', 'user.email', 'rules@users.noreply.github.com', cwd=directory)


def merge_pr(repo, branch, head, title, body, required_check):
    existing = api(f'repos/{repo}/pulls?state=all&head=stevemanone:{branch}')
    if existing:
        pr = existing[0]
        if pr.get('merged_at'):
            return pr['html_url']
        if pr['state'] != 'open' or pr['head']['sha'] != head:
            raise ValueError('Existing delivery branch/PR differs; inspect before retrying')
    else:
        pr = api(f'repos/{repo}/pulls', {'title': title, 'body': body,
                                        'head': branch, 'base': 'main'})
    # Wait for the named lightweight check, never infer success from no checks.
    for _ in range(36):
        checks = api(f'repos/{repo}/commits/{head}/check-runs?per_page=100')['check_runs']
        named = [c for c in checks if c['name'] == required_check]
        if named and all(c['status'] == 'completed' for c in named):
            if any(c['conclusion'] != 'success' for c in named):
                raise ValueError(f'Check failed: {pr["html_url"]}')
            failures = [c for c in checks if c['conclusion'] in ('failure', 'timed_out', 'action_required')]
            pending = [c for c in checks if c['status'] != 'completed']
            statuses = api(f'repos/{repo}/commits/{head}/status')
            if failures or statuses['state'] in ('failure', 'error'):
                raise ValueError(f'Other check failed: {pr["html_url"]}')
            if not pending and (not statuses['statuses'] or statuses['state'] == 'success'):
                result = api(f'repos/{repo}/pulls/{pr["number"]}/merge', {
                    'sha': head, 'merge_method': 'merge', 'commit_title': title,
                    'commit_message': body})
                if not result.get('merged'):
                    raise ValueError(f'Could not merge {pr["html_url"]}')
                print(pr['html_url'])
                return pr['html_url']
        time.sleep(5)
    raise ValueError(f'Checks did not finish in 3 minutes: {pr["html_url"]}; retry after inspecting')


def commit_and_pr(repo, directory, branch, files, title, body, check):
    run('git', 'add', '--', *files, cwd=directory)
    if not run('git', 'diff', '--cached', '--name-only', cwd=directory):
        return
    run('git', 'commit', '-m', title, '-m', body, cwd=directory)
    head = run('git', 'rev-parse', 'HEAD', cwd=directory)
    # No force pushes: divergent or stale branch updates stop for inspection.
    run('git', 'push', 'origin', f'HEAD:refs/heads/{branch}', cwd=directory)
    return merge_pr(repo, branch, head, title, body, check)


def distribute():
    sha, rules, lock = revision()
    errors = []
    for repo in TARGETS:
        try:
            with tempfile.TemporaryDirectory() as d:
                target = Path(d) / 'target'
                clone(repo, target)
                document = (target / 'AGENTS.md').read_text()
                old_lock = json.loads((target / '.rules-sync.json').read_text())
                verify(document, old_lock)
                if direction(old_lock, lock) in ('same', 'backward'):
                    continue
                # Verify provenance against central Git, not merely a self-consistent checksum.
                if digest(source_at(old_lock['commit'])) != old_lock['sha256']:
                    raise ValueError(f'Invalid source lock in {repo}')
                branch = f'rules-sync/{sha}'
                # Retry a previously-created delivery without rebuilding its commit.
                prior = api(f'repos/{repo}/pulls?state=open&head=stevemanone:{branch}')
                if prior:
                    merge_pr(repo, branch, prior[0]['head']['sha'], 'Update shared agent rules',
                             f'Distribute authoritative rules from {SOURCE}@{sha}.\n\nOnly the generated shared section and lock change; project instructions stay intact.',
                             'rules-check')
                    continue
                run('git', 'switch', '-c', branch, cwd=target)
                (target / 'AGENTS.md').write_text(replace(document, rules))
                (target / '.rules-sync.json').write_text(dump(lock))
                commit_and_pr(repo, target, branch, ['AGENTS.md', '.rules-sync.json'],
                              'Update shared agent rules',
                              f'Distribute authoritative rules from {SOURCE}@{sha}.\n\nOnly the generated shared section and lock change; project instructions stay intact.',
                              'rules-check')
        except Exception as error:
            errors.append(f"{repo}: {type(error).__name__}: {error}")
    if errors:
        raise ValueError("; ".join(errors))


def proposals():
    # Scan both trusted main branches. Dispatch payloads never supply code, refs, or paths.
    for repo in TARGETS:
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / 'target'
            clone(repo, target)
            for file in sorted((target / '.rules-proposals').glob('*.json')):
                sha, current, _ = revision()
                receipt = f'processed/{repo.split("/")[1]}/{file.name}'
                exists = subprocess.run(['git', 'cat-file', '-e', f'origin/main:{receipt}'],
                                        cwd=ROOT, capture_output=True).returncode == 0
                if exists:
                    continue
                raw = file.read_text()
                if len(raw.encode()) > 250_000:
                    raise ValueError('Proposal too large')
                proposal = json.loads(raw)
                base = proposal['base']
                if not isinstance(base, str) or len(base) != 40 or any(c not in '0123456789abcdef' for c in base):
                    raise ValueError('Invalid proposal base')
                merged = three_way(source_at(base), current, proposal['rules'])
                ident = digest(repo + '/' + file.name + raw)
                branch = f'rules-proposal/{ident}'
                prior = api(f'repos/{SOURCE}/pulls?state=open&head=stevemanone:{branch}')
                if prior:
                    merge_pr(SOURCE, branch, prior[0]['head']['sha'], 'Apply proposed shared rule change',
                             f'Apply {repo}:{file.name} using a three-way merge against {base}.\n\nPreserve independent central edits and record the receipt to prevent replay.', 'rules-check')
                    continue
                # Central runner checkout is disposable, never Steve's working tree.
                run('git', 'switch', '-C', branch, 'origin/main')
                (ROOT / 'RULES.md').write_text(merged)
                (ROOT / receipt).parent.mkdir(parents=True, exist_ok=True)
                (ROOT / receipt).write_text(dump({'source': repo, 'proposal': file.name, 'sha256': digest(raw)}))
                commit_and_pr(SOURCE, ROOT, branch, ['RULES.md', receipt],
                              'Apply proposed shared rule change',
                              f'Apply {repo}:{file.name} using a three-way merge against {base}.\n\nPreserve independent central edits and record the receipt to prevent replay.', 'rules-check')


def report_failure(error):
    title = 'Shared rules: synchronization needs attention'
    issues = api(f'repos/{SOURCE}/issues?state=open&per_page=100')
    body = ('A shared rule change has not finished propagating. Existing copies were preserved.\n\n'
            f'Run: https://github.com/{SOURCE}/actions/runs/{os.environ.get("GITHUB_RUN_ID", "")}\n\n'
            '## Technical details\nInspect this run and open rules-sync/rules-proposal PRs. Resolve conflicts without discarding independent edits, then rerun Sync rules. '
            'Source: RULES.md; targets: Mandarin_App and Better-Everyday.\n\n'
            f'Failure type: {type(error).__name__}. See private run logs for details.')
    match = next((i for i in issues if i['title'] == title), None)
    if match:
        api(f'repos/{SOURCE}/issues/{match["number"]}/comments', {'body': body})
    else:
        api(f'repos/{SOURCE}/issues', {'title': title, 'body': body})


if __name__ == '__main__':
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise SystemExit('Distribution runs in GitHub Actions, never as a Mac background job')
    run('gh', 'auth', 'setup-git')
    run('git', 'config', 'user.name', 'Shared rules automation')
    run('git', 'config', 'user.email', 'rules@users.noreply.github.com')
    errors = []
    for operation in (proposals, distribute):
        try:
            operation()
        except Exception as error:
            report_failure(error)
            errors.append(f'{operation.__name__}: {type(error).__name__}: {error}')
    if errors:
        raise SystemExit('\n'.join(errors))
