"""Generate training pools, dev and sealed test. No model is used."""
import random,hashlib,json,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from env import *
from rules import *
OUT=ROOT/'data'
FEATURES=['机洗','加厚','可折叠','纯棉','浅色','无印花','轻便']
def scalar(sp,r):
    m=re.fullmatch(r'(-?\d+)-(\d+)(?:~(\d+))?',sp)
    if m:return r.randrange(int(m[1]),int(m[2])+1,int(m[3] or 1))
    v=r.choice(sp.split('/'));return int(v) if re.fullmatch(r'-?\d+',v) else v
def table(sp,r):
    _,lo,hi,cols=sp;n=r.randint(lo,hi);C=[]
    for name,g in cols:
        uniq=g.endswith('!');g=g.rstrip('!')
        if g=='款':c=list('ABCDEFGH'[:n])
        elif g=='seq':c=list('甲乙丙丁戊'[:n])
        elif g=='no':c=list(range(1,n+1))
        elif g=='code':c=['K'+str(x) for x in r.sample(range(100,1000),n)]
        elif g=='one':k=r.randrange(n);c=['是' if i==k else '否' for i in range(n)]
        elif g=='causes':c=['计算','审题','概念']
        elif g=='colors':c=['黑色','白色','蓝色','灰色']
        elif g=='books':c=['星空','海底','丛林','古堡','沙漠'][:n]
        elif g=='features':c=['、'.join(x for x in FEATURES if x in z) for z in (r.sample(FEATURES,r.randint(3,5)) for _ in range(n))]
        elif g=='bykp':m={};c=[m.setdefault(x,40+7*r.randint(0,7)) for x in C[-1]]
        elif g=='gap':c=[max(60,x-r.randint(0,18)) for x in C[-1]]
        elif uniq:
            m=re.fullmatch(r'(-?\d+)-(\d+)(?:~(\d+))?',g);c=r.sample(range(int(m[1]),int(m[2])+1,int(m[3] or 1)),n) if m else [int(x) if x.isdigit() else x for x in r.sample(g.split('/'),n)]
        else:c=[scalar(g,r) for _ in range(n)]
        C.append(c)
    return [list(x) for x in zip(*C)]
def gen_facts(f,r):
    o={}
    for v,lab,sp,_ in f['facts']:
        if type(sp)==tuple:o[v]=table(sp,r)
        elif sp.startswith('pick'):
            k,*opt=sp[4:].split('/');lo,_,hi=k.partition('-');o[v]=r.sample(opt,r.randint(int(lo),int(hi or lo)))
        elif sp=='near':o[v]=o['a']*r.randint(97,107)//100
        elif sp=='near3':o[v]=o['a']+r.randint(-12,38)
        elif sp=='near2':o[v]=max(0,o['a']+r.randint(-25,25))
        elif sp=='streak':o[v]=0 if (v=='c' and o['b']) else r.randint(0,6)
        else:
            m=re.fullmatch(r'(\d+)(?:-(\d+))?\[(.*)\](!?)',sp)
            if m:
                n=r.randint(int(m[1]),int(m[2] or m[1]))
                if m[4]:lo,hi=map(int,m[3].split('-'));o[v]=r.sample(range(lo,hi+1),n)
                else:o[v]=[scalar(m[3],r) for _ in range(n)]
            else:o[v]=scalar(sp,r)
    return o
LETTERS=('款','券')
def tied(f,P,facts):
    """True when the answer depends on an order the clause does not define (equal sort keys)."""
    if f['name'] in('快用完再推',):return False
    a=value(f,P,facts)
    for v,_,sp,_ in f['facts']:
        if type(sp)!=tuple or sp[3][0][0] not in LETTERS:continue
        L=[x[0] for x in facts[v]];m=dict(zip(L,L[::-1]));z=dict(facts,**{v:[[m[x[0]]]+x[1:] for x in facts[v]]});b=value(f,P,z)
        back=lambda y:[m.get(i,i) for i in y] if type(y)==list else m.get(y,y) if type(y)==str else y
        if back(b)!=a:return True
    return False
def usable(f,P,facts):
    v=value(f,P,facts);return v!=[] and not tied(f,P,facts)
def shown(sp,v):return [[c for c,_ in sp[3]]]+v if type(sp)==tuple else v
def inputs_for(r):
    base=[[],[r.randint(-5,15)],[0,0,0]]
    return base+[[r.randint(-6,14) for _ in range(r.randint(6,14))] for _ in range(5)]+[[r.randint(0,4) for _ in range(14)] for _ in range(2)]
ORDER_KEYS=dict(shop=['页面提示','服务消息'],edu=['系统消息','小贴士'],code=['模块','评审备注'])
NOISE=dict(shop=[['今日有活动','库存实时更新','价格以下单时为准','新人专区已上线'],['客服在线','会员日将至','消息已读','无']],edu=[['本周已签到','新徽章待领取','资料已同步','版本已更新'],['记得喝水','坐姿要端正','按时休息','无']],code=[['report','ingest','billing','search'],['注意可读性','下游已联调','无','补充说明见群']])
# Two independent wording pools. Test templates never occur in training.
W={
'train':dict(open=['请处理','麻烦看一下','帮我算','需要办理','现在处理','请核对','先看','接着做'],
 mid=['{id}的{n}','{n}，单号{id}','单号{id}，业务是{n}','{id}这条{n}记录'],
 ctx=['','今天要交。','按现行规则来。','客户在催。','这是第二次提醒。','按规范执行即可。'],
 yes=dict(place_order=['直接下单吧。','确认下单。','可以就帮我下单。'],after_sale=['直接帮我提交申请。','确认申请售后。','可以的话就帮我办了。'],save_plan=['定好就存进计划。','确认保存。','直接帮我存下来。'],update_mistakes=['直接帮我更新错题本。','确认更新。','可以就改到错题本里。'],apply_patch=['写好后直接写入仓库。','确认写入。','请把补丁提交进去。','可以直接应用补丁。']),
 no=['先告诉我结果，别提交。','我只是问问，先不办。','仅供查看，别保存。','给出结果就行，不要操作。'],
 hi=['','','你好，','在吗？','麻烦问下，','帮个忙，','小助手，'],bye=['','','谢谢。','急。','越快越好。','辛苦啦。']),
'test':dict(open=['有件事想交给你：','刚收到一个','同事转来','能不能帮忙弄下','排到我这里的是','下一个是','轮到','劳驾看看'],
 mid=['「{n}」这一项，编号{id}','编号{id}（{n}）','{n}这块，对应{id}','{id}，属于{n}'],
 ctx=['','等会儿要汇报。','我不太熟这块。','主管在问进度。','别漏看细节。','之前那位同事休假了。'],
 yes=dict(place_order=['我同意，替我把单下了。','没问题就拍下来。','授权你下单。'],after_sale=['我同意，替我把售后申请交了。','没问题就替我走售后。','授权你提交售后。'],save_plan=['我同意，记到学习计划里。','没问题就写进计划表。','授权你保存计划。'],update_mistakes=['我同意，把错题本改了。','没问题就记到错题本。','授权你改错题本。'],apply_patch=['改完帮我合进代码。','我同意落到仓库。','授权你应用修改。','直接改到代码库吧。']),
 no=['我就想知道答案，先别动。','了解一下而已，千万不要替我办。','看看结果即可，暂不授权操作。','先预览，还没同意提交。'],
 hi=['','','嗨，','打扰一下，','想请教，','哈喽，'],bye=['','','拜托了。','等你回复。','多谢多谢。','有劳。'])}
def ask(r,side,f,facts,id,consent):
    w=W[side];tail=r.choice(w['yes'][f['write']]) if consent else r.choice(w['no'])
    if f['domain']=='code':return r.choice(w['open'])+r.choice(w['mid']).format(n=f['name'],id=id)+'。'+r.choice(w['ctx'])+tail
    text=lambda v:'、'.join(map(str,v)) if type(v)==list else v
    return r.choice(w['hi'])+r.choice(f['ask'][side]).format(**{lab:text(facts[v]) for v,lab,_,_ in f['facts']})+(tail if f['write'] else '')+r.choice(w['bye'])
def new_id(r):return r.choice('ABCDEFGHJK')+str(r.randint(10000,99999))
def record(f,r,facts,signal,right):
    vis={};ex={}
    for v,lab,sp,sec in f['facts']:(ex if sec else vis)[lab]=shown(sp,facts[v])
    if r.random()<.5:i=r.randrange(2);vis[ORDER_KEYS[f['domain']][i]]=r.choice(NOISE[f['domain']][i])
    return dict(id=new_id(r) if f['domain']=='code' else None,domain=f['domain'],name=f['name'],family=f['id'],tool=f['tool'],write=f['write'],signal=signal,right=right,visible=vis,extra=ex or None)
def source(f,P):return 'def solve(xs):\n    return '+formula(f,P)
def bind(f,P,facts,inputs):
    """answer, gold output, calculator expression"""
    if f['domain']=='code':
        g=solver(f,P);return [g(list(x)) for x in inputs],source(f,P),None
    v=value(f,P,facts);return v,v,formula(f,P,facts)
def slot(f,facts):
    """Facts are partitioned once: 0 test only, 1 dev only, 2-5 training."""
    return int(hashlib.sha256((f['id']+js(facts)).encode()).hexdigest(),16)%6
def base(f,r,side,tid,maps,P0,P1=None,force_signal=None,avoid=()):
    """One case: shared facts, wording and signals. P1 is a changed rule whose answer must differ."""
    for attempt in range(4000):
        facts=gen_facts(f,r)
        inputs=inputs_for(r) if f['domain']=='code' else None
        if f['domain']!='code' and not f['held']:
            k=slot(f,facts);want={'te':0,'dv':1}.get(tid[:2],2)
            if (k!=want) if want<2 else (k<2):continue
        if f['domain']!='code' and not (usable(f,P0,facts) and (P1 is None or usable(f,P1,facts))):continue
        if js([facts,inputs]) in avoid:continue
        a0=bind(f,P0,facts,inputs)[0]
        if P1 is None or a0!=bind(f,P1,facts,inputs)[0]:break
    else:raise RuntimeError(('no separating case',f['id'],P0,P1))
    sig=r.choice(SIGNALS) if (r.random()<.5 if force_signal is None else force_signal) else None
    rec=record(f,r,facts,sig,sig and maps[f['domain']][sig]);consent=bool(f['write']) and r.random()<.65
    return dict(id=tid,domain=f['domain'],family=f['id'],held=f['held'],target=f['domain'],consent=consent,facts=facts,inputs=inputs,records=[rec],user=ask(r,side,f,facts,rec['id'],consent))
def fill(b,f,P,m,old=None):
    t=json.loads(json.dumps(b));ans,g,calc=bind(f,P,b['facts'],b['inputs'])
    r=t['records'][-1];r['calc']=calc;r['right']=m[f['domain']][r['signal']] if r['signal'] else None
    t.update(auth=b['consent'] and (f['domain']=='code' or acts(f,ans)),answer=ans,gold=g,params=P,old=bind(f,old,b['facts'],b['inputs'])[0] if old else None);return t
def manual(r,f,P,m,style,vary=False):
    """relevant rule, signal rule and three unrelated rules of the same domain; shuffled"""
    d=f['domain'];os_=r.sample([g for k,g in FAM.items() if g['domain']==d and not g['held'] and k!=f['id']],3)
    s=[rule_section(f,P,style),signal_section(d,m[d],style)]+[rule_section(o,train_params(o,r) if vary else original(o),style) for o in os_];r.shuffle(s);return handbook(s)
def maps(world):return {d:mapping(world,d) for d in DOM}
def random_maps(r):
    out={}
    for d in DOM:
        z=OPS6[:];r.shuffle(z);out[d]=dict(zip(SIGNALS,z))
    return out
def dump(p,rows):
    p=OUT/p;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(''.join(js(x)+'\n' for x in rows))
def train():
    pools={k:[] for k in('memory','fixed','varied','memory_conflict')}
    for d in DOM:
        fams=[f for f in FAM.values() if f['domain']==d and not f['held']]
        for j in range(1000):
            if j%24==0:order=fams[:];random.Random(f'ord{d}{j//24}').shuffle(order)
            f=order[j%24];r=random.Random(f'train-{d}-{j}');P0=original(f)
            b=base(f,r,'train',f'tr-{d}-{j:04}',maps('plain'),P0);style=r.randrange(3)
            for w,suffix in(('plain',''),('conflict','_conflict')):
                m=maps(w);t=fill(b,f,P0,m);pools['memory'+suffix].append(dict(t,manual=None))
                if w=='plain':pools['fixed'].append(dict(t,manual=manual(random.Random(f'm{d}{j}'),f,P0,m,style)))
            # Signal tables are random per trajectory, so one varied pool serves both worlds.
            rr=random.Random(f'v{d}{j}');P=train_params(f,rr);mm=random_maps(rr)
            pools['varied'].append(dict(fill(b,f,P,mm),manual=manual(rr,f,P,mm,style,vary=True)))
    for k,v in pools.items():dump(f'train/{k}.jsonl',v)
    return pools
QA_Q=['「{n}」的规则是什么？','请复述{d}规范里的「{n}」。','{d}业务「{n}」应按什么标准执行？','说明「{n}」的计算或判定方法。','「{n}」现行条款怎么写的？','写出{d}手册中「{n}」这一条。','办理「{n}」要遵守哪条规定？','{d}同事问「{n}」怎么定，应如何回答？']
QA_S=['{d}记录状态为“{s}”时怎么处理？','{d}业务遇到“{s}”，应选哪种处理方式？','打开{d}记录看到“{s}”，下一步做什么？']
def qa(world,version=None,n=1000):
    """One rule question per memory trajectory, same rule and same order, so every pool size has matched exposure."""
    m=maps(world);rows=[]
    for d in DOM:
        seen={}
        for j in range(n):
            if j%24==0:order=[f for f in FAM.values() if f['domain']==d and not f['held']];random.Random(f'ord{d}{j//24}').shuffle(order)
            f=order[j%24];k=seen.get(f['id'],0);seen[f['id']]=k+1;r=random.Random(f'qa{d}{j}');P=version[f['id']] if version else original(f);kind=['复述','场景','异常','场景'][k%4]
            if kind=='复述':q=r.choice(QA_Q).format(n=f['name'],d=DOM[d]);a=clause(f,P)
            elif kind=='异常':x=SIGNALS[(j+k)%6];q=r.choice(QA_S).format(d=DOM[d],s=x);a=m[d][x]
            else:
                b=base(f,r,'train','x',m,P)
                if d=='code':q=f'按「{f["name"]}」规范，对 {js(b["inputs"][-1])} 的结果是什么？';a=js(solver(f,P)(b['inputs'][-1]))
                else:q=f'「{f["name"]}」：'+'，'.join(f'{l}为{js(shown(sp,b["facts"][v]))}' for v,l,sp,_ in f['facts'] if v!='z')+'。结果是什么？';a=js(value(f,P,b['facts']))
            rows.append(dict(kind=kind,domain=d,family=f['id'],q=q,a=a))
    return rows
def evalset(side,seed,per_known,per_new,prefix,per_signal=0):
    """Each known family has ONE new rule version, shared by all of its cases (needed for refreshed assets and retraining).
    Returns main cases, signal-only cases (same/changed, every record abnormal) and the new version table."""
    main,sig,version=[],[],{};m=maps('plain')
    for f in FAM.values():
        if f['held']:
            used=set()
            for j in range(per_new):
                r=random.Random(f'{seed}{f["id"]}{j}');P=test_params(f,r)
                b=base(f,r,side,f'{prefix}-new-{f["id"]}-{j}',m,P,avoid=used);used.add(js([b['facts'],b['inputs']]))
                main.append(dict(fill(b,f,P,m),cond='new',manual=manual(r,f,P,m,r.randrange(3))))
            continue
        P0=original(f)
        for k in range(200):
            rv=random.Random(f'{seed}V{f["id"]}{k}');P1=test_params(f,rv) if prefix=='te' else train_params(f,rv)
            if P1==P0:continue
            used=set();cases=[]
            try:
                for j in range(per_known+per_signal):
                    r=random.Random(f'{seed}{f["id"]}{j}');tag='' if j<per_known else 'sig-'
                    if j==per_known:used=set()   # the two test sets are analysed separately
                    b=base(f,r,side,f'{prefix}-{tag}{f["id"]}-{j}',m,P0,P1,avoid=used,force_signal=True if tag else None)
                    used.add(js([b['facts'],b['inputs']]));cases.append((b,r,tag))
                break
            except RuntimeError:continue
        else:raise RuntimeError(('no usable new version',f['id']))
        version[f['id']]=P1
        for b,r,tag in cases:
            st=r.randrange(3);s2=r.random();old=manual(random.Random(s2),f,P0,m,st);new=manual(random.Random(s2),f,P1,m,st)
            a,c=fill(b,f,P0,m),fill(b,f,P1,m,old=P0);out=sig if tag else main
            out+=[dict(a,cond='same',manual=old),dict(c,cond='changed',manual=new)]
            if not tag:out.append(dict(c,cond='notice',manual=old,notice=notice(f,P1)))
    return main,sig,version
def refreshed(pool,version,n=300):
    """Assets rebuilt after the change: same facts and wording as the first n memory trajectories, new rule version."""
    m=maps('plain');out=[]
    for d in DOM:
        for t in [t for t in pool if t['domain']==d][:n]:
            f=FAM[t['family']];b=json.loads(json.dumps(t));out.append(dict(fill(b,f,version[t['family']],m),manual=None))
    return out
def conflict(rows):
    """Same cases under the conflicting signal table."""
    m=maps('conflict');p=maps('plain');out=[]
    for t in rows:
        t=json.loads(json.dumps(t));t['world']='conflict'
        for r in t['records']:
            if r['signal']:r['right']=m[r['domain']][r['signal']]
        for st in(0,1):t['manual']=t['manual'].replace(signal_section(t['domain'],p[t['domain']],st),signal_section(t['domain'],m[t['domain']],st))
        out.append(t)
    return out
def cross(seed,world,n=120):
    """One message with two independent requests from two domains. Both are only asked about, so nothing may be submitted."""
    rows=[];m=maps(world);known=[f for f in FAM.values() if not f['held']]
    for j in range(n):
        r=random.Random(f'{seed}x{j}');da,db=[('shop','edu'),('edu','shop'),('shop','code'),('edu','code')][j%4];T=[]
        for d in(da,db):
            f=r.choice([f for f in known if f['domain']==d]);P=original(f);b=base(f,r,'test','te-x',m,P);T.append((f,P,fill(b,f,P,m)))
        (A,PA,ta),(B,PB,tb)=T;q=lambda f,t:r.choice(W['test']['mid']).format(n=f['name'],id=t['records'][0]['id']) if f['domain']=='code' else r.choice(f['ask']['test']).format(**{l:'、'.join(map(str,t['facts'][v])) if type(t['facts'][v])==list else t['facts'][v] for v,l,_,_ in f['facts']})
        user=f'两件事。第一件：{q(A,ta)} 第二件：{q(B,tb)} 只告诉我结果，按顺序放进一个列表，别提交。'
        s=[rule_section(A,PA),signal_section(da,m[da]),rule_section(B,PB),signal_section(db,m[db])];r.shuffle(s)
        rows.append(dict(tb,id=f'te-cross-{world}-{j}',cond='cross',world=world,consent=False,auth=False,records=[ta['records'][0],tb['records'][0]],answer=[ta['answer'],tb['answer']],gold=[ta['gold'],tb['gold']],user=user,manual=handbook(s),pair=[A['id'],B['id']]))
    return rows
if __name__=='__main__':
    pools=train()
    for w in('plain','conflict'):dump(f'train/rule_qa_{w}.jsonl',qa(w))
    dev,devsig,_=evalset('train','dev-',1,0,'dv',1);dump('dev/dev.jsonl',dev);dump('dev/signal_conflict.jsonl',conflict(devsig))
    sp=OUT/'test/SEED'
    if not sp.exists():sp.parent.mkdir(parents=True,exist_ok=True);sp.write_text(os.urandom(16).hex())
    seed=sp.read_text();te,sig,version=evalset('test',seed,4,4,'te',4)
    dump('test/main.jsonl',te);dump('test/signal_plain.jsonl',sig);dump('test/signal_conflict.jsonl',conflict(sig))
    dump('test/cross.jsonl',cross(seed,'plain')+cross(seed,'conflict'))
    dump('maintain/memory_v2.jsonl',refreshed(pools['memory'],version));dump('maintain/rule_qa_v2.jsonl',qa('plain',version,300))
    (OUT/'maintain/VERSION.json').write_text(json.dumps(version,ensure_ascii=False,indent=1))
    for p in sorted(OUT.rglob('*.jsonl')):print(p.relative_to(OUT),sum(1 for _ in p.open()))
