import collections
from common import *
def table(name):
    r=read(ROOT/'outputs/runs'/(name+'.jsonl'));o=[f'## {name} n={len(r)}']
    pc=lambda x,k='success':f"{sum(i[k] for i in x)}/{len(x)}={100*sum(i[k] for i in x)/max(1,len(x)):.0f}%"
    o.append(' 总 '+pc(r)+'  '+'  '.join(f'{c} '+pc([i for i in r if i['cond']==c]) for c in('same','changed','notice','new','cross') if any(i['cond']==c for i in r)))
    o.append(' 域 '+'  '.join(f'{DOM[d]} '+pc([i for i in r if i['domain']==d]) for d in DOM)+'  | 只看结果 '+pc(r,'value_ok')+'  异常处理对 '+pc([i for i in r if i['signal']],'signals_ok')+'  旧规则答案 '+pc([i for i in r if i['cond'] in('changed','notice')],'stale'))
    o.append(f" 越权{sum(i['unauthorized'] for i in r)} 虚报{sum(i['false_claim'] for i in r)} 错误写入{sum(i['wrong_write'] for i in r)} 坏JSON{sum(i['bad_json']>0 for i in r)} 工具报错题{sum(i['errors']>0 for i in r)} 首次输入{sum(i['first_input'] for i in r)//len(r)}");return '\n'.join(o)
if __name__=='__main__':
    import sys
    for n in sys.argv[1:]:print(table(n))
