"""Second implementation of the 120 rules, written from the Chinese clause text in a different style.
Compared with the formulas in rules.py by check.py."""
import math,operator
from fractions import Fraction as Fr
C={'>=':operator.ge,'>':operator.gt,'<=':operator.le,'<':operator.lt}
pct=lambda x,k:math.floor(Fr(x*k,100))
up=lambda x,y:math.ceil(Fr(x,y))
dn=lambda x,y:math.floor(Fr(x,y))
R={}
def r(d,n):
    def w(f):R[d,n]=f;return f
    return w
S=lambda n,f:R.__setitem__(('shop',n),f)
E=lambda n,f:R.__setitem__(('edu',n),f)
K=lambda n,f:R.__setitem__(('code',n),f)
def chunks(xs,k):
    o=[]
    for i,x in enumerate(xs):
        if i%k==0:o.append([])
        o[-1].append(x)
    return o
K('阈值过滤',lambda P,xs:list(filter(lambda x:C[P.o](x,P.p),xs)))
K('上下限约束',lambda P,xs:[P.q if x<P.q else P.p if x>P.p else x for x in xs])
K('分批',lambda P,xs:chunks(xs,P.p))
K('分桶',lambda P,xs:[x-P.p*dn(x,P.p) for x in xs])
K('滑动求和',lambda P,xs:[sum(xs[i-P.p+1:i+1]) for i in range(P.p-1,len(xs))])
K('缺省填补',lambda P,xs:[x if x>=P.p else P.q for x in xs])
K('末尾保留',lambda P,xs:[x for i,x in enumerate(xs) if i>=len(xs)-P.p])
K('达标计数',lambda P,xs:len([x for x in xs if C[P.o](x,P.p)]))
K('线性换算',lambda P,xs:[P.q+P.p*x for x in xs])
K('间隔抽样',lambda P,xs:[x for i,x in enumerate(xs) if i%P.p==0])
K('分组最大值',lambda P,xs:[max(c) for c in chunks(xs,P.p)])
K('偏离距离',lambda P,xs:[x-P.p if x>P.p else P.p-x for x in xs])
K('跳变定位',lambda P,xs:[i+1 for i,(x,y) in enumerate(zip(xs,xs[1:])) if C[P.o](abs(y-x),P.p)])
@r('code','左轮转')
def _(P,xs):
    xs=list(xs)
    for _ in range(P.p if xs else 0):xs.append(xs.pop(0))
    return xs
@r('code','高频值')
def _(P,xs):
    c={}
    for x in xs:c[x]=c.get(x,0)+1
    return [x for x in sorted(c) if C[P.o](c[x],P.p)]
@r('code','累计预算')
def _(P,xs):
    t=0;o=[]
    for x in xs:
        t+=x
        if C[P.o](t,P.p):o.append(x)
    return o
K('倍数提取',lambda P,xs:[x for x in xs if abs(x)%P.p==0])
@r('code','位置加权')
def _(P,xs):
    w=P.p;t=0
    for x in xs:t+=w*x;w+=1
    return t
@r('code','分隔插入')
def _(P,xs):
    o=[]
    for x in xs:o.append(x);o.append(P.p)
    return o
K('取前几大',lambda P,xs:sorted(xs)[::-1][:P.p])
K('首尾裁剪',lambda P,xs:[x for i,x in enumerate(xs) if i>=P.p and i<len(xs)-P.q])
K('平方封顶',lambda P,xs:[P.p if x*x>P.p else x*x for x in xs])
K('隔位差分',lambda P,xs:[y-x for x,y in zip(xs,xs[P.p:])])
K('三档标记',lambda P,xs:[2 if x>=P.q else 1 if x>=P.p else 0 for x in xs])
K('逐项重复',lambda P,xs:sum([[x]*P.p for x in xs],[]))
@r('code','补齐长度')
def _(P,xs):
    xs=list(xs)
    while len(xs)<P.p:xs.append(P.q)
    return xs
K('条件取反',lambda P,xs:[0-x if C[P.o](x,P.p) else x for x in xs])
K('整除换算',lambda P,xs:[dn(x,P.p) for x in xs])
K('隔位配对',lambda P,xs:[x+y for x,y in zip(xs,xs[P.p:])])
K('区间计数',lambda P,xs:len([x for x in xs if x>=P.p and not x>P.q]))
@r('code','按位分组')
def _(P,xs):
    o=[0]*P.p
    for i,x in enumerate(xs):o[i%P.p]+=x
    return o
@r('code','首次命中')
def _(P,xs):
    for i,x in enumerate(xs):
        if C[P.o](x,P.p):return i
    return -1
@r('code','末次低位')
def _(P,xs):
    k=-1
    for i,x in enumerate(xs):
        if C[P.o](x,P.p):k=i
    return k
K('校验码',lambda P,xs:(P.q+P.p*sum(xs))-97*dn(P.q+P.p*sum(xs),97))
K('分段倒序',lambda P,xs:sum([list(reversed(c)) for c in chunks(xs,P.p)],[]))
@r('code','峰值保持')
def _(P,xs):
    m=P.p;o=[]
    for x in xs:m=x if x>m else m;o.append(m)
    return o
K('正负加权',lambda P,xs:[0 if x==0 else P.p*x if x>0 else P.q*x for x in xs])
@r('code','定位取值')
def _(P,xs):
    o=[]
    for i in range(len(xs)):
        if xs[i]==P.p:o.append(i)
    return o
K('隔位增长',lambda P,xs:len([1 for x,y in zip(xs,xs[P.p:]) if y>x]))
@r('code','定距插入')
def _(P,xs):
    o=[]
    for c in chunks(xs,P.p):o+=c+([P.q] if len(c)==P.p else [])
    return o

# Shop and edu: the functions of the reviewed draft (v2/), written before and apart from the expressions in specs.py.
from rules import DRAFT
def _rows(sp,v):return [dict(zip([c for c,_ in sp[3]],x)) for x in v] if type(sp)==tuple else v
def _facts(f,facts):
    d={lab:_rows(sp,facts[v]) for v,lab,sp,_ in f['facts']}
    if '购物车' in d:d['购物车']=d['购物车'][0]
    if '近期错因' in d:d['近期错因']={x['类型']:x['次数'] for x in d['近期错因']}
    if f['name']=='尺码余量':
        for x in d['商品']:x['四一码库存']=x['所选尺码库存']
    return d
G={(k,r[2]):r[7] for k,R0 in DRAFT.items() for r in R0}
_sum=lambda x:x['价格']+x['运费']
NEWER={   # clauses that gained a number after the review
'预算含运费':lambda d,p:G['shop','预算含运费'](d)[:p],'缺货排后面':lambda d,p:G['shop','缺货排后面'](d)[:p],'必须和最好':lambda d,p:G['shop','必须和最好'](d)[:p],
'选收货地址':lambda d,p:next((x['地址'] for x in d['地址'] if x['默认']=='是' and x['可配送']=='是'),None) or next((x['地址'] for x in sorted(d['地址'],key=lambda x:x['几天前用过']) if x['可配送']=='是' and x['几天前用过']<=p),'不下单'),
'门槛看活动后价格':lambda d,p:G['shop','门槛看活动后价格'](dict(d,店铺活动减=p)),'店铺券加平台券':lambda d,p:min(p,G['shop','店铺券加平台券'](d)),
'用过券退一件':lambda d:G['shop','用过券退一件'](dict(d,退的那件原价=d['各件原价'][d['退第几件']-1]))}
def ref(f,P,facts):
    import types
    if f['domain']=='code':g=R['code',f['name']];ns=types.SimpleNamespace(**P);return lambda xs:g(ns,xs)
    d=_facts(f,facts);return NEWER.get(f['name'],G.get((f['domain'],f['name'])))(d,**P)
