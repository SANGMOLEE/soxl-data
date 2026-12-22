from lab import *
from p1_old_rules import D,E,pool
from p1d_exits_short import pol,lim
C=.002; r1=lambda x:fwd(x,1); rng=np.random.default_rng(7)
def dplus(x,i): return pol(x,i)["D+ 첫날+10%면 정리, 아니면 (b)"]
print("=== D+ 청산: 신호일 vs 같은 변동성 무작위 날 (2천 회)")
for nm,ts in (("SOXL",["SOXL"]),("KORU",["KORU"]),("나머지 15종",[t for t in CORE if t not in("SOXL","KORU")])):
    real=[];dif=[];dt=[];sim=np.zeros(2000);n=0
    for t in ts:
        x=load(t); ok=(x.ok&x.s20.notna()).values.copy(); ok[-11:]=False; q=np.full(len(x),-1); q[ok]=pd.qcut(x.s20.values[ok],5,labels=False)
        ii=np.flatnonzero(D(x).values&ok); allv=np.full(len(x),np.nan); 
        cand=np.flatnonzero(ok); cand=cand if len(cand)<1500 else rng.choice(cand,1500,replace=False)
        for i in cand: allv[i]=dplus(x,i)
        for i in ii: p=pol(x,i); real.append(p["D+ 첫날+10%면 정리, 아니면 (b)"]); dif.append(real[-1]-p["D2 다음 날 종가"]); dt.append(x.index[i])
        for k in range(5):
            c=(q[ii]==k).sum(); pv=allv[(q==k)&~np.isnan(allv)]
            if c: sim+=rng.choice(pv,(2000,c)).sum(1)
        n+=len(ii)
    sim/=n; print(f"{nm:10s} {n}건 D+ {np.mean(real)*100:+.2f}% | 무작위 날 같은 청산 {sim.mean()*100:+.2f}% p={(np.sum(sim>=np.mean(real))+1)/2001:.4f} | D+ − D2 {np.mean(dif)*100:+.2f}%p t {cl_t(dif,dt):+.1f}")
print("\n=== 묶음별 D (문턱 그대로)")
g={"단일종목·코인 2배 10종":"TSLL NVDL CONL MSTU BITX ETHU SOLT MUU BITU TSLT","원자재·에너지 8종":"NUGT JNUG UCO AGQ BOIL UGL GDXU GUSH","주식형 3배(SOXL·KORU 제외) 17종":"TQQQ UPRO TNA TECL FAS YINN EDC DRN CURE LABU NAIL DPST HIBL WEBL DFEN RETL URTY"}
for nm,ts in g.items():
    ts=ts.split(); v,d,n=pool(D,r1,ts); print(line(nm,summ(v,d),36)); 
    P=[];M=[]
    for t in ts:
        x=load(t); s=D(x)&r1(x).notna(); 
        if s.sum(): m,b,p=placebo(x,s,r1(x),4000); P.append(b*s.sum()); M.append(s.sum())
    print(f"      무작위 날 평균 {sum(P)/sum(M)*100:+.2f}%")
    v,d,n=pool(D,r1,ts,"2022-08-01"); print(line("      2022-08 이후만",summ(v,d),36)); v,d,n=pool(E,lambda x:x.oc,ts); print(line("      E 규칙",summ(v,d),36))
print("\n=== 한국 상장 2배 ETF"); 
for t in ("122630.KS","233740.KS"):
    x=load(t)
    for th in (-.08,-.053,-.04): s=D(x,th)&r1(x).notna(); print(line(f"{t} 당일≤{th*100:.1f}%",summ(r1(x)[s]-C,x.index[s]),28))
print("\n=== 변동성과 D 효과"); r=[]
for t in CORE+LATE+g["단일종목·코인 2배 10종"].split():
    x=load(t); s=D(x)&r1(x).notna(); 
    if s.sum()>=10: r.append((t,x.r.std()*252**.5,(r1(x)[s]-C).mean(),s.sum()))
z=pd.DataFrame(r,columns=["t","vol","m","n"]); print("순위상관",z.vol.corr(z.m,method="spearman").round(2),"플러스 종목",(z.m>0).sum(),"/",len(z))
