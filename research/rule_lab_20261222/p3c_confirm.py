from lab import *
from p1_old_rules import D,pool
C=.002; r1=lambda x:fwd(x,1)
N="AMDL NVDX NVDU TSLR GGLL AAPU AMZU METU MSFU PLTU SMCX AVL TSMX MSTX BABX PTIR IONX RGTX HOOX".split()
OLD2="TSLL NVDL CONL MSTU BITX ETHU SOLT MUU BITU TSLT".split()
N=[t for t in N if os.path.exists(D_:=os.environ.get("RULELAB_DAILY","/tmp/w/daily/")+t+".csv") and len(raw(t))>60]
def show(nm,ts):
    v,d,n=pool(D,r1,ts); print(line(nm,summ(v,d),34)); P=0;M=0
    for t in ts:
        x=load(t); s=D(x)&r1(x).notna()
        if s.sum(): m,b,p=placebo(x,s,r1(x),4000); P+=b*s.sum(); M+=s.sum()
    print(f"   무작위 날 {P/M*100:+.2f}%  서로 다른 날짜 {d.nunique()}일  플러스 종목 {sum((r1(load(t))[D(load(t))]-C).mean()>0 for t in ts if n[t]>=3)}/{sum(n[t]>=3 for t in ts)}")
    k=~((d>="2026-11-01")&(d<"2026-12-01")); print(line("   2026-11 뺌",summ(v[k],d[k]),34)); k=d<"2026-01-01"; print(line("   2025년까지만",summ(v[k],d[k]),34)); k=~k; print(line("   2026년만",summ(v[k],d[k]),34))
    g=pd.Series(v,d).groupby(level=0).mean(); print(line("   날짜별 평균(하루 1표)",summ(g.values,g.index),34))
    v4=v-.002; print(f"   비용 0.4%면 평균 {v4.mean()*100:+.2f}%, 0.8%면 {(v-.006).mean()*100:+.2f}%")
def main():
    show("새 19종(확인 시험)",N); show("앞서 본 2배 10종",OLD2); show("SOXL",["SOXL"]); show("KORU",["KORU"]); show("233740 코스닥150레버리지",["233740.KS"])
    print("\n=== 묶음으로 굴리기: 신호 난 종목에 균등 분산, 신호 다음 날 종가 매도")
    S=load("SOXL"); 
    for nm,ts in (("SOXL",["SOXL"]),("SOXL+KORU",["SOXL","KORU"]),("SOXL+KORU+2배 29종",["SOXL","KORU"]+OLD2+N)):
        for a in ("2013-04-10","2022-08-10"):
            cal=S.index[S.index>=a]; R=pd.DataFrame({t:(fwd(load(t),1)-C).where(D(load(t))) for t in ts}).reindex(cal); r=R.mean(axis=1).shift(1).fillna(0)
            for f in (1,.5):
                q=(1+f*r).cumprod(); print(f"{nm:22s} {a}~ 자금 {f*100:.0f}%: 연 {(q.iloc[-1]**(252/len(q))-1)*100:+6.1f}% 최대낙폭 {(q/q.cummax()-1).min()*100:4.0f}% 매매일 {(r!=0).sum()} 하루 최악 {r.min()*f*100:+.1f}%")
if __name__=="__main__": main()
