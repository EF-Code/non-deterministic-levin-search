"""Validate pilot inputs and generate comparisons without treating cutoffs as results."""
import argparse
import csv
import json
import statistics
from pathlib import Path

METHODS=['padded_replay','prefix_skip_replay','shared_dfs','shared_reverse','finite_nlus_portfolio']
LABELS=['Padded replay','Skip rejected prefixes','Shared DFS','Reverse DFS','Finite NLUS portfolio']
ROOT=Path(__file__).resolve().parent


def prepare(rows,meta):
    cap=meta['cap']
    if type(cap) is not int or cap < 1 or not rows:
        raise ValueError('Need nonempty data and a positive integer cap')
    by={}; families={}
    for raw in rows:
        r=dict(raw)
        r['ops']=int(r['ops'])
        key=(r['id'],r['method'])
        if key in by or r['method'] not in METHODS:
            raise ValueError('Duplicate run or unknown method')
        if r['status'] not in ('sat','unsat','budget_exhausted') or not 0 <= r['ops'] <= cap:
            raise ValueError('Invalid outcome or work count')
        if (r['status']=='budget_exhausted') != (r['ops']==cap):
            raise ValueError('Count inconsistent with the archived runner cutoff convention')
        family=families.setdefault(r['id'],r['family'])
        if family!=r['family']:
            raise ValueError('An instance has inconsistent family labels')
        by[key]=r
    if set(by)!={(iid,m) for iid in families for m in METHODS}:
        raise ValueError('Incomplete run matrix')
    return by,families,cap


def completed_pairs(by,ids,method,baseline='shared_dfs'):
    return [(by[i,baseline]['ops'],by[i,method]['ops']) for i in ids
            if by[i,baseline]['status']!='budget_exhausted' and by[i,method]['status']!='budget_exhausted']


def summary(by,families):
    lines=['# Paired comparisons','', 'Ratios use only instances where both methods completed. They exclude censored runs.', '', '| Family | Comparator / shared DFS | Paired n | Median work ratio |','|---|---|---:|---:|']
    for family in sorted(set(families.values())):
        ids=[i for i,f in families.items() if f==family]
        for method in ('padded_replay','prefix_skip_replay','finite_nlus_portfolio'):
            pairs=completed_pairs(by,ids,method)
            ratios=[b/a for a,b in pairs if a>0]
            if len(ratios)!=len(pairs):
                raise ValueError('Zero baseline work cannot define a ratio')
            value=f'{statistics.median(ratios):.3f}' if ratios else 'n/a'
            lines.append(f'| {family} | {method} | {len(pairs)} | {value} |')
    return '\n'.join(lines)+'\n'


def render(by,families,cap,out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    ids=[i for i,f in families.items() if f=='planted_3sat']
    if not ids:
        raise ValueError('Planted 3SAT cases are needed for this figure')
    fig,axes=plt.subplots(1,2,figsize=(11,4.5),layout='constrained')
    for method,label in zip(METHODS,LABELS):
        # Archived run() detects termination only if cap > completed work.
        thresholds=sorted(by[i,method]['ops']+1 for i in ids if by[i,method]['status']!='budget_exhausted')
        axes[0].step([1]+thresholds+[cap],[0]+list(range(1,len(thresholds)+1))+[len(thresholds)],where='post',label=label)
    axes[0].set(xscale='log',xlabel='Counted work budget (runner cutoff)',ylabel=f'Completed instances / {len(ids)}',title='Planted 3SAT: completion curves',ylim=(0,len(ids)+1))
    axes[0].legend(fontsize=8)
    pairs=completed_pairs(by,ids,'finite_nlus_portfolio')
    if pairs:
        axes[1].scatter(*zip(*pairs),s=25,alpha=.7)
    axes[1].plot([1,cap],[1,cap],color='gray',linestyle='--',label='Equal work')
    axes[1].set(xscale='log',yscale='log',xlabel='Shared DFS work',ylabel='Finite NLUS portfolio work',title=f'Jointly completed: {len(pairs)} / {len(ids)} instances')
    axes[1].legend(fontsize=8)
    fig.savefig(out/'pilot.pdf'); fig.savefig(out/'pilot.png',dpi=180)
    plt.close(fig)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--data-dir',type=Path,default=ROOT/'outputs')
    ap.add_argument('--output-dir',type=Path)
    args=ap.parse_args()
    out=args.output_dir or args.data_dir
    rows=list(csv.DictReader((args.data_dir/'runs.csv').open()))
    meta=json.loads((args.data_dir/'metadata.json').read_text())
    by,families,cap=prepare(rows,meta)
    out.mkdir(parents=True,exist_ok=True)
    render(by,families,cap,out)
    text=summary(by,families)
    (out/'PAIRED.md').write_text(text)
    print(text)

if __name__=='__main__': main()
