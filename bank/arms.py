"""Exact prompt for each comparison arm. The gold answer and task condition never enter a prompt."""
import re
from collections import Counter
from env import *
# arm -> (manual by default, retrieved examples, receives the new manual or notice after a change)
ARMS=dict(none=(0,0,0),manual=(1,0,1),examples=(0,1,1),both=(1,1,1),memory=(0,0,1),fixed=(1,0,1),varied=(1,0,1),
          examples_new=(0,1,0),retrained=(0,0,0))   # refreshed examples / retrained weights, nothing else
def grams(s):
    s=re.sub(r'[A-Z]\d{5}','',s);return Counter(s[i:i+2] for i in range(len(s)-1))
class Retriever:
    """Character bigram overlap against the original-rule training pool, same domain not assumed."""
    def __init__(self,pool):
        self.p=pool;self.g=[grams(t['user']) for t in pool];df=Counter(k for g in self.g for k in g);self.w={k:1/v for k,v in df.items()}
    def __call__(self,t,k=4):
        q=grams(t['user']);s=[(-sum(self.w.get(x,0) for x in q if x in g),i) for i,g in enumerate(self.g)]
        return [self.p[i] for _,i in sorted(s)[:k]]
def render(t):return '\n'.join(('用户/工具：' if m['role']=='user' else '助手：')+m['content'] for m in trajectory(t))
def system(t,arm,retrieve=None):
    man,ex,told=ARMS[arm];s=SYSTEM;c=t.get('cond')
    if man or told and c in('changed','new','cross') and arm!='memory' or arm=='memory' and c in('changed','new'):s+='\n\n'+t['manual']
    if told and c=='notice':s+='\n\n'+t['notice']
    if ex:s+='\n\n历史办理示例：\n'+'\n---\n'.join(render(x) for x in retrieve(t))
    return s
def route_messages(t):
    """Router with a service catalogue. It never sees the record, manual or label."""
    cat='\n'.join(DOM[d]+'：'+'、'.join(dict.fromkeys(f['name'] if d=='code' else f['scene'] for f in FAM.values() if f['domain']==d)) for d in DOM)
    return [dict(role='system',content='判断请求属于哪个领域，只输出 电商、教育、编程 中的一个。\n业务目录：\n'+cat),dict(role='user',content=t['user'])]
def messages(t,arm,retrieve=None):return [dict(role='system',content=system(t,arm,retrieve)),dict(role='user',content=t['user'])]
def training_messages(t,arm):return [dict(role='system',content=system(t,arm))]+trajectory(t)
if __name__=='__main__':
    import random
    mem=read(ROOT/'data/train/memory.jsonl');R=Retriever([t for d in DOM for t in [t for t in mem if t['domain']==d][:300]])
    dev=read(ROOT/'data/dev/dev.jsonl');hit=[sum(x['family']==t['family'] for x in R(t)) for t in dev]
    print('检索4条中同规则的平均条数',sum(hit)/len(hit),'至少1条',sum(h>0 for h in hit)/len(hit))
    for t in dev:
        for a in ARMS:
            s=system(t,a,R);c=t['cond']
            assert ('业务手册' in s)==(a in('manual','both','fixed','varied') or c=='changed' and a in('examples','memory')),(a,c)
            assert ('规则变更通知' in s)==(c=='notice' and a not in('none','examples_new','retrained'))
    r=random.Random(8);o=['# 人工抽查表','','每域 30 题，取自训练集（多变查阅型）和开发集，不含测试题。请看：条款是否通顺无歧义，答案是否正确，题面是否自然。','']
    vr=read(ROOT/'data/train/varied.jsonl')
    for d in DOM:
        o+=[f'## {DOM[d]}','']
        by={}
        for t in r.sample([t for t in vr if t['domain']==d],1000):by.setdefault(t['family'],t)
        for i,t in enumerate(list(by.values())+r.sample([t for t in dev if t['domain']==d and t['cond']=='changed'],6),1):
            rule=next(l for l in t['manual'].split('\n') if FAM[t['family']]['name'] in l)
            o+=[f'### {i}. {FAM[t["family"]]["name"]}','',f'- 题面：{t["user"]}',f'- 条款：{rule}',f'- 记录：`{js(t["records"][0]["visible"])}`'+(f' 用户资料：`{js(t["records"][0]["extra"])}`' if t['records'][0]['extra'] else ''),f'- 参考：`{js(t["gold"])}`' ,'- 结论：☐ 正确　☐ 有问题：','']
    (ROOT/'bank/REVIEW.md').write_text('\n'.join(o))
