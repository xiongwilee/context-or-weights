"""Exploratory: main comparisons within each domain (16 unseen or 24 trained rule families each). Uncorrected."""
import sys;from pathlib import Path;sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lab'))
from stats import *
S8=range(1001,1009);S5=range(1001,1006)
P=[('读手册-给手册',[f'fixed-100-s{s}-new' for s in S8],['base-manual-new']),('读手册-给手册加示例',[f'fixed-100-s{s}-new' for s in S8],['base-both-new']),('读手册-背规则',[f'fixed-100-s{s}-new' for s in S8],[f'memory-100-s{s}-new' for s in S8]),
('300条 读手册-背规则',[f'fixed-300-s{s}-new' for s in S5],[f'memory-300-s{s}-new' for s in S5]),('4B 读手册-给手册加示例',[f's4-fixed-s{s}-new' for s in S5],['base4-both-new']),('4B 读手册-背规则',[f's4-fixed-s{s}-new' for s in S5],[f's4-memory-s{s}-new' for s in S5]),
('冲突,新规则,有手册 拆分-混合16',[f'csplit-s{s}-clash' for s in range(1001,1013)],[f'cmix-r16-s{s}-clash' for s in S8]),('无冲突,新规则,有手册 拆分-混合16',[f'psplit-s{s}-new' for s in S8],[f'memory-100-s{s}-new' for s in S8]),
('冲突,老规则,无手册 拆分-混合16',[f'csplit-s{s}-old' for s in S8],[f'cmix-r16-s{s}-old' for s in S8]),('无冲突,老规则,无手册 拆分-混合16',[f'psplit-s{s}-old' for s in S8],[f'pmix-r16-s{s}-old' for s in S8])]
for n,a,b in P:
    print(n)
    for d in DOM:
        A,B=[cell([[t for t in rows(x) if t['domain']==d] for x in v])[0] for v in(a,b)];c=compare(A,B)
        print(f"   {DOM[d]} {100*A.mean():.1f} vs {100*B.mean():.1f}  {c['diff']:+.1f} [{c['lo']:.1f}, {c['hi']:.1f}]  规则数 {A.shape[1]}")
