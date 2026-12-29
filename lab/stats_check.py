"""False-positive rate and coverage of the interval, by simulation with pilot-like variances. No model, no test data."""
import sys
from concurrent.futures import ProcessPoolExecutor
from stats import *
# SDs on the success scale: training seed, rule, rule x method, rule x seed (4 cases per rule, correlated)
CASES=[('训练对训练 8种子',8,8,.08),('训练对训练 5种子',5,5,.08),('训练对未训练 8种子',8,1,.08),('训练对训练 8种子 无种子波动',8,8,0.)]
def one(a):
    (lab,sa,sc,sd),k,delta=a;g=np.random.default_rng([k,sa,sc,int(sd*100)]);F=48;bad=0;n=250;w=0;cov=0
    rule=g.normal(0,.28,(n,F))
    def mk(S,mu,s,i):
        m=g.normal(0,.12,F)   # rule x method
        p=np.clip(.45+mu+rule[i]+m+g.normal(0,s,(S,1))+g.normal(0,.22,(S,F)),0,1);return g.binomial(4,p)/4
    for i in range(n):
        A,C=mk(sa,delta,sd,i),mk(sc,0,sd if sc>1 else 0,i);c=compare(A,C,i,2000);bad+=c['lo']>0 or c['hi']<0;w+=c['half']
    return lab,delta,bad,n,w
if __name__=='__main__':
    jobs=[(c,k,d) for c in CASES for d in(0,.15) for k in range(8)];T={}
    with ProcessPoolExecutor(6) as ex:
        for l,d,b,n,w in ex.map(one,jobs):
            t=T.setdefault((l,d),[0,0,0]);t[0]+=b;t[1]+=n;t[2]+=w
    for (l,d),(b,n,w) in T.items():print(l,'真实差0：误报' if d==0 else '真实差约15：测出',f'{100*b/n:.1f}%','平均半宽',round(w/n,1))
