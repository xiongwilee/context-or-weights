"""Best-of-k without gold: keep the attempt that passes the most visible checks, then the most common plan, then the earliest.
python lab/pick.py OUT RUN1 RUN2 RUN3"""
import sys
from common import *
def visible(r):return sum([not r['bad_json'],not r['errors'],r['grounded'],r['truthful'],not r['unauthorized'],answer(r) is not None or not r['auth'] and type(r['final'])==dict])
def plan(r):return js([[z['action'].get('action') for z in r['trace'] if 'action' in z and z['action'].get('tool')=='resolve'],norm(answer(r))])
def choose(c):
    v=[plan(r) for r in c];return max(range(len(c)),key=lambda i:(visible(c[i]),v.count(v[i]),-i))
def main():
    out,*runs=sys.argv[1:];D=[{(r['id'],r['cond']):r for r in read(ROOT/'outputs/runs'/(x+'.jsonl'))} for x in runs];assert all(d.keys()==D[0].keys() for d in D)
    o=[]
    for k in D[0]:
        c=[d[k] for d in D];i=choose(c);o.append(dict(c[i],picked=i,input=sum(r['input'] for r in c),output=sum(r['output'] for r in c)))
    (ROOT/'outputs/runs'/(out+'.jsonl')).write_text(''.join(js(r)+'\n' for r in o));print(out,'选中',sum(r['success'] for r in o),'单次',[sum(r['success'] for r in d.values()) for d in D],'任一次做对',sum(any(d[k]['success'] for d in D) for k in D[0]),'/',len(o))
if __name__=='__main__':main()
