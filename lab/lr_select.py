"""Rules fixed on 2026-12-24 before the learning-rate runs, except the seed-900 runs at 3e-5 (pilot), whose results were already known. Development data only. Writes plan/LR.json when every run exists.
Rate: keep 3e-5 unless another rate beats it with a 95% interval above 0; if both do, take the higher mean.
8B is judged on unseen rules; 1.7B on trained rules (same, changed), because it scores about 0 on unseen ones.
Random rules: a fifth primary comparison with 8 seeds if the three-seed mean at 3e-5 is at least 5 points above fixed rules; otherwise secondary with 5 seeds.
Changed after the first 26 runs were seen, with the user's approval, before the freeze: fixed uses 1e-5 although its interval was -1.5 to +23.3.
Written before the three varied runs at 1e-5: varied uses whichever of 1e-5 and 3e-5 has the higher three-seed mean, 1e-5 on a tie. The promotion decision is not reopened."""
from stats import *
out={}
for a,seeds in(('memory',(900,901,902)),('fixed',(900,901,902)),('full',(900,901))):
    def get(r,s):
        if a!='full':return f'lr-{a}-{r}-s{s}-new'
        return [t for t in rows(f'lr-full17-{r}-s{s}-dev') if t['cond'] in('same','changed')]
    C={r:cell([get(r,s) for s in seeds])[0] for r in('1e-5','3e-5','1e-4')};best='3e-5'
    for r in('1e-5','1e-4'):
        c=compare(C[r],C['3e-5']);print(a,r,'减 3e-5：',show(c))
        if c['lo']>0 and (best=='3e-5' or C[r].mean()>C[best].mean()):best=r
    print(a,{r:[round(100*x,1) for x in M.mean(1)] for r,M in C.items()},'选用',best);out[a]=best
V,F=(cell([n.format(s) for s in(900,901,902)])[0] for n in('pilot4-varied-s{}-new','lr-fixed-3e-5-s{}-new'));d=round(100*(V.mean()-F.mean()),6)
print('随机改',(100*V.mean(1)).round(1),'固定',(100*F.mean(1)).round(1),show(compare(V,F)));out['varied_primary']=bool(d>=5)
A=cell([f'lr-varied-1e-5-s{s}-new' for s in(900,901,902)])[0]
print('随机改 1e-5',(100*A.mean(1)).round(1),'减 3e-5',show(compare(A,V)),'；减固定 1e-5',show(compare(A,cell([f'lr-fixed-1e-5-s{s}-new' for s in(900,901,902)])[0])))
out['varied']='1e-5' if A.mean()>=V.mean()-1e-9 else '3e-5'
print('固定手册按原规则',out['fixed'],'，改用 1e-5（见文件开头）');out['fixed']='1e-5'
(ROOT/'plan/LR.json').write_text(json.dumps(out));print(out)
