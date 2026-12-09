"""Retrieve paginated GitHub evidence for the fixed validation sample."""
import csv
import json
import subprocess
from pathlib import Path
from datetime import datetime, timezone

OUT = Path('results/github_evidence')
OUT.mkdir(parents=True, exist_ok=True)

def fetch(endpoint, paginated=False):
    cmd = ['gh', 'api', endpoint]

    if paginated:
        cmd.append('--paginate')

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        check=True,
        timeout=180
    )

    if not paginated:
        return json.loads(result.stdout)

    decoder = json.JSONDecoder()
    remaining = result.stdout.strip()
    items = []

    while remaining:
        page, offset = decoder.raw_decode(remaining)

        if not isinstance(page, list):
            raise ValueError("Expected a JSON array")

        items.extend(page)
        remaining = remaining[offset:].lstrip()

    return items


with open('results/validation_sample.csv', newline='') as f:
    sample = list(csv.DictReader(f))

for row in sample:
    sid = int(row['sample_id'])
    path = OUT / f'{sid:02d}.json'
    if path.exists():
        old = json.loads(path.read_text())
        if old.get('status') == 'complete' and old.get('repo') == row['repo_name'] and old.get('pr') == int(row['pr_number']):
            print(f'{sid}: cached', flush=True)
            continue
    repo, pr = row['repo_name'], int(row['pr_number'])
    base = f'repos/{repo}/pulls/{pr}'
    record = {'sample_id': sid, 'repo': repo, 'pr': pr, 'retrieved_at': datetime.now(timezone.utc).isoformat()}
    try:
        meta = fetch(base)
        record['metadata'] = {k: meta[k] for k in ['state','merged_at','changed_files','commits']}
        record['metadata']['head_sha'] = meta['head']['sha']
        files = fetch(base + '/files?per_page=100', True)
        record['files'] = [{k: f.get(k) for k in ['filename','previous_filename','status','additions','deletions']} for f in files]
        commits = fetch(base + '/commits?per_page=100', True)
        record['commits'] = [{'sha': c['sha'], 'parents': [p['sha'] for p in c['parents']], 'committed_at': c['commit']['committer']['date']} for c in commits]
        after = fetch(base)
        record['files_complete'] = len(files) == meta['changed_files']
        record['commits_complete'] = len(commits) == meta['commits'] and len({c['sha'] for c in commits}) == len(commits)
        record['stable_head'] = after['head']['sha'] == meta['head']['sha']
        record['status'] = 'complete' if all(record[k] for k in ['files_complete','commits_complete','stable_head']) else 'incomplete'
    except (subprocess.SubprocessError, ValueError, KeyError) as e:
        record['status'] = 'error'
        record['error'] = str(e) + '\n' + (getattr(e, 'stderr', '') or '')
    path.write_text(json.dumps(record, indent=2))
    print(f'{sid}/48 {repo} #{pr}: {record["status"]}', flush=True)

print('Evidence saved in', OUT)
