"""Preserve the checkpoint co-change definition; stratify and summarize by tool."""
import argparse
from pathlib import Path
import pandas as pd


def main():
    p=argparse.ArgumentParser(); p.add_argument('--data-dir',type=Path,default=Path('../specmine-official/data')); args=p.parse_args()
    out=Path('results'); out.mkdir(exist_ok=True)
    prs=pd.read_parquet(args.data_dir/'pull_requests.parquet')
    key=['repo_name','pr_number']
    prs['cochange']=prs.n_spec_files.gt(0)&prs.n_code_files.gt(0)
    unique=prs.groupby(key).agg(cochange=('cochange','any'),tools=('tool','nunique')).reset_index()
    tool_pr=prs.groupby(['tool']+key).cochange.any().reset_index()
    summary=tool_pr.groupby('tool').agg(unique_prs=('cochange','size'),cochange_prs=('cochange','sum')).reset_index()
    summary['non_cochange_prs']=summary.unique_prs-summary.cochange_prs
    summary['cochange_pct']=100*summary.cochange_prs/summary.unique_prs
    summary.to_csv(out/'cochange_by_tool.csv',index=False)
    unique['stratum']='single_tool_negative'
    unique.loc[unique.cochange,'stratum']='single_tool_positive'
    unique.loc[unique.tools.gt(1),'stratum']='multi_tool'
    unique.to_csv(out/'unique_pr_classifications.csv',index=False)
    print('Original rows:',len(prs)); print('Unique PRs:',len(unique)); print('Unique repositories:',unique.repo_name.nunique())
    print('Co-change:',int(unique.cochange.sum()),f'({unique.cochange.mean():.4%})')
    print('Loader touches_code == 1:',int(prs.touches_code.eq(1).sum()))
    print('\nRow-level indicator comparison:\n',pd.crosstab(prs.touches_code,prs.cochange).to_string())
    print('\nBy tool (multi-tool PRs may occur in multiple groups):\n',summary.to_string(index=False))
    print('\nValidation population strata:\n',unique.groupby('stratum').cochange.agg(['size','sum']).to_string())

if __name__=='__main__': main()
