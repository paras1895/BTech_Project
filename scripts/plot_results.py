"""Plot only measured controlled outputs; matplotlib is an optional reporting dependency."""
import json,pathlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
r=pathlib.Path(__file__).resolve().parents[1];s=json.loads((r/'artifacts/metrics/controlled.json').read_text());cases=json.loads((r/'artifacts/metrics/cases.json').read_text());out=r/'paper/figures';out.mkdir(exist_ok=True)
fig,ax=plt.subplots(figsize=(8,4.8),layout='constrained');mods=['context','simulation','static','total'];med=[s['latency_ms'][m]['median'] for m in mods];p95=[s['latency_ms'][m]['p95'] for m in mods]
ax.barh(mods,med,color='#176b80',label='Median');ax.scatter(p95,mods,color='#b85a18',marker='D',label='p95',zorder=3);ax.set_xlabel('Milliseconds');ax.set_title('Controlled local EVM latency\n20 warm repetitions of one fixture; no internet RPC');ax.legend();ax.spines[['top','right']].set_visible(False)
fig.savefig(out/'local_latency.png',dpi=180);fig.savefig(out/'local_latency.svg');plt.close(fig)
modes=list(dict.fromkeys(x['mode'] for x in cases));fig,ax=plt.subplots(figsize=(9,5.6),layout='constrained');left=[0]*len(modes)
for status,color in [('WARNING','#c67b27'),('UNKNOWN','#6983a3'),('NO_OBSERVED_WARNING','#1a8b78')]:
 values=[sum(x['mode']==m and x['result']['risk']['decision']==status for x in cases) for m in modes];ax.barh(modes,values,left=left,label=status.replace('_',' ').title(),color=color);left=[a+b for a,b in zip(left,values)]
ax.set_xlabel('Number of authored scenarios');ax.set_title('Controlled decisions by evidence configuration\nExposure warnings are not maliciousness labels');ax.legend(loc='lower center',bbox_to_anchor=(.5,-.31),ncol=3);ax.spines[['top','right']].set_visible(False);fig.savefig(out/'controlled_decisions.png',dpi=180);fig.savefig(out/'controlled_decisions.svg');plt.close(fig)
