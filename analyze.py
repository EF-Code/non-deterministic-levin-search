"""Generate paired comparisons and publication-exportable pilot figures."""
import csv, statistics
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parent/'outputs'
rows=list(csv.DictReader((R/'runs.csv').open()))
by={(r['id'],r['method']):r for r in rows}
lines=['# Paired comparisons','', 'Ratios use only instances where both methods completed. They exclude censored runs.', '', '| Family | Comparator / shared DFS | Paired n | Median work ratio |','|---|---|---:|---:|']
for family in sorted({r['family'] for r in rows}):
    for method in ('padded_replay','prefix_skip_replay','finite_nlus_portfolio'):
        ratios=[]
        for r in rows:
            if r['family']==family and r['method']==method:
                s=by[r['id'],'shared_dfs']
                if r['status']!='budget_exhausted' and s['status']!='budget_exhausted':
                    ratios.append(int(r['ops'])/int(s['ops']))
        lines.append(f'| {family} | {method} | {len(ratios)} | {statistics.median(ratios):.3f} |')
(R/'PAIRED.md').write_text('\n'.join(lines)+'\n')
fig,axes=plt.subplots(1,2,figsize=(11,4.5),layout='constrained')
methods=['padded_replay','prefix_skip_replay','shared_dfs','shared_reverse','finite_nlus_portfolio']
labels=['Padded replay','Skip rejected prefixes','Shared DFS','Reverse DFS','Finite NLUS portfolio']
for method,label in zip(methods,labels):
    data=sorted(int(r['ops']) for r in rows if r['family']=='planted_3sat' and r['method']==method and r['status']!='budget_exhausted')
    axes[0].step([1]+data+[200000],[0]+list(range(1,len(data)+1))+[len(data)],where='post',label=label)
axes[0].set(xscale='log',xlabel='Counted work budget',ylabel='Completed instances / 30',title='Planted 3SAT: completion curves',ylim=(0,31))
axes[0].legend(fontsize=8)
pairs=[(int(r['ops']),int(by[r['id'],'finite_nlus_portfolio']['ops'])) for r in rows if r['family']=='planted_3sat' and r['method']=='shared_dfs']
axes[1].scatter(*zip(*pairs),s=25,alpha=.7)
axes[1].plot([100,200000],[100,200000],color='gray',linestyle='--',label='Equal work')
axes[1].set(xscale='log',yscale='log',xlabel='Shared DFS work',ylabel='Finite NLUS portfolio work',title='Same 30 instances: portfolio overhead/gains')
axes[1].legend(fontsize=8)
fig.savefig(R/'pilot.pdf'); fig.savefig(R/'pilot.png',dpi=180)
print('\n'.join(lines))
