"""Check every worked example and write the review document. No data set is generated and no model is used."""
import sys,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import shop,edu
def show(v):
    if type(v)==list and v and type(v[0])==dict:return '<br>'.join('，'.join(f'{k} {x}' for k,x in r.items()) for r in v)
    if type(v)==dict:return '，'.join(f'{k} {x}' for k,x in v.items())
    if type(v)==list:return '、'.join(map(str,v)) or '无'
    return str(v)
def section(R):
    o=[];n=0
    for s in dict.fromkeys(r[0] for r in R):
        o+=[f'### {s}','','|编号|用途|规则名|规则（粗体数字以后会变）|用户说|查到的信息|正确结果|','|---|---|---|---|---|---|---|']
        for sc,use,name,text,P,ask,d,fn,want in R:
            if sc!=s:continue
            n+=1;o.append(f"|{n}|{use}|{name}|{text.format(**{k:f'**{v}**' for k,v in P.items()})}|{ask}|"+'<br>'.join(f'{k}：'+('<br>' if type(v)==list and v and type(v[0])==dict else '')+show(v) for k,v in d.items())+f'|**{show(want)}**|')
        o.append('')
    return o
if __name__=='__main__':
    bad=0
    for lab,R in(('电商',shop.R),('教育',edu.R)):
        for r in R:
            got=r[7](r[6],**r[4])
            if got!=r[8]:bad+=1;print('不一致',lab,r[2],'程序',got,'手算',r[8])
        c=collections.Counter(r[1] for r in R);assert len(R)==40 and c=={'训练':24,'考试':16} and len({r[2] for r in R})==40,(lab,c)
        print(lab,len(R),dict(c),{s:tuple(sum(r[0]==s and r[1]==u for r in R) for u in('训练','考试')) for s in dict.fromkeys(r[0] for r in R)})
    if bad:sys.exit(1)
    out=Path(__file__).resolve().parents[2]/'plan/DOMAINS-v2.md';head,mid=(Path(__file__).parent/'head.md').read_text().split('<!--EDU-->')
    out.write_text(head+'\n'.join(section(shop.R))+'\n'+mid+'\n'.join(section(edu.R))+'\n'+'\n'+(Path(__file__).parent/'tail.md').read_text());print('手算与程序一致 80/80',out)
