"""개발 구간 통과 규칙만 확인 구간(2020-01-01~2026-12-21)에서 한 번 채점. Holm 보정."""
from p2_scan import *
from scipy.stats import norm
T=pd.read_csv("scan_dev.csv"); P=T[(T["mean"]>0)&(T.t>=2.5)&(T.n>=40)]; G=rules(); H0=pd.Timestamp("2020-01-01")
print("개발 통과",len(P)); res=[]
def base(sr,ts,a,b):
    v=[]
    for t in ts:
        x=load(t); r=sr[1](x); m=r.notna()&x.ok&(x.index>=a)&(x.index<=b); v+=list(r[m]-C)
    return np.mean(v)
for _,q in P.iterrows():
    k=(q.fam,q.rule); v,d,p=run(k,G[k],CORE,H0); o=summ(v,d); v4,d4,_=run(k,G[k],CORE,H0,c=.004)
    res.append((k,o,1-norm.cdf(o["t"]),v4.mean(),base(G[k],CORE,H0,END),sum(1 for n,m in p.values() if n>=3 and m>0),p))
res.sort(key=lambda z:z[2]); m=len(res); hp=0
for i,(k,o,p,m4,b,pos,per) in enumerate(res):
    hp=max(hp,min(1,p*(m-i))); print(line(k[1],o,34),f"| Holm p={hp:.3f} 비용0.4% {m4*100:+.2f} 아무 날이나 같은 기간 {b*100:+.2f} 플러스 종목 {pos}/17 SOXL {per['SOXL'][1]*100:+.2f}({per['SOXL'][0]}) KORU {per['KORU'][1]*100:+.2f}({per['KORU'][0]})")
print("\n참고(개발 미통과, 사후 열람 아님을 위해 이름만):", [r for r in T[(T.t<2.5)&(T.t>=2.0)].rule])
