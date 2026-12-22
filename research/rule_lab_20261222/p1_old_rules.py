"""1부: D · E 규칙을 만든 종목(SOXL)과 만들 때 쓰지 않은 종목에 그대로 적용."""
from lab import *
C=0.002
def D(x,th=-.08,pz=.2,prev=True): return (x.r<=th)&(x.ibs<pz)&x.ok&((x.r.shift(1)<0)|(not prev))
def Dv(x,k=2.0,pz=.2): return (x.r<=-k*x.s20)&(x.ibs<pz)&x.ok&(x.r.shift(1)<0)
def E(x,p=-.12,g=-.03): return (x.r.shift(1)<=p)&(x.gap<=g)&x.ok
def Ev(x,k=2.0,g=.5): return (x.r.shift(1)<=-k*x.s20.shift(1))&(x.gap<=-g*x.s20)&x.ok
def pool(sig,ret,ts,since=None,until=None):
    v=[];d=[];n={}
    for t in ts:
        x=load(t); s=sig(x)&ret(x).notna()
        if since: s&=x.index>=since
        if until: s&=x.index<=until
        v+=list(ret(x)[s]-C); d+=list(x.index[s]); n[t]=int(s.sum())
    return np.array(v),pd.DatetimeIndex(d),n
r1=lambda x:fwd(x,1); oc=lambda x:x.oc
if __name__=="__main__":
    print("=== D (종가 -8%↓, 하위 20%, 전일 하락 → 다음 날 종가), 비용 0.2%")
    for t in CORE+LATE+["SPXL","URTY","JNUG","INDL","TSLL","NVDL","CONL","MSTU","BITX","ETHU","SOLT","MUU","BITU","TSLT"]:
        x=load(t); s=D(x)&r1(x).notna()
        if s.sum()<3: print(f"{t:6s} {int(s.sum())}건"); continue
        m,b,p=placebo(x,s,r1(x)); print(line(t,summ(r1(x)[s]-C,x.index[s]),7),f"| 무작위 {b*100:+.2f} p={p:.3f}")
    ot=[t for t in CORE if t!="SOXL"]
    for nm,ts in (("SOXL 제외 16종",ot),("반도체·기술 제외(TQQQ,TECL,UPRO 뺌)",[t for t in ot if t not in("TQQQ","TECL","UPRO")]),("17종 전부",CORE)):
        for a,b in ((None,None),(None,"2019-12-31"),("2020-01-01",None)):
            v,d,n=pool(D,r1,ts,a,b); print(line(f"D 합산 {nm} {a or ''}~{b or ''}",summ(v,d),60))
        v,d,n=pool(D,r1,ts); k=~((d>="2020-02-20")&(d<="2020-04-30")); print(line("   코로나(2020-02-20~04-30) 뺌",summ(v[k],d[k]),60))
    print("--- 종목별 조건 분해 (합산, SOXL 제외 16종)")
    for nm,s in (("전일 하락 조건 없음 → 전일 상승만",lambda x:D(x,prev=False)&(x.r.shift(1)>=0)),("저가권 아님(위치≥0.2)",lambda x:(x.r<=-.08)&(x.ibs>=.2)&(x.r.shift(1)<0)&x.ok),
                 ("변동성 비례: -2σ↓",Dv),("변동성 비례: -1.5σ↓",lambda x:Dv(x,1.5)),("변동성 비례: -2.5σ↓",lambda x:Dv(x,2.5))):
        v,d,n=pool(s,r1,ot); print(line(nm,summ(v,d),60))
    for k in (1.5,2,2.5):
        v,d,n=pool(lambda x:Dv(x,k),r1,["SOXL"]); print(line(f"SOXL 변동성 비례 -{k}σ",summ(v,d),60))
    print("\n=== E (전일 -12%↓ & 갭 -3%↓ → 시가→종가)")
    for t in CORE+LATE+["TSLL","NVDL","CONL","MSTU","BITX","ETHU","SOLT","MUU"]:
        x=load(t); s=E(x)&oc(x).notna()
        if s.sum()<3: print(f"{t:6s} {int(s.sum())}건"); continue
        m,b,p=placebo(x,s,oc(x)); print(line(t,summ(oc(x)[s]-C,x.index[s]),7),f"| 무작위 {b*100:+.2f} p={p:.3f}")
    for nm,ts in (("SOXL 제외 16종",ot),("17종",CORE)):
        for a,b in ((None,None),(None,"2019-12-31"),("2020-01-01",None)):
            v,d,n=pool(E,oc,ts,a,b); print(line(f"E 합산 {nm} {a or ''}~{b or ''}",summ(v,d),60))
        v,d,n=pool(E,oc,ts); k=~((d>="2020-02-20")&(d<="2020-04-30")); print(line("   코로나 뺌",summ(v[k],d[k]),60))
    for nm,s in (("갭 -3%보다 얕음/갭업",lambda x:(x.r.shift(1)<=-.12)&(x.gap>-.03)&x.ok),("전일 -12~-15",lambda x:E(x)&(x.r.shift(1)>-.15)),("전일 -15↓",lambda x:E(x)&(x.r.shift(1)<=-.15)),("변동성 비례(전일 -2σ, 갭 -0.5σ)",Ev),("전일 하락 무관, 갭 -3%↓만",lambda x:(x.gap<=-.03)&x.ok)):
        v,d,n=pool(s,oc,ot); print(line("  "+nm,summ(v,d),60))
