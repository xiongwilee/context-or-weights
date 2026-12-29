"""No-conflict control: completeness, results with every seed, and with the collapsed rank-48 seed 1004 left out (sensitivity only)."""
import sys;from pathlib import Path;sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lab'))
from stats import *
S=range(1001,1009);F=json.loads((ROOT/'plan/FROZEN.json').read_text());print('frozen files changed',[f for f,h in F['hashes'].items() if f!='plan/PLAN.md' and sha(ROOT/f)!=h])
N={}
for e,n in(('old',288),('new',192)):
    N[e]={'48':[f'pmix-r48-s{s}-{e}' for s in S],'split':[f'psplit-s{s}-{e}' for s in S],'16':[f'pmix-r16-s{s}-old' if e=='old' else f'memory-100-s{s}-new' for s in S]}
    for k,v in N[e].items():
        for x in v:r=rows(x);assert len(r)==n==len({(t['id'],t['cond']) for t in r}),x
        C=cell(v)[0];m=100*C.mean(1);print(e,k,round(m.mean(),1),[round(y,1) for y in m])
    for a,b in(('split','48'),('split','16'),('48','16')):
        A,B=cell(N[e][a])[0],cell(N[e][b])[0];c=compare(A,B);print(' ',a,'-',b,{k:round(v,3) for k,v in c.items() if isinstance(v,(int,float))})
        if '48' in(a,b):
            A,B=[np.delete(z,3,0) if q=='48' else z for q,z in((a,A),(b,B))];c=compare(A,B);print('   without s1004',{k:round(v,3) for k,v in c.items() if isinstance(v,(int,float))})
