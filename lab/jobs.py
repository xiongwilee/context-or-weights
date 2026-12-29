"""The full run list, in plan order. Prints by default; --go runs what is not finished, one GPU job at a time.
python lab/jobs.py lr|exp1|exp2|exp3 [--go]      python lab/jobs.py freeze"""
import subprocess,sys
from common import *
S8=range(1001,1009);S5=range(1001,1006);D=list(DOM)
T=lambda name,arm,n,seed,lr,*x:['lab/train.py',name,'--arm',arm,'--n',str(n),'--seed',str(seed),'--lr',str(lr),*x]
E=lambda run,arm,file,*x:['lab/infer.py',run,'--arm',arm,'--tasks',f'data/{file}.jsonl',*x]
def lr():
    o=[]
    for r in('3e-5','1e-5','1e-4'):   # 1.7B cannot do unseen rules at all, so its rate is chosen on trained rules
        for s in(900,901):n=f'lr-full17-{r}-s{s}';o+=[T(n,'fixed',100,s,r,'--base','1.7b','--full'),E(n+'-dev','fixed','dev/dev','--adapter',n,'--base','1.7b')]
    for s in(901,902):   # with the pilot seed 900: three seeds to decide whether random rules become a primary comparison
        n=f'pilot4-varied-s{s}';o+=[T(n,'varied',100,s,'3e-5'),E(n+'-new','varied','dev/new','--adapter',n)]
    for r in('3e-5','1e-5','1e-4'):
        for a in('fixed','memory'):
            for s in(900,901,902):n=f'lr-{a}-{r}-s{s}';o+=[T(n,a,100,s,r),E(n+'-new',a,'dev/new','--adapter',n)]
    for s in(900,901,902):   # added after the first 26 runs, see plan/LR.md
        n=f'lr-varied-1e-5-s{s}';o+=[T(n,'varied',100,s,'1e-5'),E(n+'-new','varied','dev/new','--adapter',n)]
    return o
def exp1(L):
    o=[];old=('--conds','same,changed,notice')
    for a in('manual','both','none','examples','examples_new'):
        x=('--pool','data/maintain/memory_v2.jsonl') if a=='examples_new' else ()
        o+=[E(f'base-{a}-new',a,'test/main','--conds','new',*x),E(f'base-{a}-old',a,'test/main',*old,*x)]
    for n,arms in((100,dict(memory=S8,fixed=S8,varied=S8 if L.get('varied_primary') else S5)),(300,dict(memory=S5,fixed=S5))):
        for a,ss in arms.items():
            for s in ss:
                k=f'{a}-{n}-s{s}';o+=[T(k,a,n,s,L[a]),E(k+'-new',a,'test/main','--conds','new','--adapter',k)]
                if s<1004:o.append(E(k+'-old',a,'test/main',*old,'--adapter',k))
    return o
EX2=dict(clash=('test/new_clash',()),new=('test/new_conflict',()),old=('test/signal_conflict',('--conds','same')),cross=('test/cross',('--world','conflict')))
def exp2(L):
    o=[['lab/route.py','c-'+e,'--tasks',f'data/{f}.jsonl',*x] for e,(f,x) in EX2.items()]
    for s in S8:
        X={e:v for e,v in EX2.items() if e!='new' or s<1004}   # the diluted copy is secondary: first three seeds only
        for r in(16,48):
            k=f'cmix-r{r}-s{s}';o+=[T(k,'memory_conflict',100,s,L['memory'],'--rank',str(r))]+[E(f'{k}-{e}','memory',f,*x,'--adapter',k) for e,(f,x) in X.items()]
        for d in D:
            k=f'c{d}-s{s}';o.append(T(k,'memory_conflict',100,s,L['memory'],'--domains',d))
            for e,(f,x) in X.items():o+=[E(f'csplit-s{s}-{e}','memory',f,*x,'--domains',d,'--adapter',k),E(f'csplit-s{s}-{e}-wrong','memory',f,*x,'--route','c-'+e,'--as',d,'--adapter',k)]
    return o
def exp3(L):
    # Does experiment 1 replicate on another model size? Unseen rules, 4B LoRA, learning rates taken from 8B.
    o=[E(f'base4-{a}-new',a,'test/main','--conds','new','--base','4b') for a in('manual','both')]
    for s in S5:
        for a in('memory','fixed'):k=f's4-{a}-s{s}';o+=[T(k,a,100,s,L[a],'--base','4b'),E(k+'-new',a,'test/main','--conds','new','--base','4b','--adapter',k)]
    # Independent experts against one mixed model: 1.7B full fine-tuning, judged on trained rules only.
    b=('--base','1.7b');old=('--conds','same,changed',*b);o+=[E('base17-manual-old','manual','test/main',*old),['lab/route.py','e-old','--tasks','data/test/main.jsonl',*old]]
    for s in S5:
        k=f's17-fullmix-s{s}';o+=[T(k,'fixed',100,s,L['full'],*b,'--full'),E(k+'-old','fixed','test/main',*old,'--adapter',k)]
        for d in D:k=f's17-full{d}-s{s}';o+=[T(k,'fixed',100,s,L['full'],*b,'--full','--domains',d),E(f's17-experts-s{s}-old','fixed','test/main',*old,'--domains',d,'--adapter',k),E(f's17-experts-s{s}-old-wrong','fixed','test/main',*old,'--route','e-old','--as',d,'--adapter',k)]
    f='test/new_clash'   # MoA and its equal-compute control reuse the 8B domain adapters of experiment 2
    for s in(1001,1002,1003):
        for i,d in enumerate(D):
            o+=[E(f'moa-p{j}-s{s}','memory',f,'--domains',d,'--adapter',f'c{D[(i+j)%3]}-s{s}') for j in(1,2)]
            o.append(E(f'moa-s{s}','memory',f,'--domains',d,'--adapter',f'c{d}-s{s}','--proposals',f'moa-p1-s{s},moa-p2-s{s}'))
        for k in(1,2,3):o+=[E(f'try{k}-s{s}','memory',f,'--domains',d,'--adapter',f'c{d}-s{s}','--temp','0.7','--sample_seed',str(k)) for d in D]
        o.append(['lab/pick.py',f'best3-s{s}']+[f'try{k}-s{s}' for k in(1,2,3)])
    return o
FROZEN=ROOT/'plan/FROZEN.json'
def freeze():
    if FROZEN.exists():sys.exit('already frozen')
    lrs=json.loads((ROOT/'plan/LR.json').read_text());assert set(lrs)=={'memory','fixed','varied','full','varied_primary'}
    fs=sorted([*(ROOT/'data').rglob('*.jsonl'),*(ROOT/'bank').glob('*.py'),*(ROOT/'lab').glob('*.py'),ROOT/'plan/PLAN.md',ROOT/'plan/LR.json'])
    FROZEN.write_text(json.dumps(dict(time=time.strftime('%F %T'),lr=lrs,hashes={str(f.relative_to(ROOT)):sha(f) for f in fs}),ensure_ascii=False,indent=1));print('frozen',len(fs),'files')
def main():
    st=sys.argv[1]
    if st=='freeze':return freeze()
    go='--go' in sys.argv
    if go and st!='lr' and not FROZEN.exists():sys.exit('freeze first')
    L=json.loads(FROZEN.read_text())['lr'] if FROZEN.exists() else dict(memory='LR',fixed='LR',varied='LR',full='LR')
    J=lr() if st=='lr' else dict(exp1=exp1,exp2=exp2,exp3=exp3)[st](L);n=sum(j[0]=='lab/train.py' for j in J)
    print(st,'训练',n,'次，其他任务',len(J)-n,'个')
    for i,j in enumerate(J):
        if not go:
            if '--all' in sys.argv:print(' '.join(j))
            continue
        if j[0]=='lab/pick.py' and (ROOT/'outputs/runs'/(j[1]+'.jsonl')).exists():continue
        if j[0]=='lab/route.py' and (ROOT/'outputs/routes'/(j[1]+'.jsonl')).exists():continue
        print(f'[{i+1}/{len(J)}]',time.strftime('%m-%d %H:%M'),' '.join(j),flush=True);subprocess.run([sys.executable,'-B',*j],cwd=ROOT,check=True)
if __name__=='__main__':main()
