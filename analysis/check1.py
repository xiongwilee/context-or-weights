"""Independent recheck: reads raw rows without lab/stats.py, regrades nothing, uses a paired t interval over rules and drops one seed at a time."""
import json,statistics as st
from pathlib import Path
R=Path(__file__).resolve().parents[1]/'outputs/runs'
def fam(n):
    f={}
    for l in open(R/f'{n}.jsonl'):r=json.loads(l);f.setdefault(r['family'],[]).append(r['success'])
    return {k:sum(v)/len(v) for k,v in f.items()}
S=range(1001,1009);D={a:[fam(f'{a}-100-s{s}-new') for s in S] for a in('fixed','memory','varied')}
for b in('manual','both'):D[b]=[fam(f'base-{b}-new')]
def cmp(a,b,skip=None):
    A,B=([x for i,x in enumerate(D[k]) if len(D[k])==1 or i!=skip] for k in(a,b))
    d=[st.mean(x[k] for x in A)-st.mean(x[k] for x in B) for k in A[0]];m,e=st.mean(d),st.stdev(d)/len(d)**.5
    return 100*m,100*(m-2.012*e),100*(m+2.012*e),sum(x>0 for x in d),sum(x<0 for x in d)
for a,b in(('fixed','manual'),('fixed','both'),('memory','fixed'),('varied','fixed')):
    L=[cmp(a,b,i)[0] for i in range(8)];print(a,'-',b,[round(x,1) for x in cmp(a,b)],'去掉一个种子后',round(min(L),1),'到',round(max(L),1))
