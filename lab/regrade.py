"""Grade stored traces again after a grader change. The model is not run. python lab/regrade.py TASKFILE RUN..."""
from common import *
T={(t['id'],t['cond']):t for t in tasks(sys.argv[1])}
for n in sys.argv[2:]:
    p=ROOT/f'outputs/runs/{n}.jsonl';R=read(p);k=0
    for r in R:
        g,_=grade(T[r['id'],r['cond']],[z['action'] for z in r['trace'] if 'action' in z],r['final']);k+=g['success']!=r['success'];r.update(g)
    p.write_text(''.join(js(r)+'\n' for r in R));print(n,'改判',k,'总',sum(r['success'] for r in R),'/',len(R))
