"""Reproduce integrity checks and diagnose repeated PR file keys."""
import argparse
from pathlib import Path
import hashlib
import pandas as pd


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--data-dir', type=Path, default=Path('../specmine-official/data'))
    args = p.parse_args()
    out = Path('results'); out.mkdir(exist_ok=True)
    tables = {n: pd.read_parquet(args.data_dir / (n + '.parquet')) for n in ['pull_requests','pr_files','spec_files','spec_links','spec_file_commits']}
    prs, files, specs, links, commits = tables.values()
    key = ['repo_name','pr_number']
    tk = key + ['tool']
    fk = key + ['file_path']
    checks = []
    def record(name, value):
        checks.append({'check':name,'count':int(value)})
    def unmatched(child, parent, ck, pk):
        a = pd.MultiIndex.from_frame(child[ck]); b = pd.MultiIndex.from_frame(parent[pk])
        return (~a.isin(b)).sum()
    for name, df, cols in [('pull_requests',prs,tk),('pr_files',files,tk+['file_path']),('spec_files',specs,['file_url_sha16']),('spec_links',links,['spec_url_sha16']),('spec_file_commits',commits,['repo_name','commit_sha','file_url_sha16','file_path'])]:
        record(name+' rows',len(df))
        record(name+' rows with null or blank key', (df[cols].isna() | df[cols].astype(str).apply(lambda s:s.str.strip().eq(''))).any(axis=1).sum())
    record('PR file rows without PR parent (repo, PR)',unmatched(files,prs,key,key))
    record('PR file rows without tool-specific PR parent',unmatched(files,prs,tk,tk))
    record('Spec links without spec parent',unmatched(links,specs,['spec_url_sha16'],['file_url_sha16']))
    record('Spec commit rows without spec parent',unmatched(commits,specs,['file_url_sha16'],['file_url_sha16']))
    created=pd.to_datetime(prs.created_at,utc=True,errors='coerce',format='mixed')
    merged=pd.to_datetime(prs.merged_at,utc=True,errors='coerce',format='mixed')
    record('Unparseable or missing creation dates',created.isna().sum())
    record('Merged rows with unparseable or missing merge dates',(prs.is_merged.eq(1)&merged.isna()).sum())
    record('Rows merged before creation',merged.lt(created).sum())
    record('Extra PR rows by repo and PR',prs.duplicated(key).sum())
    record('Exact duplicate PR rows',prs.duplicated().sum())
    record('Extra file rows by repo, PR and path',files.duplicated(fk).sum())
    record('Extra file rows by repo, PR, path and tool',files.duplicated(fk+['tool']).sum())
    record('Exact duplicate file rows',files.duplicated().sum())
    repeated=files.loc[files.duplicated(fk,keep=False)]
    groups=repeated.groupby(fk).agg(rows=('tool','size'),tools=('tool','nunique'),spec_values=('is_spec','nunique'),code_values=('is_code','nunique'),status_values=('change_status','nunique'),addition_values=('additions','nunique'),deletion_values=('deletions','nunique')).reset_index()
    record('Distinct repeated file keys',len(groups))
    record('Repeated file keys spanning multiple tools',groups.tools.gt(1).sum())
    record('Repeated file keys with within-tool repetition',groups.rows.gt(groups.tools).sum())
    for col in ['spec_values','code_values','status_values','addition_values','deletion_values']:
        record('Repeated file keys with conflicting '+col,groups[col].gt(1).sum())
    groups.to_csv(out/'repeated_file_keys.csv',index=False)
    for col in ['is_spec','is_code']:
        record('File rows with nonbinary '+col,(~files[col].isin([0,1])).sum())
    record('File rows labeled both spec and code',(files.is_spec.eq(1)&files.is_code.eq(1)).sum())
    counts=files.groupby(tk).agg(observed_spec=('is_spec','sum'),observed_code=('is_code','sum'),observed_files=('file_path','size')).reset_index()
    comparison=prs[tk+['n_spec_files','n_code_files','n_files','files_status']].merge(counts,on=tk,how='left',indicator=True)
    record('PR rows without file records',comparison['_merge'].eq('left_only').sum())
    for a,b in [('n_spec_files','observed_spec'),('n_code_files','observed_code'),('n_files','observed_files')]:
        record('Matched PR rows with differing '+a,(comparison['_merge'].eq('both') & comparison[a].ne(comparison[b])).sum())
    comparison.to_csv(out/'pr_file_consistency.csv',index=False)
    summary=pd.DataFrame(checks); summary.to_csv(out/'data_quality.csv',index=False); print(summary.to_string(index=False))
    print('\nPR file retrieval statuses:\n',prs.files_status.value_counts(dropna=False).to_string())
    hashes=[]
    for path in sorted(args.data_dir.glob('*.parquet')):
        with path.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
        hashes.append({'file':path.name,'sha256':digest})
    pd.DataFrame(hashes).to_csv(out/'dataset_sha256.csv',index=False)

if __name__=='__main__': main()
