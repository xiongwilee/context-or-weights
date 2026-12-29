"""Detectable difference (80% power, two-sided 5%, before Holm) for 48 rules, from the development runs of the learning-rate stage."""
from stats import *
S=(900,901,902);G=lambda n:cell([n.format(s) for s in S])[0]
C=dict(记忆=G('lr-memory-3e-5-s{}-new'),固定=G('lr-fixed-1e-5-s{}-new'),随机改3=G('pilot4-varied-s{}-new'))
if (ROOT/'outputs/runs/lr-varied-1e-5-s902-new.jsonl').exists():C['随机改1']=G('lr-varied-1e-5-s{}-new')
b=lambda n:cell([n])[0]
C['手册']=b('pilot4-manual-new') if (ROOT/'outputs/runs/pilot4-manual-new.jsonl').exists() else None
def need(A,B,n):
    # variance of the difference of rule means, less the part due to seed-by-rule noise at the present seed count
    F=A.shape[1];d=A.mean(0)-B.mean(0);noise=sum(M.var(0,ddof=1).mean()/len(M) for M in(A,B) if len(M)>1);v=max(d.var(ddof=1)-noise,0)
    r=sum(M.var(0,ddof=1).mean() for M in(A,B) if len(M)>1)          # rule-level seed noise
    m=sum(max(M.mean(1).var(ddof=1)-M.var(0,ddof=1).mean()/F,0) for M in(A,B) if len(M)>1)   # whole-run seed effect
    return 280*(v/48+r/n/48+m/n)**.5
for x,y in(('固定','手册'),('记忆','固定'),('随机改3','固定'),('随机改1','固定')):
    if C.get(x) is not None and C.get(y) is not None:print(x,'-',y,{n:round(need(C[x],C[y],n),1) for n in(5,8,12)})
