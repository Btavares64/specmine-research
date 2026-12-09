"""Fetch file lists for commits verified by the sampled PR commit endpoints."""
import json
import subprocess
from pathlib import Path
from datetime import datetime, timezone

out = Path('results/commit_evidence')
out.mkdir(parents=True, exist_ok=True)

def fetch(repo, sha):
    p = subprocess.run(['gh', 'api', f'repos/{repo}/commits/{sha}?per_page=100', '--paginate'], capture_output=True, text=True, check=True, timeout=180)
    decoder = json.JSONDecoder()
    remaining = p.stdout.strip()
    files = []
    pages = 0
    while remaining:
        page, offset = decoder.raw_decode(remaining)
        remaining = remaining[offset:].lstrip()
        if page['sha'] != sha or not isinstance(page['files'], list):
            raise ValueError('Unexpected commit response')
        files.extend({k: f.get(k) for k in ('filename','previous_filename','status','additions','deletions')} for f in page['files'])
        pages += 1
    if not pages:
        raise ValueError('Empty response')
    # GitHub caps commit file lists at 3000 files; treat the cap conservatively.
    complete = len(files) < 3000 and len({f['filename'] for f in files}) == len(files)
    return files, pages, complete

for path in sorted(Path('results/github_evidence').glob('*.json')):
    pr = json.loads(path.read_text())
    if pr['status'] != 'complete':
        continue
    repo = pr['repo']
    sid = pr['sample_id']
    for i, commit in enumerate(pr['commits'], 1):
        sha = commit['sha']
        dest = out / f'{sid:02d}_{sha}.json'
        if dest.exists():
            old = json.loads(dest.read_text())
            if old.get('status') == 'complete' and old.get('repo') == repo and old.get('sha') == sha:
                continue
        record = dict(sample_id=sid, repo=repo, pr=pr['pr'], sha=sha, parents=commit['parents'], committed_at=commit['committed_at'], retrieved_at=datetime.now(timezone.utc).isoformat())
        try:
            files, pages, complete = fetch(repo, sha)
            record.update(files=files, pages=pages, status='complete' if complete else 'incomplete')
        except (subprocess.SubprocessError, ValueError, KeyError, TypeError) as e:
            record.update(status='error', error=str(e)+'\n'+(getattr(e,'stderr','') or ''))
        dest.write_text(json.dumps(record, indent=2))
        print(f'PR sample {sid}/48 commit {i}/{len(pr["commits"])}: {record["status"]}', flush=True)

from collections import Counter
print('Commit retrieval summary:', dict(Counter(json.loads(p.read_text())['status'] for p in out.glob('*.json'))))
