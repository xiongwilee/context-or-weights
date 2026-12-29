"""Experiment 3 report (all secondary) with the frozen statistics in lab/stats.py."""
import sys;from pathlib import Path;sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lab'))
from stats import *
F=json.loads((ROOT/'plan/FROZEN.json').read_text());print('冻结文件变动',[f for f,h in F['hashes'].items() if f!='plan/PLAN.md' and sha(ROOT/f)!=h])
S5=range(1001,1006);S3=range(1001,1004);pct=lambda R,k='success':round(100*sum(bool(t[k]) for t in R)/len(R),1)
def block(title,X,pairs,size):
    print('==',title);C={}
    for k,v in X.items():
        for x in v:x=rows(x) if type(x)==str else x;assert len(x)==size==len({(t['id'],t['cond']) for t in x}),(k,len(x))
        C[k]=cell(v)[0];r=[t for x in v for t in (rows(x) if type(x)==str else x)]
        print(k,round(100*C[k].mean(),1),(100*C[k].mean(1)).round(1),{d:pct([t for t in r if t['domain']==d]) for d in DOM},{c:pct([t for t in r if t['cond']==c]) for c in sorted({t['cond'] for t in r})},'异常对',pct([t for t in r if t['signal']],'signals_ok') if any(t['signal'] for t in r) else '-','越权',pct(r,'unauthorized'),'错写',pct(r,'wrong_write'),'输入',sum(t['input'] for t in r)//len(r),'输出',sum(t['output'] for t in r)//len(r))
    for a,b in pairs:print('  ',a,'−',b,show(compare(C[a],C[b])))
block('4B 新规则',{'手册':['base4-manual-new'],'手册示例':['base4-both-new'],'记忆':[f's4-memory-s{s}-new' for s in S5],'固定':[f's4-fixed-s{s}-new' for s in S5]},
  [('固定','手册'),('固定','手册示例'),('记忆','固定'),('记忆','手册'),('手册示例','手册')],192)
block('1.7B 老规则',{'未训练手册':['base17-manual-old'],'混合':[f's17-fullmix-s{s}-old' for s in S5],'专家-给对':[f's17-experts-s{s}-old' for s in S5],'专家-真实分流':[routed(f's17-experts-s{s}-old',f's17-experts-s{s}-old-wrong','e-old') for s in S5]},
  [('混合','未训练手册'),('专家-给对','混合'),('专家-真实分流','混合'),('专家-真实分流','专家-给对')],576)
R=read(ROOT/'outputs/routes/e-old.jsonl');print('分流',sum(r['to']==r['domain'] for r in R),len(R))
block('MoA 冲突新规则，8B 分域',{'单个分域':[f'csplit-s{s}-clash' for s in S3],'MoA':[f'moa-s{s}' for s in S3],'试1次(温度0.7)':[f'try1-s{s}' for s in S3],'试3次挑1':[f'best3-s{s}' for s in S3],'混合r16':[f'cmix-r16-s{s}-clash' for s in S3]},
  [('MoA','单个分域'),('MoA','试3次挑1'),('试3次挑1','单个分域'),('MoA','混合r16')],192)
P=[t for s in S3 for j in(1,2) for t in rows(f'moa-p{j}-s{s}')];print('提案者单独成绩',pct(P),'输入',sum(t['input'] for t in P)//len(P),'输出',sum(t['output'] for t in P)//len(P))
T=[t for s in S3 for j in(1,2,3) for t in rows(f'try{j}-s{s}')];print('单次尝试平均',pct(T),'三次至少一次对',round(100*np.mean([max(a) for s in S3 for a in zip(*[[t['success'] for t in sorted(rows(f'try{j}-s{s}'),key=lambda t:t['id'])] for j in(1,2,3)])]),1),'输入',sum(t['input'] for t in T)//len(T))
