"""CPU checks for routing, picking, statistics and the run list."""
import argparse,ast
import jobs,pick,stats
from common import *
import numpy as np
# picking uses only visible facts: scrambling every gold-derived field must not change the choice
R=read(ROOT/'outputs/runs/pilot4-manual-new.jsonl');X=[{(r['id'],r['cond']):r for r in read(ROOT/f'outputs/runs/{n}.jsonl')} for n in('pilot4-manual-new','lr-memory-3e-5-s900-new','lr-fixed-3e-5-s900-new')]
for k in X[0]:
    c=[x[k] for x in X];z=[dict(r,success=not r['success'],value_ok=not r['value_ok'],signals_ok=not r['signals_ok'],stale=True,wrong_write=not r['wrong_write']) for r in c];assert pick.choose(c)==pick.choose(z)
good=max(R,key=lambda r:r['success']);assert pick.choose([dict(good,bad_json=1),good,dict(good,errors=2)])==1
for r in R:p=proposal(r);assert '结果：' in p and 'success' not in p
# delivered answer agrees with the grader wherever it can be checked
T={t['id']:t for t in read(ROOT/'data/dev/new.jsonl')}
for r in R:
    if r['success']:assert correct(T[r['id']],answer(r))
# statistics on known inputs
A=np.ones((8,48));Z=np.zeros((1,48));c=stats.compare(A,Z);assert abs(c['diff']-100)<1e-6 and abs(c['lo']-100)<1e-6 and c['p']<.001 and c['verdict']=='有差别'
c=stats.compare(A,A);assert c['p']==1 and c['verdict']=='差别不大'
assert np.allclose(stats.holm([.01,.04,.03,.005]),[.03,.06,.06,.02])
M,f=stats.cell(['lr-fixed-3e-5-s900-new','lr-memory-3e-5-s900-new']);assert M.shape==(2,30) and abs(M.mean()-sum(x['success'] for n in('lr-fixed-3e-5-s900-new','lr-memory-3e-5-s900-new') for x in read(ROOT/f'outputs/runs/{n}.jsonl'))/180)<1e-9
# run list
L=dict(memory='3e-5',fixed='1e-5',varied='1e-5',full='1e-5',varied_primary=False);n={};made=set()
for s in('lr','exp1','exp2','exp3'):
    J=jobs.lr() if s=='lr' else getattr(jobs,s)(L);tr=[j for j in J if j[0]=='lab/train.py'];n[s]=len(tr);cover={}
    assert len({j[1] for j in tr})==len(tr)
    for j in J:
        a=dict(zip(j[2:],j[3:]))
        if j[0]=='lab/train.py':assert j[1] not in made;made.add(j[1])
        if j[0]=='lab/infer.py':
            if '--adapter' in a:assert a['--adapter'] in made,j
            key=(j[1],a.get('--domains',''),a.get('--as',''));assert key not in cover,j;cover[key]=1
            assert (ROOT/a['--tasks']).exists() and a['--arm'] in ARMS
    if s!='lr':assert all('data/dev' not in ' '.join(j) for j in J) and all(int(j[j.index('--seed')+1])>=1001 for j in tr)
assert n==dict(lr=29,exp1=31,exp2=40,exp3=30),n;assert sum(j[0]=='lab/train.py' for j in jobs.exp1(dict(L,varied_primary=True)))==34;print('训练清单',n,'合计',sum(n.values()));print('自测通过')
