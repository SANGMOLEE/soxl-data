"""R11 거울 D(급등 다음 날 숏), R12 3배 ETF 괴리, R13 비트코인 주말, R19 FTLT 뜯어보기."""
from lab2 import *
import lab2
lab2.BEG=pd.Timestamp("2009-01-01"); EQ=[t for t in CORE if t not in("NUGT","UCO","AGQ","TMF")]
for k in (.08,.10,.15): d,a=panel(EQ,lambda x:(x.r>=k)&(x.ibs>.8)&(x.close<x.ma200),lambda x:fwd(x,1),short=True); judge("R11",f"+{k*100:.0f}%↑ 상단마감 200일선 아래 → 다음 날 숏",d,a,15); s=a[a.t=="SOXL"]; print(line("        SOXL만",summ(s.net.values,s.index),30))
def dev3(x): u=load(U[x.t.iloc[0]]).r.reindex(x.index); m={"UCO":2,"AGQ":2,"NUGT":3,"KORU":3,"BRZU":3,"ERX":3}.get(x.t.iloc[0],3); return x.r-m*u
E3=["SOXL","TQQQ","UPRO","TNA","TECL","FAS","YINN","EDC","DRN","CURE","TMF"]
for nm,s,sh in (("괴리 ≤-0.5% → 다음 날 롱",lambda x:dev3(x)<=-.005,False),("괴리 ≥+0.5% → 다음 날 숏",lambda x:dev3(x)>=.005,True)): d,a=panel(E3,s,lambda x:fwd(x,1),short=sh); judge("R12",nm,d,a)
b=raw("BTC-USD").close
def wk(x):
    fri=b.reindex(x.index-pd.Timedelta(days=3)).values; sun=b.reindex(x.index-pd.Timedelta(days=1)).values; return pd.Series(np.where(x.index.weekday==0,sun/fri-1,np.nan),index=x.index)
T4=["TQQQ","SOXL","COIN","MSTR"]
for nm,s,sh in (("BTC 주말 ≤-5% → 월요일 시가→종가 숏",lambda x:wk(x)<=-.05,True),("BTC 주말 ≥+5% → 월요일 시가→종가 롱",lambda x:wk(x)>=.05,False)): d,a=panel(T4,s,lambda x:x.oc,short=sh); judge("R13",nm,d,a,15); print("        종목별",{t:(len(z),round(z.net.mean()*100,2)) for t,z in a.groupby("t")})
final()
