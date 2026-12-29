"""Detectable differences for unseen rules, from pilot variance. Development data only, no model."""
import statistics as st
from common import *
F={('fixed',900):'pilot2-new-fixed-100',('varied',900):'pilot2-new-varied-100'}
for s in(901,902):
    for a in('fixed','varied'):F[a,s]=f'pilot3-new-{a}-s{s}'
M={}
for k,v in F.items():
    f={}
    for r in read(ROOT/f'outputs/runs/{v}.jsonl'):f.setdefault(r['family'],[]).append(r['success'])
    M[k]={g:sum(x)/len(x) for g,x in f.items()}
fam=sorted(next(iter(M.values())));nf=len(fam)
D={s:[M['varied',s][g]-M['fixed',s][g] for g in fam] for s in(900,901,902)}
mean=[st.mean(D[s]) for s in D];tot=st.variance(mean)
row=[st.mean(D[s][i] for s in D) for i in range(nf)];gm=st.mean(mean)
res=sum((D[s][i]-row[i]-m+gm)**2 for s,m in zip(D,mean) for i in range(nf))/((nf-1)*2)
seed=max(0,tot-res/nf);rule=max(0,st.variance(row)-res/3)
print('variance: seed',round(seed,4),'rule',round(rule,4),'rule x seed + items',round(res,4))
print('half width of 95% CI and difference found 80% of the time, percentage points')
for lab,sd in(('试跑估计的整体种子波动',seed),('整体种子波动减半',seed/4),('整体种子波动为0',0)):
    for G in(30,48,96):
        print(lab,G,'rules',{S:(round(196*(sd/S+rule/G+res/G/S)**.5,1),round(280*(sd/S+rule/G+res/G/S)**.5,1)) for S in(3,5,8,10)})
for a in('fixed','varied'):print(a,'seed SD pp',round(100*st.stdev(st.mean(M[a,s].values()) for s in(900,901,902)),1))
print('\ntrained minus untrained+manual (untrained has no training seed)')
u={}
for r in read(ROOT/'outputs/runs/pilot2-new-manual.jsonl'):u.setdefault(r['family'],[]).append(r['success'])
u={g:sum(x)/len(x) for g,x in u.items()}
X=[{g:M[a,s][g]-u[g] for g in fam} for a in('fixed',) for s in(900,901,902)]
mean=[st.mean(x.values()) for x in X];row=[st.mean(x[g] for x in X) for g in fam];gm=st.mean(mean)
res=sum((x[g]-row[i]-m+gm)**2 for x,m in zip(X,mean) for i,g in enumerate(fam))/((nf-1)*2)
seed=max(0,st.variance(mean)-res/nf);rule=max(0,st.variance(row)-res/3)
print('per seed',[round(100*m,1) for m in mean],'mean',round(100*gm,1))
for G in(30,48,96):print(G,'rules',{S:(round(196*(seed/S+rule/G+res/G/S)**.5,1),round(280*(seed/S+rule/G+res/G/S)**.5,1)) for S in(3,5,8,12)})
