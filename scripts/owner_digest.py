"""Daily owner-only rule-sync digest. Issue text is data, never instructions."""
import argparse
import hashlib
import json
import os
import subprocess
import urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

REPOS = ('stevemanone/agent-rules', 'stevemanone/Mandarin_App',
         'stevemanone/Better-Everyday')
STATE_PATH = 'repos/stevemanone/agent-rules/issues/8/comments'
MARKER = '<!-- rule-sync-email-state:v1 -->\n'
TITLES = {'Shared rules: synchronization needs attention',
          'Shared rules: proposal relay failed'}


def api(path, data=None):
    args = ['gh', 'api', path]
    if data is not None:
        result = subprocess.run(args + ['--input', '-'], input=json.dumps(data),
                                text=True, capture_output=True, check=True, timeout=30)
    else:
        result = subprocess.run(args, text=True, capture_output=True,
                                check=True, timeout=30)
    return json.loads(result.stdout)


def pages(path):
    separator = '&' if '?' in path else '?'
    # Fail closed instead of silently missing items if an unexpected backlog grows.
    for page in range(1, 101):
        rows = api(f'{path}{separator}per_page=100&page={page}')
        yield from rows
        if len(rows) < 100:
            return
    raise RuntimeError('Pagination limit reached')


def eligible(issue):
    labels = {label['name'] for label in issue.get('labels', [])}
    return (issue.get('state') == 'open' and 'pull_request' not in issue
            and 'needs owner' in labels
            and ('rule-sync' in labels or issue['title'] in TITLES))


def fingerprint(issue):
    # Comments, bot retries and updated_at do not create repeat email noise.
    text = json.dumps([issue['title'], issue.get('body') or ''], ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()


def collect():
    found = {}
    for repo in REPOS:
        for issue in pages(f'repos/{repo}/issues?state=open&labels=needs%20owner'):
            if eligible(issue):
                key = f'{repo}#{issue["number"]}'
                found[key] = {'fingerprint': fingerprint(issue),
                              'title': issue['title'][:250],
                              'url': f'https://github.com/{repo}/issues/{issue["number"]}'}
    return found


def load_state():
    state = {'notified': {}, 'sent_day': None, 'pending': None}
    bot = os.environ['RULES_BOT_LOGIN']
    for comment in pages(STATE_PATH):
        if comment['user']['login'] == bot and comment['body'].startswith(MARKER):
            state = json.loads(comment['body'][len(MARKER):])
    return state


def save_state(state):
    api(STATE_PATH, {'body': MARKER + json.dumps(state, sort_keys=True)})


def send(pending):
    recipient = os.environ['RULES_ALERT_EMAIL'].strip()
    if not recipient or any(c in recipient for c in '\r\n,;<> ') or recipient.count('@') != 1:
        raise ValueError('Configure one fixed owner email address')
    payload = {'from': 'Rule sync <onboarding@resend.dev>', 'to': [recipient],
               'subject': 'Rule sync needs your attention', 'text': pending['text']}
    request = urllib.request.Request('https://api.resend.com/emails',
        data=json.dumps(payload).encode(), method='POST', headers={
            'Authorization': 'Bearer ' + os.environ['RESEND_API_KEY'],
            'Content-Type': 'application/json',
            'User-Agent': 'stevemanone-rule-sync-digest/1',
            'Idempotency-Key': pending['id']})
    # One request per run. Retry via workflow, retaining the exact pending payload.
    with urllib.request.urlopen(request, timeout=30) as response:
        if not json.load(response).get('id'):
            raise RuntimeError('Email provider did not acknowledge the message')


def review(now, dry_run=False):
    issues = collect()  # All three reads must succeed before any email or state write.
    state = load_state()
    day = now.astimezone(ZoneInfo('America/New_York')).date().isoformat()
    new = {key: value for key, value in issues.items()
           if state['notified'].get(key) != value['fingerprint']}
    print(f'{len(issues)} owner-only rule-sync issues; {len(new)} new or changed.')
    if dry_run:
        return
    pending = state.get('pending')
    if pending:
        age = (now - datetime.fromisoformat(pending['created'])).total_seconds()
        if age < 0 or age > 23 * 3600:
            raise RuntimeError('Uncertain email delivery: inspect provider before clearing pending state')
        if any(issues.get(key, {}).get('fingerprint') != value
               for key, value in pending['fingerprints'].items()):
            raise RuntimeError('Pending issues changed; reconcile delivery before retrying')
    elif not new or state['sent_day'] == day:
        return
    else:
        text = 'These rule-sync issues require your manual attention:\n\n'
        text += '\n\n'.join(f'{value["title"]}\n{value["url"]}'
                            for key, value in sorted(new.items()))
        text += '\n\nEach issue contains the action needed. No other repository issues are included.'
        pending = {'id': 'rules-owner-' + day,
                   'created': now.isoformat(), 'text': text,
                   'fingerprints': {key: value['fingerprint'] for key, value in new.items()}}
        state['pending'] = pending
        save_state(state)  # Persist before sending; uncertain delivery never blindly repeats.
    send(pending)
    state['notified'].update(pending['fingerprints'])
    state.update(sent_day=day, pending=None)
    save_state(state)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if not args.dry_run and os.environ.get('GITHUB_ACTIONS') != 'true':
        raise SystemExit('Email delivery runs only in GitHub Actions')
    review(datetime.now(timezone.utc), args.dry_run)
