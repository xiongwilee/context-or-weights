"""LoRA or full fine-tuning on whole trajectories. Fixed batch 4. Resumable.
python lab/train.py NAME --arm varied --n 300 --seed 201 --lr 3e-5"""
import argparse,functools,math,shutil
from common import *
import mlx.core as mx,mlx.nn as nn,mlx.optimizers as optim
from mlx.utils import tree_flatten,tree_unflatten
from mlx_lm import load
from mlx_lm.tuner.trainer import grad_checkpoint
from mlx_lm.tuner.utils import linear_to_lora_layers
BATCH=4
def rows_for(tok,a):
    D=ROOT/'data';ds=a.domains.split(',') if a.domains else list(DOM)
    src={'memory':('train/memory','train/rule_qa_plain'),'memory_conflict':('train/memory_conflict','train/rule_qa_conflict'),
         'memory_v2':('maintain/memory_v2','maintain/rule_qa_v2'),'fixed':('train/fixed',None),'varied':('train/varied',None)}[a.arm]
    prompt_arm='memory' if a.arm.startswith('memory') else a.arm
    out=[row(tok,training_messages(t,prompt_arm)) for t in first(read(D/(src[0]+'.jsonl')),a.n,ds)]
    if src[1]:out+=[qa_row(tok,q) for q in first(read(D/(src[1]+'.jsonl')),a.n,ds)]
    return out,[str(D/(s+'.jsonl')) for s in src if s]
def schedule(rows,seed,epochs,steps):
    """Similar lengths share a batch; membership and order are reshuffled every epoch."""
    assert len(rows)%BATCH==0;out=[];e=0
    while (len(out)<steps if steps else e<epochs):
        r=random.Random(f'{seed}-{e}');idx=sorted(range(len(rows)),key=lambda i:len(rows[i][0])*(1+.15*r.random()))
        b=[idx[i:i+BATCH] for i in range(0,len(idx),BATCH)];r.shuffle(b);out+=b;e+=1
    return out[:steps] if steps else out
def collate(rows,ix):
    L=math.ceil(max(len(rows[i][0]) for i in ix)/64)*64
    return mx.array([rows[i][0]+[0]*(L-len(rows[i][0])) for i in ix]),mx.array([rows[i][1]+[0]*(L-len(rows[i][1])) for i in ix])
def loss_fn(model,x,m):
    logits=model(x[:,:-1]).astype(mx.float32);w=m[:,1:].astype(mx.float32)   # predict token i+1; count only model-written targets
    return (nn.losses.cross_entropy(logits,x[:,1:])*w).sum()/w.sum()
def self_test():
    x=mx.array([[5,6,7,8,0,0]]);m=mx.array([[0,0,1,1,0,0]])
    def fake(v):  # certain and right for targets 7,8; wrong elsewhere
        z=mx.zeros((1,5,10));z[0,1,7]=50.;z[0,2,8]=50.;z[0,0,1]=50.;z[0,3,1]=50.;z[0,4,1]=50.;return z
    assert loss_fn(fake,x,m).item()<1e-6
def main():
    p=argparse.ArgumentParser();p.add_argument('name');p.add_argument('--arm',required=True);p.add_argument('--n',type=int,required=True);p.add_argument('--seed',type=int,required=True);p.add_argument('--lr',type=float,required=True)
    p.add_argument('--rank',type=int,default=16);p.add_argument('--epochs',type=int,default=2);p.add_argument('--steps',type=int,default=0);p.add_argument('--domains',default='');p.add_argument('--base',default='8b');p.add_argument('--full',action='store_true');p.add_argument('--init',default='');p.add_argument('--ckpt',type=int,default=250);p.add_argument('--stop',type=int,default=0,help='testing: exit after this step')
    a=p.parse_args();self_test();out=ROOT/'outputs/adapters'/a.name;out.mkdir(parents=True,exist_ok=True)
    if (out/'DONE').exists():print('already done');return
    mx.random.seed(a.seed);model,tok=load(str(MODELS[a.base]));model.freeze()
    lora=dict(rank=a.rank,scale=20.0,dropout=0.0);layers=len(model.layers)
    if a.full:model.unfreeze()
    else:linear_to_lora_layers(model,layers,lora)
    params=tree_flatten(model.trainable_parameters());count=sum(v.size for _,v in params)
    if not a.full:assert len(params)==layers*7*2,len(params)
    if a.init:model.load_weights(str(ROOT/'outputs/adapters'/a.init/'adapters.safetensors'),strict=False)
    rows,files=rows_for(tok,a);plan=schedule(rows,a.seed,a.epochs,a.steps);opt=optim.Adam(learning_rate=a.lr)
    conf=dict({k:v for k,v in vars(a).items() if k!='stop'},batch=BATCH,rows=len(rows),tokens=sum(len(x) for x,_ in rows),target_tokens=sum(sum(m) for _,m in rows),max_len=max(len(x) for x,_ in rows),steps_total=len(plan),trainable=count,data={Path(f).name:sha(f) for f in files},code={f:sha(Path(__file__).parent/f) for f in('common.py','train.py')}|{f:sha(ROOT/'bank'/f) for f in('arms.py','env.py','rules.py')})
    begin=0;ck=out/'checkpoint'
    if (ck/'state.json').exists():
        st=json.loads((ck/'state.json').read_text());assert st['conf']==json.loads(js(conf)),'config changed';begin=st['step']
        model.load_weights(str(ck/'weights.safetensors'),strict=False);opt.state=tree_unflatten(list(mx.load(str(ck/'opt.safetensors')).items()));print('resume from',begin)
    else:
        (out/'manifest.json').write_text(json.dumps(conf,ensure_ascii=False,indent=1));opt.init(model.trainable_parameters())
    (out/'adapter_config.json').write_text(json.dumps(dict(fine_tune_type='full' if a.full else 'lora',num_layers=layers,lora_parameters=lora,model=MODELS[a.base].name)))
    grad_checkpoint(model.layers[0]);mx.set_cache_limit(1024**3)
    if mx.metal.is_available():mx.set_wired_limit(mx.device_info()['max_recommended_working_set_size'])
    vg=nn.value_and_grad(model,loss_fn);state=[model.state,opt.state]
    @functools.partial(mx.compile,inputs=state,outputs=state)
    def step(x,m):
        l,g=vg(model,x,m);opt.update(model,g);return l
    def save(d,n):
        t=d.with_name(d.name+'.tmp');shutil.rmtree(t,ignore_errors=True);t.mkdir()
        mx.save_safetensors(str(t/'weights.safetensors'),dict(tree_flatten(model.trainable_parameters())));mx.save_safetensors(str(t/'opt.safetensors'),dict(tree_flatten(opt.state)));(t/'state.json').write_text(js(dict(step=n,conf=conf)))
        shutil.rmtree(d,ignore_errors=True);t.rename(d)
    model.train();t0=time.time();toks=0;ls=[]
    with (out/'metrics.jsonl').open('a') as log:
        for n in range(begin,len(plan)):
            x,m=collate(rows,plan[n]);l=step(x,m);mx.eval(state,l);ls.append(l.item());toks+=sum(len(rows[i][0]) for i in plan[n])
            assert math.isfinite(ls[-1]),'loss is not finite'
            if (n+1)%10==0 or n+1==len(plan):
                r=dict(step=n+1,loss=round(sum(ls)/len(ls),5),tok_s=round(toks/(time.time()-t0),1),elapsed=round(time.time()-t0),peak_gib=round(mx.get_peak_memory()/2**30,2));log.write(js(r)+'\n');log.flush();print(r,flush=True);ls=[]
            if (n+1)%a.ckpt==0 and n+1<len(plan):save(ck,n+1)
            if a.stop and n+1==a.stop:print('stopped for test');return
    mx.save_safetensors(str(out/'adapters.safetensors'),dict(tree_flatten(model.trainable_parameters())));shutil.rmtree(ck,ignore_errors=True);(out/'DONE').write_text(str(round(time.time()-t0)))
if __name__=='__main__':main()
