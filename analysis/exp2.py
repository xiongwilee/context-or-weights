"""Experiment 2 report and the final five primary comparisons, with the frozen statistics in lab/stats.py."""
import sys;from pathlib import Path;sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lab'))
from stats import *
import jobs
F=json.loads((ROOT/'plan/FROZEN.json').read_text());print('冻结文件变动',[f for f,h in F['hashes'].items() if f!='plan/PLAN.md' and sha(ROOT/f)!=h])
S8=range(1001,1009);S3=range(1001,1004);EV=dict(clash=S8,old=S8,cross=S8,new=S3)
size=dict(clash=192,new=192,old=288,cross=120)
for e,S in EV.items():
    for s in S:
        for r in(f'cmix-r16-s{s}-{e}',f'cmix-r48-s{s}-{e}',f'csplit-s{s}-{e}'):
            x=rows(r);assert len(x)==size[e]==len({t['id'] for t in x}),(r,len(x))
print('完整性通过，规则数',cell([f'csplit-s1001-clash'])[0].shape[1])
G=lambda a,n,e='new':[f'{a}-{n}-s{s}-{e}' for s in S8]
print('== 五个主要比较');P=primary([('1 固定-手册',G('fixed',100),['base-manual-new']),('2 固定-手册示例',G('fixed',100),['base-both-new']),('3 记忆-固定',G('memory',100),G('fixed',100)),
  ('4 拆分(给对领域)-秩48混合',[f'csplit-s{s}-clash' for s in S8],[f'cmix-r48-s{s}-clash' for s in S8]),('5 多变-固定',G('varied',100),G('fixed',100))])
for r in P:print(r['label'],'半宽',round(r['half'],1),'校正后成立' if r['confirmed'] else '不成立')
pct=lambda R,k='success':round(100*sum(bool(t[k]) for t in R)/len(R),1)
for e,S in EV.items():
    X={'混合r16':[rows(f'cmix-r16-s{s}-{e}') for s in S],'混合r48':[rows(f'cmix-r48-s{s}-{e}') for s in S],'拆分-给对':[rows(f'csplit-s{s}-{e}') for s in S]}
    X['拆分-真实分流']=[routed(f'csplit-s{s}-{e}',f'csplit-s{s}-{e}-wrong','c-'+e) for s in S]
    print('==',e,len(S),'个种子');C={k:cell(v)[0] for k,v in X.items()}
    for k,v in X.items():
        r=[t for x in v for t in x];print(k,round(100*C[k].mean(),1),(100*C[k].mean(1)).round(1),{d:pct([t for t in r if t['domain']==d]) for d in DOM},'异常处理对',pct([t for t in r if t['signal']],'signals_ok') if any(t['signal'] for t in r) else '-','错写',pct(r,'wrong_write'))
    for a,b in(('拆分-给对','混合r48'),('拆分-给对','混合r16'),('拆分-真实分流','混合r48'),('拆分-真实分流','混合r16'),('拆分-真实分流','拆分-给对'),('混合r48','混合r16')):print('  ',a,'−',b,show(compare(C[a],C[b])))
