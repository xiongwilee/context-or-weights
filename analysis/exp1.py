"""Experiment 1 report. Uses the frozen statistics in lab/stats.py. The fourth primary comparison belongs to experiment 2,
so Holm over five is not final here; p x 5 (Bonferroni) is shown as an upper bound."""
import sys;from pathlib import Path;sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lab'))
from stats import *
S8=range(1001,1009);S5=range(1001,1006);S3=range(1001,1004)
G=lambda a,n,S,e='new':[f'{a}-{n}-s{s}-{e}' for s in S]
B=lambda a:[f'base-{a}-new']
f,m,v=(cell(G(a,100,S8))[0] for a in('fixed','memory','varied'))
b={a:cell(B(a))[0] for a in('none','manual','both','examples','examples_new')}
print('规则数',f.shape[1])
print('== 未训练，新规则');[print(a,round(100*x.mean(),1)) for a,x in b.items()]
print('== 训练，新规则，逐种子')
f3,m3=(cell(G(a,300,S5))[0] for a in('fixed','memory'))
for l,M in(('fixed100',f),('memory100',m),('varied100',v),('fixed300',f3),('memory300',m3)):print(l,round(100*M.mean(),1),(100*M.mean(1)).round(1))
print('== 主要比较')
for l,A,C in(('1 固定-手册',f,b['manual']),('2 固定-手册示例',f,b['both']),('3 记忆-固定',m,f),('5 多变-固定',v,f)):
    c=compare(A,C);print(l,show(c),'半宽',round(c['half'],1),'p×5≤',round(min(1,5*c['p']),4))
print('== 探索')
for l,A,C in(('记忆-手册',m,b['manual']),('记忆-手册示例',m,b['both']),('多变-手册示例',v,b['both']),('固定300-固定100',f3,f),('记忆300-记忆100',m3,m),('记忆300-固定300',m3,f3),('固定300-手册示例',f3,b['both']),('手册示例-手册',b['both'],b['manual'])):print(l,show(compare(A,C)))
def pct(R,k='success'):return round(100*sum(bool(x[k]) for x in R)/max(1,len(R)),1)
N={'未训练手册':B('manual'),'未训练手册示例':B('both'),'固定100':G('fixed',100,S8),'记忆100':G('memory',100,S8),'多变100':G('varied',100,S8),'固定300':G('fixed',300,S5),'记忆300':G('memory',300,S5)}
print('== 新规则：分领域、是否异常、行为')
for l,R in N.items():
    r=[t for x in R for t in rows(x)]
    print(l,{d:pct([t for t in r if t['domain']==d]) for d in DOM},'异常',pct([t for t in r if t['signal']]),'无异常',pct([t for t in r if not t['signal']]),'结果值对',pct(r,'value_ok'),'越权',pct(r,'unauthorized'),'错写',pct(r,'wrong_write'),'虚报',pct(r,'false_claim'),'工具报错',pct(r,'errors'),'坏JSON',pct(r,'bad_json'),'输入',sum(t['input'] for t in r)//len(r))
print('== 老规则')
O={**{f'未训练{a}':[f'base-{a}-old'] for a in b},**{f'{l}{n}':G(a,n,S3,'old') for l,a,n in(('固定','fixed',100),('记忆','memory',100),('多变','varied',100),('固定','fixed',300),('记忆','memory',300))}}
for l,R in O.items():
    r=[t for x in R for t in rows(x)];print(l,{c:pct([t for t in r if t['cond']==c]) for c in('same','changed','notice')},'答成旧规则',{c:pct([t for t in r if t['cond']==c],'stale') for c in('changed','notice')})
