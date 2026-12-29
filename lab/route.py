"""Intent routing by the untrained base model. Scores the first token of the three domain names, so the answer is always valid.
python lab/route.py NAME --tasks data/dev/dev.jsonl"""
import argparse
from common import *
import mlx.core as mx
from mlx_lm import load
def main():
    p=argparse.ArgumentParser();p.add_argument('name');p.add_argument('--tasks',required=True);p.add_argument('--conds',default='');p.add_argument('--world',default='');p.add_argument('--base',default='8b')
    a=p.parse_args();ts=tasks(a.tasks,a.conds,a.world);out=ROOT/'outputs/routes'/(a.name+'.jsonl');out.parent.mkdir(parents=True,exist_ok=True)
    model,tok=load(str(MODELS[a.base]));lab={d:tok.encode(n,add_special_tokens=False)[0] for d,n in DOM.items()};assert len(set(lab.values()))==3
    rows=[];seen={}
    for t in ts:
        if t['user'] not in seen:   # the same request under several conditions is routed once
            z=model(mx.array([start(tok,route_messages(t))]))[0,-1];s={d:z[i].item() for d,i in lab.items()};seen[t['user']]=(max(s,key=s.get),int(mx.argmax(z).item()) in lab.values())
        to,valid=seen[t['user']];rows.append(dict(id=t['id'],cond=t['cond'],domain=t['domain'],to=to,free_choice_valid=valid))
    out.write_text(''.join(js(r)+'\n' for r in rows));print(a.name,'正确',sum(r['to']==r['domain'] for r in rows),'/',len(rows),'自由输出即为合法领域',sum(r['free_choice_valid'] for r in rows))
if __name__=='__main__':main()
