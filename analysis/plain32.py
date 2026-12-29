"""Frozen plan, section 04: splitting showed an advantage under strong conflict (interval lower bound 0.6 > 0 after the seed extension),
so the 32 trainings without conflict are run: 8 seeds x (one rank-48 mix + three domain adapters). Question sets are the frozen no-conflict twins:
signal_plain (trained rules, no manual) and test/main new (unseen rules, manual). The rank-16 mix without conflict already exists (experiment 1);
only its signal_plain answers are added. python analysis/plain32.py [--go]"""
import sys,json,subprocess,time;from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'lab'))
from jobs import T,E,D,S8
from common import sha
F=json.loads((R/'plan/FROZEN.json').read_text());assert all(sha(R/f)==h for f,h in F['hashes'].items() if f!='plan/PLAN.md'),'frozen files changed'
L=F['lr']['memory'];X=dict(old=('test/signal_plain',('--conds','same')),new=('test/main',('--conds','new')));J=[]
for s in S8:
    k=f'pmix-r48-s{s}';J+=[T(k,'memory',100,s,L,'--rank','48')]+[E(f'{k}-{e}','memory',f,*x,'--adapter',k) for e,(f,x) in X.items()]
    for d in D:k=f'p{d}-s{s}';J+=[T(k,'memory',100,s,L,'--domains',d)]+[E(f'psplit-s{s}-{e}','memory',f,*x,'--domains',d,'--adapter',k) for e,(f,x) in X.items()]
    J.append(E(f'pmix-r16-s{s}-old','memory','test/signal_plain','--conds','same','--adapter',f'memory-100-s{s}'))
if __name__=='__main__':
    print('训练',sum(j[0]=='lab/train.py' for j in J),'其他',sum(j[0]!='lab/train.py' for j in J))
    for i,j in enumerate(J):
        print(f'[{i+1}/{len(J)}]',time.strftime('%m-%d %H:%M'),' '.join(j),flush=True)
        if '--go' in sys.argv:subprocess.run([sys.executable,'-B',*j],cwd=R,check=True)
