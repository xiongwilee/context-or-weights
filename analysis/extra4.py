"""Frozen plan, section 08: the fourth primary comparison had a 95% interval half width of 10.2 (> 10) with 8 seeds, so both of its groups get 4 more seeds, once.
Uses the frozen training and inference code and the frozen learning rate. Only the primary question set (new_clash) is run. python analysis/extra4.py [--go]"""
import sys,json,subprocess,time;from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'lab'))
from jobs import T,E,D,EX2
from common import sha
F=json.loads((R/'plan/FROZEN.json').read_text());assert all(sha(R/f)==h for f,h in F['hashes'].items() if f!='plan/PLAN.md'),'frozen files changed'
L=F['lr'];f,x=EX2['clash'];J=[]
for s in range(1009,1013):
    k=f'cmix-r48-s{s}';J+=[T(k,'memory_conflict',100,s,L['memory'],'--rank','48'),E(k+'-clash','memory',f,*x,'--adapter',k)]
    for d in D:
        k=f'c{d}-s{s}';J+=[T(k,'memory_conflict',100,s,L['memory'],'--domains',d),E(f'csplit-s{s}-clash','memory',f,*x,'--domains',d,'--adapter',k),E(f'csplit-s{s}-clash-wrong','memory',f,*x,'--route','c-clash','--as',d,'--adapter',k)]
for i,j in enumerate(J):
    print(f'[{i+1}/{len(J)}]',time.strftime('%m-%d %H:%M'),' '.join(j),flush=True)
    if '--go' in sys.argv:subprocess.run([sys.executable,'-B',*j],cwd=R,check=True)
