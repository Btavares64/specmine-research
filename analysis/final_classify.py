"""Path-based independent proxy; not content-verified ground truth. Run from repo root."""
import csv,json,re
from pathlib import Path
from collections import Counter
R=Path('results')
EXT=set('c h cpp hpp cc cs razor go rs py sh bash bats ps1 js jsx ts tsx mjs mts dart java kt ex exs heex qml css html erb proto tsp tf rb php swift sql'.split())
def classify(path):
 p=path.lower(); parts=p.split('/'); name=parts[-1]; ext=name.rsplit('.',1)[-1]
 specroot=p.startswith(('openspec/changes/','openspec/specs/','specs/','.moai/specs/'))
 if specroot and ext=='md' and (name in {'spec.md','proposal.md','design.md','plan.md','tasks.md','requirements.md','acceptance.md','data-model.md'} or '/contracts/' in p or re.search(r'(?:^|[-_])(spec|requirements|plan|tasks|design)\.md$',name)) and not any(x in parts for x in ('templates','fixtures','testdata')): return 'spec'
 if ext in EXT or p in ('gaia/cli/gaia','gaia/cli/gaia-maintainer'): return 'code'
 return 'other'
def flags(files):
 return {classify(p) for f in files for p in (f['filename'],f.get('previous_filename')) if p}
def write(name,rows):
 with (R/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
rows=[]; audit=[]; timing=[]
for s in csv.DictReader((R/'validation_sample.csv').open()):
 sid=int(s['sample_id']); d=json.loads((R/'github_evidence'/f'{sid:02}.json').read_text()); ok=d['status']=='complete'; pred=s['predicted_cochange']=='True'; fs=flags(d.get('files',[])); obs={'spec','code'}<=fs
 rows.append(dict(sample_id=sid,repo=s['repo_name'],pr=s['pr_number'],stratum=s['stratum'],weight=s['sampling_weight'],predicted=pred,observed=obs if ok else '',spec='spec' in fs if ok else '',code='code' in fs if ok else '',disagreement=pred!=obs if ok else '',status='path_review' if ok else 'unresolved'))
 for f in d.get('files',[]): audit.append(dict(sample_id=sid,path=f['filename'],previous_path=f.get('previous_filename'),classification=classify(f['filename']),previous_classification=classify(f['previous_filename']) if f.get('previous_filename') else ''))
 expected={c['sha']:c for c in d.get('commits',[])}; actual={}
 for p in (R/'commit_evidence').glob(f'{sid:02}_*.json'):
  c=json.loads(p.read_text()); actual[c['sha']]=c
 valid=ok and bool(expected) and expected.keys()==actual.keys() and all(c['status']=='complete' and c['repo']==d['repo'] and c['pr']==d['pr'] and c['parents']==expected[k]['parents'] for k,c in actual.items())
 label='unresolved'; a=set(); b=set()
 if valid:
  a={k for k,c in actual.items() if 'spec' in flags(c['files'])}; b={k for k,c in actual.items() if 'code' in flags(c['files'])}
  def ancestors(k):
   seen=set(); stack=list(actual[k]['parents'])
   while stack:
    x=stack.pop()
    if x in actual and x not in seen: seen.add(x); stack.extend(actual[x]['parents'])
   return seen
  if not obs: label='not_net_cochange'
  elif not a or not b: label='unresolved'
  else:
   rel=set()
   for x in a:
    for y in b:
     rel.add('same_commit' if x==y else 'before' if x in ancestors(y) else 'after' if y in ancestors(x) else 'incomparable')
   label='unresolved_order' if 'incomparable' in rel else next(iter(rel)) if len(rel)==1 else 'mixed'
 timing.append(dict(sample_id=sid,repo=s['repo_name'],pr=s['pr_number'],membership_verified=valid,expected_commits=len(expected),retrieved_commits=len(actual),spec_commits=len(a),code_commits=len(b),timing=label))
write('path_validation.csv',rows);write('path_audit.csv',audit);write('verified_timing.csv',timing)
print('Validation',Counter((r['stratum'],str(r['disagreement'])) for r in rows));print('Timing',Counter(r['timing'] for r in timing));print('Membership',sum(r['membership_verified'] for r in timing),sum(r['retrieved_commits'] for r in timing));print('Disagreements',[(r['sample_id'],r['predicted'],r['observed']) for r in rows if r['disagreement'] is True])
