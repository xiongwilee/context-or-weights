"""Final five primary comparisons: comparison 4 uses 12 seeds after the one pre-registered extension, the others 8."""
import sys;from pathlib import Path;sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lab'))
from stats import *
F=json.loads((ROOT/'plan/FROZEN.json').read_text());print('冻结文件变动',[f for f,h in F['hashes'].items() if f!='plan/PLAN.md' and sha(ROOT/f)!=h])
S8=range(1001,1009);S12=range(1001,1013);G=lambda a:[f'{a}-100-s{s}-new' for s in S8]
A=[f'csplit-s{s}-clash' for s in S12];B=[f'cmix-r48-s{s}-clash' for s in S12]
assert all(len(rows(x))==192 for x in A+B)
P=primary([('1 固定-手册',G('fixed'),['base-manual-new']),('2 固定-手册示例',G('fixed'),['base-both-new']),('3 记忆-固定',G('memory'),G('fixed')),('4 拆分-混合r48',A,B),('5 多变-固定',G('varied'),G('fixed'))])
a,b=cell(A)[0],cell(B)[0];w=cell([routed(f'csplit-s{s}-clash',f'csplit-s{s}-clash-wrong','c-clash') for s in S12])[0];m=cell([f'cmix-r16-s{s}-clash' for s in S8])[0]
for k,x in(('拆分',a),('混合r48',b),('分流',w),('混合r16',m)):print(k,round(100*x.mean(),1),(100*x.mean(1)).round(1))
for l,x,y in(('拆分-r16',a,m),('分流-r16',w,m),('分流-r48',w,b),('r48-r16',b,m)):print(l,show(compare(x,y)))
print('半宽',round(P[3]['half'],1));print({r['label']:(round(r['p_holm'],4),r['confirmed']) for r in P})
