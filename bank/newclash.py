"""Primary exam for splitting: unseen rules, every record abnormal, strong-conflict signal table. CPU only; prints counts, never content."""
import copy,collections
from build import *
def make():
    seed=(OUT/'test/SEED').read_text();m=maps('conflict');rows=[];old=collections.defaultdict(set)
    for t in read(OUT/'test/main.jsonl'):
        if t['cond']=='new':old[t['family']].add(js([t['facts'],t['inputs']]))
    for f in FAM.values():
        if not f['held']:continue
        used=set(old[f['id']])
        for j in range(4):
            r=random.Random(f'{seed}clash{f["id"]}{j}');P=test_params(f,r);b=base(f,r,'test',f'te-clash-{f["id"]}-{j}',m,P,force_signal=True,avoid=used);used.add(js([b['facts'],b['inputs']]))
            rows.append(dict(fill(b,f,P,m),cond='new',world='conflict',manual=manual(r,f,P,m,r.randrange(3))))
    return rows
if __name__=='__main__':
    rows=make();assert js(rows)==js(make()) and len(rows)==192 and len({t['id'] for t in rows})==192
    train={t['user'] for p in(OUT/'train').glob('*.jsonl') if 'qa' not in p.name for t in read(p)};names={t['family'] for t in read(OUT/'train/varied.jsonl')};n=collections.Counter()
    for t in rows:
        d=t['domain'];r=t['records'][0];right=mapping('conflict',d)[r['signal']];assert r['right']==right and t['family'] not in names and t['user'] not in train
        assert sum(signal_section(d,mapping('conflict',d),s) in t['manual'] for s in(0,1))==1 and any(rule_section(FAM[t['family']],t['params'],s) in t['manual'] for s in range(3))
        acts,f=gold(t);g,_=grade(t,acts,f);assert g['success'] and not g['errors'];n['参考通过']+=1
        i=next(k for k,z in enumerate(acts) if z['tool']=='resolve')
        for op in OPS6:
            if op!=right:z=copy.deepcopy(acts);z[i]['action']=op;assert not grade(t,z,f)[0]['success'];n['错误处理被拒']+=1
        assert not grade(t,[],{})[0]['success'];n[DOM[d]]+=1
    dump('test/new_clash.jsonl',rows);print(len(rows),'题',len({t['family'] for t in rows}),'条规则',dict(n))
