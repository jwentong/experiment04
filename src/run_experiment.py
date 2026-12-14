"""运行本人实现，导出可复查的结果与资源占用图。"""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from src.scenarios import run_all,scenario

def main():
    out=Path('results');out.mkdir(exist_ok=True)
    summary,logs,records=run_all()
    for name,value in [('scenario_results.json',summary),('cdr.json',records),('metrics.json',scenario('trunk_exhaustion')[0].snapshot()['stats'])]:
        (out/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'call_events.jsonl').write_text('\n'.join(json.dumps(r,ensure_ascii=False) for r in logs)+'\n',encoding='utf-8')
    fig,axs=plt.subplots(2,1,figsize=(10,6),constrained_layout=True)
    for ax,name in zip(axs,['trunk_exhaustion','trunk_reuse']):
        s,_=scenario(name)
        timeline=[(r['time_ms'],r['stats']['trunks_used']) for r in s.logs if 'stats' in r]
        ax.step([point[0] for point in timeline],[point[1] for point in timeline],where='post')
        ax.set(title=name,xlabel='Logical time (ms)',ylabel='Occupied trunks',ylim=(-.1,2.3),yticks=[0,1,2]);ax.grid(alpha=.25)
    fig.savefig(out/'resource_timeline.png',dpi=150);plt.close(fig)
    print(f"{summary['passed']}/{summary['total']} scenarios passed")
    if summary['passed']!=summary['total']:raise SystemExit(1)

if __name__=='__main__':main()
