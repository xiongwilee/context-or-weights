"""Development-only unseen rules, used to calibrate difficulty. 30 families, 2 tiers, 3 cases each.
Separate from rules.py on purpose: the 120-rule bank and the sealed test are not touched."""
import math
from build import *
from rules import spec
import specs
NEW={}
NEW['code']='''
累计封顶||p=20 15 30|每个位置输出从开头到当前位置（含）的累计和，超过{p}的记为{p}。|[min(sum(xs[:i+1]),{p}) for i in range(len(xs))]
相邻去重||p=5 4 6|相邻的重复元素只保留第一个，然后只取结果的前{p}个。|[x for i,x in enumerate(xs) if i==0 or x!=xs[i-1]][:{p}]
奇偶位差||p=2 3 4;q=1 5|偶数下标（从0开始）的元素之和乘以{p}，减去奇数下标的元素之和乘以{q}，返回结果。|sum(xs[::2])*{p}-sum(xs[1::2])*{q}
最大窗口||p=3 2 4|返回所有长度为{p}的连续窗口之和中的最大值；长度不足时返回0。|max([sum(xs[i:i+{p}]) for i in range(len(xs)-{p}+1)] or [0])
倒序取样||p=1 2 3;q=2 3 4|从下标{p}开始，每{q}个元素取一个，再把取出的结果倒序返回。|xs[{p}::{q}][::-1]
极差分组||p=3 4 2;q=5 4 7|按顺序每{p}个为一组，末组可以不足；只保留组内最大值与最小值之差不低于{q}的组，返回这些组各自的和。|[sum(xs[i:i+{p}]) for i in range(0,len(xs),{p}) if max(xs[i:i+{p}])-min(xs[i:i+{p}])>={q}]
去重放大||p=2 0 4;q=3 2 5|只看高于{p}的元素；同一个值只保留第一次出现的，保持原顺序；每个乘以{q}后返回。|[x*{q} for i,x in enumerate(xs) if x>{p} and x not in xs[:i]]
局部峰值||p=5 3 7;q=2 3|元素同时严格大于左右相邻元素，且不低于{p}，记为峰值；首尾元素不算。返回峰值的下标（从0开始），最多返回前{q}个。|[i for i in range(1,len(xs)-1) if xs[i]>xs[i-1] and xs[i]>xs[i+1] and xs[i]>={p}][:{q}]
均值报警||p=3 2 4;q=5 4 6|对每个长度为{p}的连续窗口，若平均值高于{q}，记录窗口的起始下标（从0开始）。返回下标列表。|[i for i in range(len(xs)-{p}+1) if sum(xs[i:i+{p}])>{q}*{p}]
两段排序||p=4 3 5;q=0 2|前{p}个元素从小到大排序，其余元素从大到小排序，按先后拼接，再去掉所有等于{q}的元素。|[x for x in sorted(xs[:{p}])+sorted(xs[{p}:],reverse=True) if x!={q}]'''
FN={}
for d,s in(('shop',specs.DEV_SHOP),('edu',specs.DEV_EDU)):
    for i,l in enumerate(s.strip().splitlines()):
        tier,scene,name,text,rest=l.split('#',4);f=spec(d,name+'#'+rest,i,scene,text,True,tier=tier);f['id']=f'dn-{d}-{i:02}';FN[f['id']]=f
for i,l in enumerate(NEW['code'].strip().splitlines()):
    f=parse('code',l,i);f.update(id=f'dn-code-{i:02}',held=True,tier='普通' if i<5 else '较难');FN[f['id']]=f
# ---- second implementation, written from the clause text in a different style
from fractions import Fraction as Fr
def fl(x,k,n=100):return math.floor(Fr(x*k,n))
def r_dedup(P,xs):
    o=[]
    for x in xs:
        if not o or o[-1]!=x:o.append(x)
    return o[:P.p]
def r_range(P,xs):
    o=[];xs=list(xs)
    while xs:
        g,xs=xs[:P.p],xs[P.p:];g2=sorted(g)
        if g2[-1]-g2[0]>=P.q:o.append(sum(g))
    return o
def r_first(P,xs):
    seen=dict.fromkeys(x for x in xs if x>P.p);return [P.q*x for x in seen]
def r_peak(P,xs):
    o=[]
    for i,(l,m,n) in enumerate(zip(xs,xs[1:],xs[2:]),1):
        if m>max(l,n) and m>=P.p and len(o)<P.q:o.append(i)
    return o
def r_cum(P,xs):
    o=[];t=0
    for x in xs:t+=x;o.append(P.p if t>P.p else t)
    return o
def r_two(P,xs):
    h=sorted(xs[:P.p]);t=sorted(xs[P.p:]);t.reverse();return list(filter(lambda x:x!=P.q,h+t))

def hot(P,g):
    g=[x for x in g if x[2]!=0];g.sort(key=lambda x:x[1]);return [x[0] for x in reversed(g)][:P.p]
def swap(P,a,b):
    d=b-a
    if d>=0:return d
    return 0 if -d<=P.p else -fl(-d,P.q)
def bundle(P,a):
    k=0;t=0
    for x in a:t+=x;k+=x>=P.s
    return fl(t,P.q) if k>=P.p else t
def pot(P,g):
    g=sorted([x for x in g if not x[3]<P.p],key=lambda x:x[1]+x[2])[:2]
    if len(g)==1:return g[0][0]
    one,two=g
    if two[1]+two[2]-one[1]-one[2]<=P.q and two[3]>one[3]:return two[0]
    return one[0]
def coupons(P,a,b):
    left=min(b,P.s);t=0
    for x in a:
        if x>=P.p and left:left-=1;x-=P.q
        t+=x
    return t
def share(P,n,g):
    m=[fl(n,x,sum(g)) for x in g];k=max(range(3),key=lambda i:(g[i],-i));m[k]+=n-sum(m);return [min(P.p,x) for x in m]
def merge(P,g):
    c={}
    for no,k,due in g:
        if due=='是':c[k]=c.get(k,0)+1
    return sum(P.p if v>P.p else v for v in c.values())
def level(P,a):
    t=a[:P.p]
    if Fr(sum(t),P.p)<P.q:return '巩固'
    return '保持' if any(x<P.s for x in t) else '升级'
def trip(P,a,b):
    day=0
    while a>0:
        day+=1
        if day not in b:a-=P.p
    return day
def stars(P,a,b,c):
    t=P.p*a
    while b>=P.q:b-=P.q;t+=P.s
    return t-c if t>c else 0
R2=dict(热销优先=hot,退款到账=lambda P,a,b:0 if a!='银行卡' else P.p+P.q if b=='是' else P.p,新人首单=lambda P,a,b:a if b=='否' else P.q if a-P.p<P.q else a-P.p,
 颜色缺货=lambda P,a,g:a if dict(map(tuple,g))[a]>=P.p else sorted(g,key=lambda x:x[1])[-1][0],生日券=lambda P,a,b,c:a-P.q if a>=P.p and b==c else a,
 换货补差=swap,多件打折=bundle,便宜还是口碑=pot,分批到货=lambda P,a,b:'分批收货' if sorted(a)[-1]-sorted(a)[0]>P.p else sorted(a)[-1]+(0 if b=='否' else P.q),一券一单=coupons,
 每天背几个词=lambda P,a:P.q if a*P.p>P.q else a*P.p,预习提醒=lambda P,a,b:('稍后提醒' if b>P.p else '现在预习') if a=='否' else '不用预习',朗读得分=lambda P,a,b:max(100-P.p*a-P.q*b,0),
 选读物=lambda P,a,g:[x[0] for x in sorted(g,key=lambda x:x[2],reverse=True) if not x[1]>P.p*a],下次目标=lambda P,a:100 if a>=P.q or a+P.p>100 else a+P.p,
 多科分时间=share,到期归并=merge,能不能升级=level,出行避开=trip,奖励星星=stars,
 累计封顶=r_cum,相邻去重=r_dedup,奇偶位差=lambda P,xs:sum(x*P.p if i%2==0 else -x*P.q for i,x in enumerate(xs)),
 最大窗口=lambda P,xs:0 if len(xs)<P.p else max(sum(w) for w in zip(*[xs[k:] for k in range(P.p)])),倒序取样=lambda P,xs:list(reversed([x for i,x in enumerate(xs) if i>=P.p and (i-P.p)%P.q==0])),
 极差分组=r_range,去重放大=r_first,局部峰值=r_peak,均值报警=lambda P,xs:[i for i,w in enumerate(zip(*[xs[k:] for k in range(P.p)])) if Fr(sum(w),P.p)>P.q],两段排序=r_two)
def main():
    import types,collections
    assert len(FN)==30==len(R2) and not {f['name'] for f in FN.values()}&{f['name'] for f in FAM.values()}
    m=maps('plain');n=0
    for f in FN.values():
        r=random.Random('agree'+f['id']);seen=collections.Counter()
        for j in range(300):
            P=train_params(f,r);b=base(f,r,'train','dn-x',m,P);ns=types.SimpleNamespace(**P)
            pairs=[(solver(f,P)(list(x)),R2[f['name']](ns,list(x))) for x in b['inputs']] if f['domain']=='code' else [(value(f,P,b['facts']),R2[f['name']](ns,*json.loads(js(list(b['facts'].values())))))]
            for x,y in pairs:n+=1;seen[js(x)]+=1;assert same(x,y),(f['name'],P,b['facts'],x,y)
        top=seen.most_common(1)[0][1]/sum(seen.values())
        if top>.65:print('答案过于集中',f['name'],round(top,2),seen.most_common(2))
    print('两套写法一致',n,'次比较')
    rows=[]
    for f in FN.values():
        used=set()
        for j in range(3):
            r=random.Random(f'newdev-{f["id"]}-{j}');P=train_params(f,r);b=base(f,r,'train',f'{f["id"]}-{j}',m,P,avoid=used);used.add(js([b['facts'],b['inputs']]))
            rows.append(dict(fill(b,f,P,m),cond='new',tier=f['tier'],manual=manual(r,f,P,m,r.randrange(3))))
    for t in rows:
        a,f=gold(t);g,o=grade(t,a,f);assert g['success'] and not g['errors'],(t['id'],g,o)
        assert not grade(t,[],{})[0]['success'];assert clause(FN[t['family']],t['params']) in t['manual']
    dump('dev/new.jsonl',rows);print('参考答案全部通过',len(rows),collections.Counter((t['domain'],t['tier']) for t in rows))
if __name__=='__main__':main()
