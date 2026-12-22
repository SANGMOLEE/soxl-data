from lab import *
from p1_old_rules import D
from p3e_depth import get
VIX=raw("^VIX").close; C=.002
v=lambda s:VIX.reindex(s.index,method="ffill").values
for nm,t,lo in (("SOXL -10%↓","SOXL",-.10),("SOXL -8~-10%","SOXL",None),("SOXL -12%↓","SOXL",-.12),("KORU -8%↓","KORU",-.08),("KORU -10%↓","KORU",-.10)):
    s=get([t],-.10,-.08) if lo is None else get([t],-1,lo)
    print(line(nm,summ(s.values,s.index),30))
    for l,m in (("~2025",s.index<"2026"),("2026",s.index>="2026"),("VIX<25",v(s)<25),("VIX>=25",v(s)>=25)): print(line("   "+l,summ(s[m].values,s.index[m]),30))
s=get(["SOXL"],-1,-.15); print("\nSOXL -15%↓ 전 사례(다음 날 종가, 비용 뺀 %):"); r=load("SOXL").close.pct_change()
for d,x,q in zip(s.index,s.values,v(s)): print(d.date(),f"당일 {r[d]*100:+.1f}  VIX {q:.1f}  다음날 {x*100:+.1f}")
S,K=load("SOXL"),load("KORU")
def sim(ths,f):
    cal=S.index[S.index>="2013-04-10"]; r=pd.DataFrame({t:(fwd(load(t),1)-C).where(D(load(t),th)) for t,th in ths.items()}).reindex(cal).mean(axis=1).shift(1).fillna(0)*f; q=(1+r).cumprod()
    a=q.loc[:"2019-12-31"]; b=q.loc["2020":]; n=q.loc[:"2025-12-31"]
    return f"연 {(q.iloc[-1]**(252/len(q))-1)*100:+5.1f}% (2025년까지 {(n.iloc[-1]**(252/len(n))-1)*100:+5.1f}%, ~2019 {(a.iloc[-1]**(252/len(a))-1)*100:+5.1f}%, 2020~ {((b.iloc[-1]/a.iloc[-1])**(252/len(b))-1)*100:+5.1f}%) 최대낙폭 {(q/q.cummax()-1).min()*100:4.0f}% 매매 {(r!=0).sum()}일"
print("\n=== 계좌")
for ths in ({"SOXL":-.08},{"SOXL":-.10},{"SOXL":-.12},{"SOXL":-.08,"KORU":-.08},{"SOXL":-.10,"KORU":-.08},{"SOXL":-.12,"KORU":-.12}):
    for f in (1,.5): print(ths,f"자금 {f*100:.0f}%",sim(ths,f))
for f in (1,.5): print({"SOXL":-.10,"KORU":-.10},f"자금 {f*100:.0f}%",sim({"SOXL":-.10,"KORU":-.10},f))
for t in ("QQQ","SOXL"):
    c=load(t).close.loc["2013-04-10":]; n=c.loc[:"2025-12-31"]; print(t,"단순 보유 2025년까지 연",round(((n.iloc[-1]/n.iloc[0])**(252/len(n))-1)*100,1),"전체",round(((c.iloc[-1]/c.iloc[0])**(252/len(c))-1)*100,1))
