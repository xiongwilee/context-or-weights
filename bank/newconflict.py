"""Strong-conflict copies of the unseen-rule cases: only the signal table (and the right handling) changes.
CPU only, no model. Prints counts, never case content."""
import copy,sys
from build import *
def make(src,dst):
    rows=[t for t in read(OUT/src) if t['cond']=='new'];new=conflict(rows);n=dict(题数=len(rows),规则=len({t['family'] for t in rows}),带异常=0,处理方式改变=0,参考通过=0,错误处理被拒=0,旧处理被拒=0)
    assert len(new)==len(rows)
    for a,b in zip(rows,new):
        d=b['domain'];sec=[signal_section(d,mapping('conflict',d),s) for s in(0,1)];old=[signal_section(d,mapping('plain',d),s) for s in(0,1)]
        assert sum(b['manual'].count(s) for s in sec)==1 and (d=='shop' or not any(s in b['manual'] for s in old))
        x,y=copy.deepcopy(a),copy.deepcopy(b);y.pop('world')
        for s,o in zip(sec,old):x['manual']=x['manual'].replace(o,s)
        for t in(x,y):
            for r in t['records']:r['right']=None
        assert x==y,'something else changed'
        acts,f=gold(b);g,_=grade(b,acts,f);assert g['success'] and not g['errors'];n['参考通过']+=1
        r=b['records'][0]
        if r['signal']:
            n['带异常']+=1;assert r['right']==mapping('conflict',d)[r['signal']];i=next(k for k,z in enumerate(acts) if z['tool']=='resolve')
            for op in OPS6:
                if op==r['right']:continue
                z=copy.deepcopy(acts);z[i]['action']=op;assert not grade(b,z,f)[0]['success']
            n['错误处理被拒']+=1
            if a['records'][0]['right']!=r['right']:
                n['处理方式改变']+=1;assert not grade(b,*gold(a))[0]['success'];n['旧处理被拒']+=1
    dump(dst,new);print(dst,n)
if __name__=='__main__':
    make('dev/new.jsonl','dev/new_conflict.jsonl');make('test/main.jsonl','test/new_conflict.jsonl')
