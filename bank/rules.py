"""120 parameterised rule families: 40 consumer shopping, 40 student/parent, 40 coding. a-d are the facts of a record; p,q,s,o are rule parameters.
Parameter lists: 'train values/test-only values'. The first train value is the original rule. Shop and edu generation specs are in specs.py."""
import random,re
from pathlib import Path
import importlib.util
import specs
def _load(n):
    s=importlib.util.spec_from_file_location('v2_'+n,Path(__file__).parent/'v2'/(n+'.py'));m=importlib.util.module_from_spec(s);import sys;sys.path.insert(0,str(Path(__file__).parent/'v2'))
    try:s.loader.exec_module(m)
    finally:sys.path.pop(0)
    return m
DRAFT={'shop':_load('shop').R,'edu':_load('edu').R}
OPS={'>=':'不低于','>':'高于','<=':'不超过','<':'低于'}
RAW={}
RAW['code']='''
阈值过滤||p=5 1 2 3 7 8/4 6 9;o=> >=|保留{o}{p}的元素，保持原顺序。|[x for x in xs if x{o}{p}]
上下限约束||p=10 6 7 8 9 12/11 13;q=0 -1 -2 1/-3 2|把每个元素限制在{q}到{p}之间，越界取边界值。|[min(max(x,{q}),{p}) for x in xs]
分批||p=3 2 4 5 7 8/6 9|按顺序每{p}个元素切成一个子列表，末批可以不足。|[xs[i:i+{p}] for i in range(0,len(xs),{p})]
分桶||p=4 2 3 5 7 8/6 9|每个元素替换为它除以{p}的余数，余数非负。|[x%{p} for x in xs]
滑动求和||p=3 2 4 5 7 8/6 9|返回每个长度为{p}的连续窗口之和；长度不足返回空列表。|[sum(xs[i:i+{p}]) for i in range(len(xs)-{p}+1)]
缺省填补||p=0 1 2 3 -1 -2/4 5;q=0 -1 9 7/8 6|把低于{p}的元素替换为{q}，其余不变。|[{q} if x<{p} else x for x in xs]
末尾保留||p=3 1 2 5 7 8/4 6|保留最后{p}个元素；总数不足时全部保留。|xs[-{p}:]
达标计数||p=6 2 3 4 5 9/7 8;o=>= >|返回{o}{p}的元素个数。|sum(x{o}{p} for x in xs)
线性换算||p=2 3 4 5 6 7/8 9;q=1 0 -1 3/2 5|每个元素乘以{p}，再加上{q}。|[x*{p}+{q} for x in xs]
间隔抽样||p=2 3 4 5 7 8/6 9|从第一个元素开始，每{p}个取一个。|xs[::{p}]
分组最大值||p=3 2 4 5 7 8/6 9|按顺序每{p}个为一组，末组可以不足，返回各组最大值。|[max(xs[i:i+{p}]) for i in range(0,len(xs),{p})]
偏离距离||p=5 1 2 3 7 8/4 6|返回每个元素与{p}之差的绝对值。|[abs(x-{p}) for x in xs]
跳变定位||p=4 2 3 5 6 8/7 9;o=>= >|从第二个元素起，与前一元素之差的绝对值{o}{p}时，记录该元素下标，下标从0开始。返回下标列表。|[i for i in range(1,len(xs)) if abs(xs[i]-xs[i-1]){o}{p}]
左轮转||p=2 1 3 5 7 8/4 6|整体向左循环移动{p}位；空列表返回空列表。|xs[{p}%len(xs):]+xs[:{p}%len(xs)] if xs else []
高频值||p=2 1 3/4 5;o=>= >|返回出现次数{o}{p}次的不同值，从小到大。|sorted(x for x in set(xs) if xs.count(x){o}{p})
累计预算||p=20 10 15 25 30 12/18 22;o=<= <|若从开头到某个元素（含）的累计和{o}{p}，保留该元素；逐个位置独立判断。|[x for i,x in enumerate(xs) if sum(xs[:i+1]){o}{p}]
倍数提取||p=3 2 4 5 7 8/6 9|保留能被{p}整除的元素，0也保留。|[x for x in xs if x%{p}==0]
位置加权||p=1 0 2 3 5 6/4 7|第一个元素的权重为{p}，之后每位权重加1，返回加权和。|sum(x*(i+{p}) for i,x in enumerate(xs))
分隔插入||p=0 -1 1 7 8 9/5 6|在每个元素后面都插入一个{p}，最后一个元素后也插入。|[y for x in xs for y in [x,{p}]]
取前几大||p=3 1 2 5 7 8/4 6|返回最大的{p}个元素，从大到小，重复值分别计入，不足则全部返回。|sorted(xs,reverse=True)[:{p}]
首尾裁剪||p=1 2 3 4 0/5 6;q=1 2 3 0/4 5|去掉开头{p}个和末尾{q}个元素；不够去除时返回空列表。|xs[{p}:max(0,len(xs)-{q})]
平方封顶||p=50 20 30 40 80 100/60 70|每个元素取平方，超过{p}的记为{p}。|[min(x*x,{p}) for x in xs]
隔位差分||p=1 2 3 4 5 8/6 7|从下标{p}开始，用每个元素减去它前面第{p}个元素，返回结果列表。|[xs[i]-xs[i-{p}] for i in range({p},len(xs))]
三档标记||p=2 0 1 3 -1 4/5 -2;q=8 7 9 10/11 6|低于{p}记0，不低于{p}但低于{q}记1，其余记2。|[0 if x<{p} else 1 if x<{q} else 2 for x in xs]
逐项重复||p=2 3 4 5 1 6/7|每个元素连续重复{p}次。|[x for x in xs for i in range({p})]
补齐长度||p=8 6 7 10 12 15/9 11;q=0 -1 1 9/5|长度不足{p}时，在末尾补{q}直到长度为{p}；已足够则不变。|xs+[{q} for i in range({p}-len(xs))]
条件取反||p=5 2 3 4 7 8/6 1;o=> >=|{o}{p}的元素变为相反数，其余不变。|[-x if x{o}{p} else x for x in xs]
整除换算||p=3 2 4 5 7 8/6 9|每个元素除以{p}并向下取整，负数也向下取整。|[x//{p} for x in xs]
隔位配对||p=2 1 3 4 5 6/7|每个元素与它后面第{p}个元素相加，没有对应元素的跳过。|[xs[i]+xs[i+{p}] for i in range(len(xs)-{p})]
区间计数||p=2 0 1 3 4 -1/5;q=8 7 9 10/11 6|返回不低于{p}且不超过{q}的元素个数。|sum({p}<=x<={q} for x in xs)
按位分组||p=3 2 4 5 6 7/8|按下标（从0开始）除以{p}的余数分为{p}组，返回余数从0起的各组之和。|[sum(xs[r::{p}]) for r in range({p})]
首次命中||p=6 3 4 5 7 8/9 2;o=> >=|返回第一个{o}{p}的元素下标，从0开始；没有返回-1。|next((i for i,x in enumerate(xs) if x{o}{p}),-1)
末次低位||p=2 0 1 3 4 -1/5;o=< <=|返回最后一个{o}{p}的元素下标，从0开始；没有返回-1。|max([i for i,x in enumerate(xs) if x{o}{p}] or [-1])
校验码||p=7 3 5 9 11 13/17;q=1 2 4 8/6|元素总和乘以{p}再加{q}，返回除以97的非负余数。|(sum(xs)*{p}+{q})%97
分段倒序||p=3 2 4 5 7 8/6|每{p}个元素为一段，段内倒序，段的先后不变，末段可以不足。|[y for i in range(0,len(xs),{p}) for y in xs[i:i+{p}][::-1]]
峰值保持||p=3 0 1 2 5 6/4|每个位置替换为从开头到当前位置的最大值，且不低于{p}。|[max([{p}]+xs[:i+1]) for i in range(len(xs))]
正负加权||p=2 3 4 5 6 7/8;q=3 1 2 5/4|正数乘以{p}，负数乘以{q}，0不变。|[x*{p} if x>0 else x*{q} for x in xs]
定位取值||p=0 1 2 3 5 7/4 6|返回所有等于{p}的元素下标，从0开始。|[i for i,x in enumerate(xs) if x=={p}]
隔位增长||p=1 2 3 4 5 6/7|统计有多少个元素小于它后面第{p}个元素。|sum(xs[i]<xs[i+{p}] for i in range(len(xs)-{p}))
定距插入||p=3 2 4 5 6 7/8;q=0 -1 1 9/5|每满{p}个元素后插入一个{q}，不足{p}个的末段不插入。|[y for i,x in enumerate(xs) for y in ([x,{q}] if (i+1)%{p}==0 else [x])]
'''
# Clauses that had no number to change in the review draft got one, so that every trained rule can be updated.
TEXT={
'预算含运费':'用户说的预算包含运费；只展示商品价加运费不超过预算的，按合计从低到高，最多{p}款。',
'缺货排后面':'有货的排前面，缺货的排后面，两部分各自按价格从低到高，最多展示{p}款。',
'必须和最好':'“必须”的条件不满足就不展示；“最好”的条件满足得越多越靠前，数量相同时价格低的在前；最多展示{p}款。',
'选收货地址':'优先用默认地址；默认地址不能配送时，用能配送且近{p}天内用过的地址里最近用过的一个；都没有就答“不下单”。',
'门槛看活动后价格':'店铺活动先减{p}元；是否达到用券门槛，看减完活动后的金额。只能用一张券，选减得最多的。结果为券名，没有可用的答“无”。',
'店铺券加平台券':'店铺券和平台券可各用一张；先减店铺券，再用减后的金额判断平台券门槛。选总共减得最多的用法，合计最多减{p}元。结果为共减多少元。',
'用过券退一件':'整单优惠按各件原价的占比分摊；退一件时，退该件原价减去它分摊的优惠，分摊额向上取整。结果为退款金额。'}
def num(v):return v if v in OPS else int(v)
def pars(ps):
    P={}
    for z in ps.split(';') if ps else []:
        k,v=z.split('=',1);tr,_,te=v.partition('/');P[k]=([num(x) for x in tr.split()],[num(x) for x in te.split()])
    return P
def parse(dom,line,i):
    """coding rules"""
    name,_,ps,text,expr=line.split('|')
    return dict(id=f'{dom}-{i:02}',domain=dom,scene='编程',name=name,facts=[],params=pars(ps),text=text,expr=expr,held=i>=24,tool='open',write='apply_patch',act='True',ask=None)
def split_facts(s):
    o=[];d=0;cur=''
    for ch in s:
        d+=(ch in '([')-(ch in ')]')
        if ch==',' and d==0:o.append(cur);cur=''
        else:cur+=ch
    return [z for z in o+[cur] if z]
WRITER=dict(cart='place_order',orders='after_sale',plan='save_plan',family='save_plan',mistakes='update_mistakes')
def spec(dom,line,i,scene,text,held,**kw):
    name,tool,act,ps,facts,expr,ask=line.split('#');F=[]
    for v,z in zip('abcd',split_facts(facts)):
        sec=z.startswith('*');z=z.lstrip('*')
        m=re.fullmatch(r'([^@=]+)@(\d+)(?:-(\d+))?\((.*)\)',z)
        if m:F.append((v,m[1],('table',int(m[2]),int(m[3] or m[2]),[tuple(c.split('=',1)) if '=' in c else (c,'款') for c in m[4].split()]),sec))
        else:lab,sp=z.split('=',1);F.append((v,lab,sp,sec))
    tr,te=ask.split('|');split=lambda s:[x for x in s.split(';') if x]
    return dict(id=f'{dom}-{i:02}',domain=dom,scene=scene,name=name,facts=F,params=pars(ps),text=text,expr=expr,held=held,tool=tool,write=None if act=='-' else WRITER[tool],act=act,ask=dict(train=split(tr),test=split(te)),**kw)
FAM={}
for d,s in(('shop',specs.SHOP),('edu',specs.EDU)):
    L=s.strip().splitlines();D=DRAFT[d];assert [l.split('#')[0] for l in L]==[r[2] for r in D],[(l.split('#')[0],r[2]) for l,r in zip(L,D) if l.split('#')[0]!=r[2]]
    order=[i for i in range(40) if D[i][1]=='训练']+[i for i in range(40) if D[i][1]=='考试']
    for k,i in enumerate(order):f=spec(d,L[i],k,D[i][0],TEXT.get(D[i][2],D[i][3]),D[i][1]=='考试');FAM[f['id']]=f
# Rules with few possible facts carry a record number that does not affect the answer, so that no two cases are identical.
SMALL='限购 起送金额 会员价和满减 无理由退货 预计几天到 迟迟不发货 库存不够 要不要寄回 先提示再给答案 没交的作业 方法别超纲 每次讲几步 按时间定题量 基础提高搭配 学几天歇一天 下次什么时候复习 什么时候算会了 提醒谁 买课要家长同意 考试期间 老是直接要答案 先讲哪类错因 连错降一级 漏学怎么补 粗心和不会分开 做原题还是变式 请假顺延'.split()
for f in FAM.values():
    if f['name'] in SMALL:f['facts'].append(('z',dict(shop='服务编号',edu='记录编号')[f['domain']],'1000-9999',False))
for i,l in enumerate(RAW['code'].strip().splitlines()):f=parse('code',l,i);FAM[f['id']]=f
def original(f):return {k:v[0][0] for k,v in f['params'].items()}
def ordered(f,P):
    # thresholds that must keep their order
    o={'三档标记':('p','q'),'上下限约束':('q','p'),'区间计数':('p','q'),'先提示再给答案':('p','q'),'迟迟不发货':('p','q')}.get(f['name'])
    return not o or P[o[0]]<P[o[1]]
def train_params(f,r):
    while True:
        P={k:r.choice(v[0]) for k,v in f['params'].items()}
        if ordered(f,P):return P
def lead(f):return next(iter(f['params']),None)   # the parameter that takes test-only values
def test_params(f,r):
    while True:
        P={k:r.choice((v[1] or v[0]) if k==lead(f) else (v[1] if v[1] and r.random()<.5 else v[0])) for k,v in f['params'].items()}
        if ordered(f,P):return P
def clause(f,P):return f['text'].format(**{k:OPS.get(v,v) for k,v in P.items()})
def formula(f,P,facts=None):
    e=f['expr'].format(**P)
    if facts is not None:
        e=re.sub(r"(?<![\w'])[a-d](?![\w'])",lambda m:repr(facts[m[0]]).replace(', ',',') if m[0] in facts else m[0],e)
    return e
SAFE={n:__builtins__[n] if isinstance(__builtins__,dict) else getattr(__builtins__,n) for n in 'sum min max abs len range sorted enumerate next set list any all'.split()}
def value(f,P,facts):
    v=eval(formula(f,P,facts),{'__builtins__':SAFE});return v
def solver(f,P):return eval('lambda xs:'+formula(f,P),{'__builtins__':SAFE})
def acts(f,v):return f['act']!='-' and bool(eval(f['act'],{'__builtins__':SAFE},{'v':v}))
