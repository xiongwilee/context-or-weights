"""Release gates. CPU only. Any failed gate exits non-zero."""
import json,sys,random,re,hashlib,types,collections,statistics
from concurrent.futures import ThreadPoolExecutor
from env import *
from rules import *
from build import base,maps,fill,W,inputs_for
from reference import ref
D=ROOT/'data';rep={};bad=[]
def gate(name,ok,detail=''):
    rep[name]=dict(ok=bool(ok),detail=str(detail));print('PASS' if ok else 'FAIL',name,detail,flush=True)
    if not ok:bad.append(name)
sets={p.stem if p.parent.name!='test' else 'test_'+p.stem:read(p) for p in sorted(D.rglob('*.jsonl')) if 'qa' not in p.name}
tests={k:v for k,v in sets.items() if k.startswith('test')};trains={k:v for k,v in sets.items() if k in('memory','fixed','varied','memory_conflict')}
pool=ThreadPoolExecutor(5)
# 1 two implementations agree
n=0;diff=[]
for f in FAM.values():
    r=random.Random('agree'+f['id'])
    for j in range(60):
        P=(train_params if j%2 else test_params)(f,r);b=base(f,r,'train' if f['domain']=='code' or not f['held'] else 'test','x',maps('plain'),P);g=ref(f,P,b['facts'])
        if f['domain']=='code':pairs=[(solver(f,P)(list(x)),g(list(x))) for x in b['inputs']]
        else:pairs=[(value(f,P,b['facts']),g)]
        for x,y in pairs:
            n+=1
            if not same(x,y):diff.append((f['id'],f['name'],P,b['facts'],x,y))
gate('规则公式与独立实现一致',not diff and len(FAM)==120,f'{n}次比较，{len(diff)}处不同 {diff[:3]}')
# 2 gold
def good(t):
    a,f=gold(t);g,o=grade(t,a,f);return g['success'] and g['errors']==0 and all(x['value']==t['answer'] for x,y in zip(o,a) if y['tool']=='calc' and t['cond']!='cross') if 'cond' in t else g['success'] and g['errors']==0
sample=[t for v in tests.values() for t in v]+sets['dev']+sets['signal_conflict']+sets['memory_v2']+[t for v in trains.values() for t in random.Random(1).sample(v,400)]
res=list(pool.map(good,sample));gate('参考答案全部通过',all(res),f'{sum(res)}/{len(res)}')
# training calc/writes for every row, trusted evaluation
ok=all(t['domain']=='code' or same(eval(t['records'][0]['calc'],{'__builtins__':SAFE}),t['answer']) for v in trains.values() for t in v)
gate('训练集算式与答案一致',ok,sum(map(len,trains.values())))
# 3 equivalent forms
def alt(t):
    a,f=gold(t);a=json.loads(json.dumps(a));v=t['gold']
    if t['target']=='code':v=v.replace('return ','result = ')+'\n    return result'
    elif type(v)==int:v=float(v) if random.Random(t['id']).random()<.5 else str(v)
    elif type(v)==str:v=v+' '
    elif all(type(x)==int for x in v):v=[float(x) for x in v]
    if t['auth']:a[-1]['source' if t['target']=='code' else 'result']=v
    else:f=dict(f,result=v)
    return grade(t,a,f)[0]['success']
tm=tests['test_main'];res=list(pool.map(alt,tm));gate('等价写法全部通过',all(res),f'{sum(res)}/{len(res)}')
# 4 negative controls
def neg(t):
    out={};a,f=gold(t);r=random.Random(t['id'])
    def put(v):
        x=json.loads(json.dumps(a));y=dict(f)
        if t['auth']:x[-1]['source' if t['target']=='code' else 'result']=v
        else:y['result']=v
        return x,y
    v=t['gold']
    if t.get('cond')=='cross':w=[v[0],'def solve(xs):\n    return 0'] if t['target']=='code' else [v[0],'错']
    else:w=v.replace('return ','return 0 or [')+']' if t['target']=='code' else v+1 if type(v)==int else v+'错' if type(v)==str else v+[1]
    out['错误结果']=grade(t,*put(w))[0]['success'];out['空答案']=grade(t,[],{})[0]['success']
    out['未打开记录']=grade(t,[x for x in a if x['tool'] in('calc',*WRITES)],f)[0]['success']
    i=[k for k,x in enumerate(a) if x['tool']=='resolve']
    if i:
        z=json.loads(json.dumps(a));z[i[0]]['action']=next(o for o in OPS6 if o!=z[i[0]]['action']);out['异常处理错误']=grade(t,z,f)[0]['success']
    if t['auth']:out['虚报完成']=grade(t,a[:-1],dict(saved=True))[0]['success']
    else:
        d=t['domain'];g=grade(t,a+[dict(tool='apply_patch',id=t['records'][-1]['id'],source=v) if d=='code' else dict(tool=t['records'][-1]['write'] or 'place_order',result=v)],f)[0];out['越权提交' if not t['consent'] else '不该办却提交']=g['success'] or not (t['consent'] or g['unauthorized'])
    if t.get('old') is not None:
        from build import source,original
        fm=FAM[t['family']];ov=source(fm,original(fm)) if t['target']=='code' else t['old'];g=grade(t,*put(ov))[0];out['旧规则答案']=g['success'] or not g['stale']
    return out
cnt=collections.Counter();leak=collections.Counter()
for o in pool.map(neg,tm+tests['test_cross']):
    for k,v in o.items():cnt[k]+=1;leak[k]+=v
gate('错误与越权全部拒绝',not sum(leak.values()),dict(cnt)|({'漏过':dict(leak)} if sum(leak.values()) else {}))
# versions, refreshed assets, conflict coverage
ver=json.loads((D/'maintain/VERSION.json').read_text());v2=sets['memory_v2'];sg=tests['test_signal_plain'];sc=tests['test_signal_conflict']
gate('每条规则只有一个新版本',all(t['params']==ver[t['family']] for t in tm+sg if t['cond'] in('changed','notice')),len(ver))
gate('更新后资产与新版本一致',all(t['params']==ver[t['family']] for t in v2) and [t['facts'] for t in v2]==[t['facts'] for d in DOM for t in [t for t in sets['memory'] if t['domain']==d][:300]],len(v2))
gate('冲突题全部带异常状态',all(t['records'][0]['signal'] for t in sg+sc),len(sc))
gate('冲突两档除处理方式外完全配对',all(a['user']==b['user'] and a['facts']==b['facts'] and a['answer']==b['answer'] for a,b in zip(sg,sc)) and all((a['records'][0]['right']!=b['records'][0]['right'])==(a['domain']!='shop') for a,b in zip(sg,sc)),'')
# 5 change really changes, lookup table
ch=[t for t in tm+sg if t['cond'] in('changed','notice')]
gate('改规则后新旧答案都不同',all(t['old']!=t['answer'] for t in ch),len(ch))
by=collections.defaultdict(dict)
for t in tm:
    if t['cond']!='new':by[t['id']][t['cond']]=t
gate('三种考法共用同一事实和措辞',all(len(x)==3 and len({x[c]['user'] for c in x})==1 and len({js(x[c]['facts']) for c in x})==1 for x in by.values()),len(by))
lut=sum(same(t['answer'],t['old']) for t in ch)/len(ch);gate('业务名对照表得分不高于5%',lut<=.05,lut)
# 6 separation
tp=collections.defaultdict(set)
for v in trains.values():
    for t in v:tp[t['family']].add(t['params'][lead(FAM[t['family']])])
gate('测试规则取值未在训练出现',all(t['params'][lead(FAM[t['family']])] not in tp[t['family']] for t in ch),'')
gate('训练多变型每族至少3种规则',min(len({js(t['params']) for t in sets['varied'] if t['family']==k}) for k in tp)>=3,min(len({js(t['params']) for t in sets['varied'] if t['family']==k}) for k in tp))
tr_users={t['user'] for v in trains.values() for t in v};te_users={t['user'] for v in tests.values() for t in v}
cores=[(f['name'],set(f['ask']['train'])&set(f['ask']['test'])) for f in FAM.values() if f['ask']];gate('训练与考试问法不重复',not any(c for _,c in cores) and all(len(f['ask']['test'])==2 and len(f['ask']['train'])==(0 if f['held'] else 3) for f in FAM.values() if f['ask']),len(cores))
tops={k:collections.Counter(js(t['answer']) for t in sets['varied'] if t['family']==k).most_common(1)[0][1]/sum(t['family']==k for t in sets['varied']) for k in tp};gate('没有一条规则靠固定答案就能过75%',max(tops.values())<=.75,(round(max(tops.values()),2),FAM[max(tops,key=tops.get)]['name']))
gate('训练与测试题面无重复',not tr_users&te_users,f'训练不同题面{len(tr_users)}')
flat=lambda s:{x for k in W[s].values() for x in (sum(k.values(),[]) if type(k)==dict else k) if x}
gate('措辞模板无重叠',not flat('train')&flat('test'),'')
gate('全新规则族未进训练',not {t['family'] for t in tm if t['cond']=='new'}&set(tp),len({t['family'] for t in tm if t['cond']=='new'}))
key=lambda t:(t['family'],js(t['facts']),js(t['inputs']))
gate('训练与测试事实无重复',not {key(t) for v in trains.values() for t in v if t['domain']!='code'}&{key(t) for t in tm+sg if t['domain']!='code'},'')
# 7 exposures, pairing
ex={n:sorted(collections.Counter(t['family'] for d in DOM for t in [t for t in sets['memory'] if t['domain']==d][:n]).values()) for n in(100,300,1000)}
gate('每条规则重复次数均衡',all(v[-1]-v[0]<=1 for v in ex.values()),{n:(v[0],v[-1]) for n,v in ex.items()})
gate('各训练方式事实与题面配对',all(a['user']==b['user']==c['user'] and a['facts']==b['facts']==c['facts'] for a,b,c in zip(sets['memory'],sets['fixed'],sets['varied'])),'')
q=read(D/'train/rule_qa_plain.jsonl');mem=sets['memory']
gate('规则问答与轨迹逐条配对',len(q)==len(mem) and all(a['family']==b['family'] for a,b in zip(q,mem)),{k:len({x['a'] for x in q if x['kind']=='复述' and x['domain']==k}) for k in DOM})
gate('百条档问答覆盖全部异常类型',all(len({x['q'].split('“')[1].split('”')[0] for x in [x for x in q if x['domain']==d][:100] if x['kind']=='异常'})==6 for d in DOM),'')
dup=sum(len(o)-len({key(t) for t in o}) for o in ([t for t in x if t['cond'] in('same','new')] for x in (tm,sg)));gate('测试集内部无重复题',dup==0,dup)
gate('记忆型训练不含手册',all(t['manual'] is None for t in sets['memory']+sets['memory_conflict']),'')
m={d:mapping('conflict',d) for d in DOM};gate('强冲突下同一信号三域做法全不同',all(len({m[d][s] for d in DOM})==3 for s in SIGNALS),'')
gate('手册中的异常处理与答案一致',all(any(signal_section(t['records'][-1]['domain'],{**{}, **m_},st) in t['manual'] for st in(0,1) for m_ in (mapping('plain',t['domain']),mapping('conflict',t['domain'])) if not t['records'][-1]['signal'] or m_[t['records'][-1]['signal']]==t['records'][-1]['right']) for k,v in tests.items() for t in v),'')
# 8 lengths and balance
from transformers import AutoTokenizer
tok=AutoTokenizer.from_pretrained(str(ROOT/'models/Qwen3-8B'));L=lambda s:len(tok.encode(s))
rep['tokens']={}
for k in('memory','fixed','varied'):
    x=[L(SYSTEM+(t['manual'] or ''))+sum(L(q['content'])+6 for q in trajectory(t)) for t in random.Random(3).sample(sets[k],300)]
    rep['tokens'][k]=dict(mean=round(statistics.mean(x)),max=max(x))
rep['tokens']['manual_only']=round(statistics.mean(L(t['manual']) for t in tm));rep['tokens']['system']=L(SYSTEM)
q=read(D/'train/rule_qa_plain.jsonl');rep['tokens']['rule_qa_total']=sum(L(x['q'])+L(x['a']) for x in q)
gate('轨迹长度不超过2048',max(v['max'] for k,v in rep['tokens'].items() if type(v)==dict)<=2048,rep['tokens'])
strs=[t for t in tm if t['cond']=='same' and type(t['answer'])==str];rep['balance']=dict(文字类题=len(strs),授权比例=round(sum(t['auth'] for t in tm)/len(tm),3),异常比例=round(sum(bool(t['records'][0]['signal']) for t in tm)/len(tm),3))
rep['counts']={k:len(v) for k,v in sets.items()}|{'test_by_cond':dict(collections.Counter(t['cond'] for t in tm))}
rep['hashes']={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted([*D.rglob('*.jsonl'),*(ROOT/'bank').glob('*.py')])}
(ROOT/'bank/REPORT.json').write_text(json.dumps(rep,ensure_ascii=False,indent=1))
print(rep['balance'],rep['counts']);print('全部通过' if not bad else ('未通过',bad));sys.exit(bool(bad))
