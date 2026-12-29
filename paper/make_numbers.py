"""Every experimental number in the paper is computed here from outputs/runs and written to numbers.tex, tables and figure data.
main.tex refers to numbers by name (\\N{key}); an unknown name stops the build."""
import sys;from pathlib import Path;H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'lab'))
from stats import *
V={};S8=range(1001,1009);S5=range(1001,1006);S3=range(1001,1004);S12=range(1001,1013)
F=json.loads((ROOT/'plan/FROZEN.json').read_text());assert all(sha(ROOT/f)==h for f,h in F['hashes'].items() if f!='plan/PLAN.md'),'frozen files changed'
f1=lambda x:f'{x:.1f}';sg=lambda x:(('+' if x>0 else '$-$' if x<0 else '')+f'{abs(x):.1f}');neg=lambda x:('$-$' if round(x,1)<0 else '')+f'{abs(x):.1f}'
pv=lambda p:'<0.001' if p<.001 else f'{p:.3f}'
pct=lambda R,k='success':100*sum(bool(t[k]) for t in R)/len(R)
flat=lambda v:[t for x in v for t in(rows(x) if type(x)==str else x)]
C={};RAW={}
def arm(k,v):
    C[k]=cell(v)[0];RAW[k]=flat(v);m=100*C[k].mean(1);V[k]=f1(m.mean());V[k+'-min']=f1(m.min());V[k+'-max']=f1(m.max());V[k+'-seeds']=', '.join(f1(x) for x in m)
    V[k+'-n']=str(len(m))
    if len(m)>1:V[k+'-sd']=f1(m.std(ddof=1))
    for q,z in(('wrong','wrong_write'),('unauth','unauthorized'),('false','false_claim'),('value','value_ok')):V[f'{k}-{q}']=f1(pct(RAW[k],z))
    V[k+'-in']=f"{sum(t['input'] for t in RAW[k])/len(RAW[k]):,.0f}"
    s=[t for t in RAW[k] if t['signal']]
    if s:V[k+'-sig']=f1(pct(s,'signals_ok'))
    for d in DOM:V[f'{k}-{d}']=f1(pct([t for t in RAW[k] if t['domain']==d]))
def cmpr(k,a,b):
    c=compare(C[a],C[b]);V[k]=sg(c['diff']);V[k+'-ci']=f"[{neg(c['lo'])}, {neg(c['hi'])}]";V[k+'-lo']=neg(c['lo']);V[k+'-hi']=neg(c['hi']);V[k+'-p']=pv(c['p']);V[k+'-abs']=f1(abs(c['diff']));V[k+'-half']=f1(c['half']);return c
# experiment 1
B=dict(prompt='manual',ex='both',none='none');T1=dict(mem='memory',read='fixed',var='varied')
for k,a in B.items():arm('u-'+k,[f'base-{a}-new'])
for k,a in T1.items():arm(k,[f'{a}-100-s{s}-new' for s in S8])
for k,a in(('mem3','memory'),('read3','fixed')):arm(k,[f'{a}-300-s{s}-new' for s in S5])
arm('split',[f'csplit-s{s}-clash' for s in S12]);arm('mix48',[f'cmix-r48-s{s}-clash' for s in S12]);arm('mix16',[f'cmix-r16-s{s}-clash' for s in S8])
arm('routed',[routed(f'csplit-s{s}-clash',f'csplit-s{s}-clash-wrong','c-clash') for s in S12])
G=lambda a:[f'{a}-100-s{s}-new' for s in S8]
P=primary([('c1',G('fixed'),['base-manual-new']),('c2',G('fixed'),['base-both-new']),('c3',G('memory'),G('fixed')),('c4',[f'csplit-s{s}-clash' for s in S12],[f'cmix-r48-s{s}-clash' for s in S12]),('c5',G('varied'),G('fixed'))])
for r,(a,b) in zip(P,(('read','u-prompt'),('read','u-ex'),('mem','read'),('split','mix48'),('var','read'))):cmpr(r['label'],a,b);V[r['label']+'-holm']=pv(r['p_holm'])
c4=compare(C['split'][:8],C['mix48'][:8]);V['c4first']=sg(c4['diff']);V['c4first-ci']=f"[{neg(100*0+c4['lo'])}, {neg(c4['hi'])}]";V['c4first-half']=f1(c4['half'])
for k,a,b in(('mem-ex','mem','u-ex'),('mem-prompt','mem','u-prompt'),('var-ex','var','u-ex'),('read3-read','read3','read'),('mem3-mem','mem3','mem'),('mem3-read3','mem3','read3'),('ex-prompt','u-ex','u-prompt'),
             ('split-mix16','split','mix16'),('routed-mix16','routed','mix16'),('routed-mix48','routed','mix48'),('mix48-mix16','mix48','mix16')):cmpr(k,a,b)
V['mix48-low']=str(int((100*C['mix48'].mean(1)<20).sum()))
# trained rules
OLD={'u-prompt':['base-manual-old'],'u-ex':['base-both-old'],'u-none':['base-none-old'],**{k:[f'{a}-100-s{s}-old' for s in S3] for k,a in T1.items()},'mem3':[f'memory-300-s{s}-old' for s in S3],'read3':[f'fixed-300-s{s}-old' for s in S3]}
for k,v in OLD.items():
    r=flat(v)
    for c in('same','changed','notice'):
        z=[t for t in r if t['cond']==c];V[f'old-{k}-{c}']=f1(pct(z))
        if c!='same':V[f'stale-{k}-{c}']=f1(pct(z,'stale'))
V['stale-trained-max']=f1(max(float(V[f'stale-{k}-{c}']) for k in('mem','read','var','mem3','read3') for c in('changed','notice')))
# experiment 2, secondary sets
def ex2(tag,e,S,r16=S8):
    arm(tag+'16',[f'cmix-r16-s{s}-{e}' for s in S]);arm(tag+'48',[f'cmix-r48-s{s}-{e}' for s in S]);arm(tag+'split',[f'csplit-s{s}-{e}' for s in S])
    arm(tag+'routed',[routed(f'csplit-s{s}-{e}',f'csplit-s{s}-{e}-wrong','c-'+e) for s in S])
ex2('cold','old',S8);ex2('ccross','cross',S8);ex2('cnew','new',S3)
for k,a,b in(('cold-split-48','coldsplit','cold48'),('cold-split-16','coldsplit','cold16'),('cold-routed-48','coldrouted','cold48'),('cold-routed-16','coldrouted','cold16')):cmpr(k,a,b)
for e in('clash','old'):
    r=read(ROOT/f'outputs/routes/c-{e}.jsonl');V['route-'+e]=f"{sum(t['to']==t['domain'] for t in r)}/{len(r)}"
r=read(ROOT/'outputs/routes/e-old.jsonl');V['route-e']=f"{sum(t['to']==t['domain'] for t in r)}/{len(r)}"
# no-conflict control, if finished
PL=all((ROOT/f'outputs/runs/{k}-s{s}-{e}.jsonl').exists() and len(rows(f'{k}-s{s}-{e}'))==(288 if e=='old' else 192) for s in S8 for k in('pmix-r48','psplit') for e in('old','new')) and all((ROOT/f'outputs/runs/pmix-r16-s{s}-old.jsonl').exists() and len(rows(f'pmix-r16-s{s}-old'))==288 for s in S8)
if PL:
    for e in('old','new'):
        arm(f'p{e}48',[f'pmix-r48-s{s}-{e}' for s in S8]);arm(f'p{e}split',[f'psplit-s{s}-{e}' for s in S8]);cmpr(f'p{e}-split-48',f'p{e}split',f'p{e}48')
    arm('pold16',[f'pmix-r16-s{s}-old' for s in S8]);C['pnew16']=C['mem'];V['pnew16']=V['mem']
    for e in('old','new'):cmpr(f'p{e}-split-16',f'p{e}split',f'p{e}16')
    # sensitivity: rank-48 seed 1004 (4th row) diverged in training; the main figures keep it
    for e in('old','new'):
        C[f'p{e}48x']=np.delete(C[f'p{e}48'],3,0);V[f'p{e}48x']=f1(100*C[f'p{e}48x'].mean());cmpr(f'p{e}-split-48x',f'p{e}split',f'p{e}48x')
        cmpr(f'p{e}-48x-16',f'p{e}48x',f'p{e}16')
    for k in('pnew16','pold16','pold48','poldsplit','pnew48','pnewsplit'):V[k+'-seeds']=', '.join(f1(x) for x in 100*C[k].mean(1))
cmpr('cold-split-16','coldsplit','cold16')
# experiment 3
arm('f-prompt',['base4-manual-new']);arm('f-ex',['base4-both-new']);arm('f-mem',[f's4-memory-s{s}-new' for s in S5]);arm('f-read',[f's4-fixed-s{s}-new' for s in S5])
for k,a,b in(('f1','f-read','f-prompt'),('f2','f-read','f-ex'),('f3','f-mem','f-read')):cmpr(k,a,b)
arm('s-prompt',['base17-manual-old']);arm('s-mix',[f's17-fullmix-s{s}-old' for s in S5]);arm('s-exp',[f's17-experts-s{s}-old' for s in S5]);arm('s-routed',[routed(f's17-experts-s{s}-old',f's17-experts-s{s}-old-wrong','e-old') for s in S5])
cmpr('s-exp-mix','s-exp','s-mix');cmpr('s-routed-mix','s-routed','s-mix')
arm('m-single',[f'csplit-s{s}-clash' for s in S3]);arm('m-moa',[f'moa-s{s}' for s in S3]);arm('m-best',[f'best3-s{s}' for s in S3]);arm('m-mix',[f'cmix-r16-s{s}-clash' for s in S3])
cmpr('moa-single','m-moa','m-single');cmpr('moa-best','m-moa','m-best');cmpr('moa-mix','m-moa','m-mix')
pr=flat([f'moa-p{j}-s{s}' for s in S3 for j in(1,2)]);V['moa-prop']=f1(pct(pr));it=lambda r:sum(t['input'] for t in r)/len(r)
tot=2*it(pr)+it(RAW['m-moa']);V['moa-total']=f'{tot:,.0f}';V['moa-ratio']=f1(tot/it(RAW['m-single']))
# main comparisons within each domain (exploratory, added after all results were known)
DC=dict(rp=(G('fixed'),['base-manual-new']),rx=(G('fixed'),['base-both-new']),rm=(G('fixed'),G('memory')),rm3=([f'fixed-300-s{s}-new' for s in S5],[f'memory-300-s{s}-new' for s in S5]),
        fx=([f's4-fixed-s{s}-new' for s in S5],['base4-both-new']),fm=([f's4-fixed-s{s}-new' for s in S5],[f's4-memory-s{s}-new' for s in S5]),
        sc=([f'csplit-s{s}-clash' for s in S12],[f'cmix-r16-s{s}-clash' for s in S8]),sn=([f'psplit-s{s}-new' for s in S8],G('memory')),
        oc=([f'csplit-s{s}-old' for s in S8],[f'cmix-r16-s{s}-old' for s in S8]),on=([f'psplit-s{s}-old' for s in S8],[f'pmix-r16-s{s}-old' for s in S8]))
for k,(a,b) in DC.items():
    for d in DOM:
        for n,v in(('a',a),('b',b)):C[f'd{k}{d}{n}']=cell([[t for t in rows(x) if t['domain']==d] for x in v])[0]
        cmpr(f'd-{k}-{d}',f'd{k}{d}a',f'd{k}{d}b')
# first cause of failure on unseen rules
def cause(t):return 'ok' if t['success'] else 'nolookup' if not t['grounded'] else 'signal' if not t['signals_ok'] else 'unauth' if t['unauthorized'] else 'value' if not t['value_ok'] else 'claim'
for k in('u-prompt','u-ex','mem','read','var'):
    for c in('nolookup','signal','unauth','value','claim'):V[f'why-{k}-{c}']=f1(100*sum(cause(t)==c for t in RAW[k])/len(RAW[k]))
# learning-rate stage (development set)
for k,n,S in(('lr-mem-1','lr-memory-1e-5-s{}-new',(900,901,902)),('lr-mem-3','lr-memory-3e-5-s{}-new',(900,901,902)),('lr-mem-10','lr-memory-1e-4-s{}-new',(900,901,902)),('lr-read-1','lr-fixed-1e-5-s{}-new',(900,901,902)),('lr-read-3','lr-fixed-3e-5-s{}-new',(900,901,902)),('lr-read-10','lr-fixed-1e-4-s{}-new',(900,901,902)),('lr-var-1','lr-varied-1e-5-s{}-new',(900,901,902)),('lr-var-3','pilot4-varied-s{}-new',(900,901,902))):arm(k,[n.format(s) for s in S])
for r in('1e-5','3e-5','1e-4'):C[r]=cell([[t for t in rows(f'lr-full17-{r}-s{s}-dev') if t['cond'] in('same','changed')] for s in(900,901)])[0];V['lr-full-'+{'1e-5':'1','3e-5':'3','1e-4':'10'}[r]]=f1(100*C[r].mean())
cmpr('lr-read-13','lr-read-1','lr-read-3');cmpr('lr-var-13','lr-var-1','lr-var-3');cmpr('lr-vr-3','lr-var-3','lr-read-3');cmpr('lr-vr-1','lr-var-1','lr-read-1')
wrote=lambda t:any(type(z.get('obs'))==dict and z['obs'].get('ok') for z in t['trace'])
for k in('u-prompt','u-ex','mem','read','var'):
    w=[t for t in RAW[k] if wrote(t)];V[k+'-writes']=f1(100*len(w)/len(RAW[k]));V[k+'-wrongper']=f1(pct(w,'wrong_write'));n=[t for t in RAW[k] if not t['grounded']];V[k+'-misserr']=f1(100*sum(t['errors']>0 for t in n)/len(n))
V['plain-done']='1' if PL else '0'
(H/'numbers.tex').write_text('% generated by make_numbers.py; do not edit\n'+''.join(f'\\expandafter\\def\\csname n@{k}\\endcsname{{{v}}}\n' for k,v in V.items())+f'\\newif\\ifplaindone\\plaindone{"true" if PL else "false"}\n')
# figure data: one file per series, x = row position with a fixed jitter
def dots(name,ks):
    o=['y x']
    for i,k in enumerate(ks):
        m=sorted(100*C[k].mean(1))
        for j,v in enumerate(m):o.append(f'{len(ks)-i+(0 if len(m)==1 else .22*((j%3)-1)):.3f} {v:.2f}')
    (H/f'fig-{name}.dat').write_text('\n'.join(o)+'\n');(H/f'fig-{name}-mean.dat').write_text('y x\n'+''.join(f'{len(ks)-i} {100*C[k].mean():.2f}\n' for i,k in enumerate(ks)))
dots('e1',['u-prompt','u-ex','mem','read','var']);dots('e4b',['f-prompt','f-ex','f-mem','f-read']);dots('e2',['mix16','mix48','split','routed']);dots('e2old',['cold16','cold48','coldsplit','coldrouted'])
print(len(V),'numbers; no-conflict control',PL)
if __name__=='__main__' and '-v' in sys.argv:
    for k,v in V.items():print(k,'=',v)
