"""Confirmatory statistics. A cell is a seeds x rules matrix of mean success. Rules are shared by both sides; seeds are independent."""
import numpy as np
from common import *
B=10000
def rows(run):return read(ROOT/'outputs/runs'/(run+'.jsonl'))
def cell(runs,key='success'):
    """runs: one entry per seed, each a run name or a list of rows."""
    M=[];ids=None
    for x in runs:
        r=rows(x) if type(x)==str else x;k=sorted((t['id'],t['cond']) for t in r);assert len(set(k))==len(k) and (ids is None or k==ids),'runs cover different tasks';ids=k
        f={}
        for t in r:f.setdefault(t['family'],[]).append(t[key])
        M.append([np.mean(f[g]) for g in sorted(f)])
    return np.array(M,float),sorted(f)
def routed(oracle,wrong,route):
    """End-to-end split system: oracle rows where the router was right, reruns with the wrong adapter elsewhere."""
    to={(r['id'],r['cond']):r['to'] for r in read(ROOT/'outputs/routes'/(route+'.jsonl'))};w={(r['id'],r['cond']):r for r in (rows(wrong) if wrong else [])}
    return [r if to[r['id'],r['cond']]==r['domain'] else w[r['id'],r['cond']] for r in rows(oracle)]
def boot(A,C,seed=0,b=B):
    """Resample rules and seeds together. Returns b differences."""
    g=np.random.default_rng(seed);F=A.shape[1];assert F==C.shape[1];wf=g.multinomial(F,[1/F]*F,b)/F
    def side(M):
        S=len(M);w=g.multinomial(S,[1/S]*S,b)/S if S>1 else np.ones((b,1));return ((w@M)*wf).sum(1)
    return side(A)-side(C)
def compare(A,C,seed=0,b=B):
    d=boot(A,C,seed,b);m=A.mean()-C.mean();lo,hi=np.percentile(d,[2.5,97.5]);p=min(1,2*(1+min((d<=0).sum(),(d>=0).sum()))/(b+1))
    return dict(diff=100*m,lo=100*lo,hi=100*hi,half=50*(hi-lo),p=float(p),verdict='有差别' if lo>0 or hi<0 else '差别不大' if lo>=-.1 and hi<=.1 else '不确定')
def holm(ps):
    o=sorted(range(len(ps)),key=lambda i:ps[i]);out=[0]*len(ps);m=0
    for k,i in enumerate(o):m=max(m,min(1,(len(ps)-k)*ps[i]));out[i]=m
    return out
def more_seeds(c):return c['half']>10
def show(c):return f"{c['diff']:+.1f} [{c['lo']:.1f}, {c['hi']:.1f}] p={c['p']:.4f} {c['verdict']}"
def primary(names):
    """names: list of (label, A runs, B runs). Holm over exactly the comparisons named in the frozen plan: four, or five if random rules were promoted."""
    assert len(names)==4+bool(json.loads((ROOT/'plan/FROZEN.json').read_text())['lr']['varied_primary']);R=[]
    for l,a,c in names:
        (A,f),(C,h)=cell(a),cell(c);assert f==h;R.append(dict(label=l,**compare(A,C)))
    for r,p in zip(R,holm([r['p'] for r in R])):
        r['p_holm']=p;r['confirmed']=p<.05;print(r['label'],show(r),f'校正后p={p:.4f}')
    return R
