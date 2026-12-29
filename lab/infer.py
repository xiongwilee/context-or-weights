"""Batched agent evaluation. Resumable, one JSON line per task.
python lab/infer.py RUN --arm manual --tasks data/dev/dev.jsonl [--adapter NAME] [--pool data/train/memory.jsonl --n 300]"""
import argparse,sys
from common import *
import mlx.core as mx
from mlx_lm import load
from mlx_lm.generate import BatchGenerator
MAX_CALLS=14;MAX_TOKENS=1024
def parse(raw):
    try:a=json.loads(raw.strip().removeprefix('```json').removeprefix('```').removesuffix('```'))
    except ValueError:return None
    return a if type(a)==dict else None
def main():
    p=argparse.ArgumentParser();p.add_argument('run');p.add_argument('--arm',required=True);p.add_argument('--tasks',required=True);p.add_argument('--adapter',default='');p.add_argument('--base',default='8b');p.add_argument('--pool',default='data/train/memory.jsonl');p.add_argument('--n',type=int,default=300);p.add_argument('--cap',type=int,default=12);p.add_argument('--conds',default='');p.add_argument('--limit',type=int,default=0)
    p.add_argument('--world',default='');p.add_argument('--domains',default='');p.add_argument('--route',default='',help='route file; with --as: only tasks wrongly sent to that domain');p.add_argument('--as',dest='as_',default='')
    p.add_argument('--proposals',default='',help='comma separated runs shown as reference plans');p.add_argument('--temp',type=float,default=0.);p.add_argument('--sample_seed',type=int,default=0)
    a=p.parse_args();out=ROOT/'outputs/runs'/(a.run+'.jsonl');out.parent.mkdir(parents=True,exist_ok=True)
    ts=tasks(a.tasks,a.conds,a.world,a.domains)
    if a.route:
        assert a.as_;to={(r['id'],r['cond']):r['to'] for r in read(ROOT/'outputs/routes'/(a.route+'.jsonl'))};ts=[t for t in ts if to[t['id'],t['cond']]==a.as_!=t['domain']]
    # One run may be filled by several adapters (one per domain), but every other setting must stay the same.
    fixed={k:v for k,v in vars(a).items() if k not in('adapter','domains','as_','cap','limit')};cf=out.with_suffix('.conf.json')
    if cf.exists():assert json.loads(cf.read_text())==fixed,'run exists with other settings'
    else:assert not out.exists() or not out.stat().st_size,'old run without settings';cf.write_text(json.dumps(fixed,ensure_ascii=False))
    done={(r['id'],r['cond']) for r in read(out)} if out.exists() else set()
    ts=[t for t in ts if (t['id'],t['cond']) not in done]
    props=[{(r['id'],r['cond']):r for r in read(ROOT/'outputs/runs'/(x+'.jsonl'))} for x in a.proposals.split(',') if x]
    random.Random(7).shuffle(ts);ts=ts[:a.limit] if a.limit else ts
    if props:assert all((t['id'],t['cond']) in d for t in ts for d in props),'proposals missing'
    if not ts:print('nothing to do');return
    R=Retriever(first(read(ROOT/a.pool),a.n)) if ARMS[a.arm][1] else None
    model,tok=load(str(MODELS[a.base]),adapter_path=str(ROOT/'outputs/adapters'/a.adapter) if a.adapter else None);mx.set_cache_limit(1024**3);mx.random.seed(a.sample_seed)
    def prompt(t):
        m=messages(t,a.arm,R)
        if props:m[0]['content']+='\n\n其他助手的参考方案（只供参考，可能有错，请自行查询资料核对后办理）：\n'+'\n'.join(f"方案{i+1}：{proposal(d[t['id'],t['cond']])}" for i,d in enumerate(props))
        return m
    g=BatchGenerator(model,stop_tokens=[[i] for i in tok.eos_token_ids],completion_batch_size=a.cap,prefill_batch_size=min(a.cap,4),prefill_step_size=1024,sampler=(lambda lp:mx.random.categorical(lp/a.temp)) if a.temp else None)
    live={};t0=time.time();n=0
    def put(s,cache=None):
        off=cache[0].offset if cache else 0;live[g.insert([s['ids'][off:]],[s['left']],caches=[cache])[0]]=(s,[])
    with out.open('a') as f:
        while ts or live:
            while ts and len(live)<a.cap:
                t=ts.pop();ids=list(start(tok,prompt(t)));put(dict(t=t,ids=ids,first=len(ids),left=MAX_TOKENS,ses=Session(t),trace=[],bad=0,inp=0))
            for r in g.next_generated():
                s,b=live[r.uid]
                if r.finish_reason!='stop':b.append(r.token)
                if not r.finish_reason:continue
                del live[r.uid];s['left']-=len(b);s['inp']+=len(s['ids']);raw=tok.decode(b);x=parse(raw);obs=final=None;rec=dict(text=raw)
                if x is None:
                    s['bad']+=1
                    if s['bad']==1:obs={'error':'只输出一个合法JSON对象'}
                elif 'tool' in x:rec['action']=x;obs=s['ses'].step(x)
                else:final=x
                if obs is not None:rec['obs']=obs
                s['trace'].append(rec)
                if obs is not None and s['ses'].calls<MAX_CALLS and s['left']>0 and r.finish_reason=='stop':
                    s['ids']+=b+[end_id(tok)]+reply(tok,js(obs));put(s,r.prompt_cache);continue
                t=s['t'];acts=[z['action'] for z in s['trace'] if 'action' in z];res,ob=grade(t,acts,final);assert ob==[z['obs'] for z in s['trace'] if 'action' in z]
                f.write(js(dict(id=t['id'],cond=t['cond'],domain=t['domain'],family=t['family'],signal=any(z['signal'] for z in t['records']),auth=t['auth'],adapter=a.adapter,**res,bad_json=s['bad'],first_input=s['first'],input=s['inp'],output=MAX_TOKENS-s['left'],final=final,trace=s['trace']))+'\n');f.flush();n+=1
                if n%36==0:print(n,'left',len(ts)+len(live),round(time.time()-t0),'s',flush=True)
    g.close();(out.with_suffix(('.'+(a.as_ or a.domains) if a.as_ or a.domains else '')+'.meta.json')).write_text(json.dumps(dict(vars(a),seconds=round(time.time()-t0),n=n,peak_gib=round(mx.get_peak_memory()/2**30,2),tasks_sha=sha(ROOT/a.tasks),adapter_sha=sha(ROOT/'outputs/adapters'/a.adapter/'adapters.safetensors') if a.adapter else None),ensure_ascii=False));print('done',n,round(time.time()-t0),'s')
if __name__=='__main__':main()
