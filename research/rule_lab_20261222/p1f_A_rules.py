"""1부-5: A2·A3·A4·A5 를 다른 종목에 적용 + D 매매 변동성."""
from lab import *
from p1_old_rules import D
C=.002; VIX=raw("^VIX").close; EQ=[t for t in CORE if t not in("NUGT","UCO","AGQ","TMF")]; ot=[t for t in EQ if t!="SOXL"]
def go(nm,ts,sig,ret,c=C):
    v=[];d=[]
    for t in ts:
        x=load(t); r=ret(x); s=sig(x,VIX.reindex(x.index).ffill())&r.notna()&x.ok; v+=list(r[s]-c); d+=list(x.index[s])
    print(line(nm,summ(v,d),58))
bear=lambda x:x.close<x.ma200; dd=lambda x:x.close/x.close.rolling(252,min_periods=120).max()-1
for nm,ts in (("SOXL",["SOXL"]),("다른 주식형 12종",ot)):
    print(f"[{nm}]")
    go("A2 하락장·VIX≥25 롱 10일",ts,lambda x,v:bear(x)&(v>=25)&(dd(x)<=-.5),lambda x:fwd(x,10))
    go("A2 대조: 아무 날 롱 10일",ts,lambda x,v:x.close>0,lambda x:fwd(x,10))
    go("A3 하락장·변동성 100%↑ & 갭 +3%↑ 시가→종가",ts,lambda x,v:bear(x).shift(1,fill_value=False)&(x.s20*252**.5>=1)&(x.gap>=.03),lambda x:x.oc)
    go("A4 -15%↓·전일 하락·저가권 → 다음 날 종가",ts,lambda x,v:(x.r<=-.15)&(x.r.shift(1)<0)&(x.ibs<.2),lambda x:fwd(x,1),0)
    go("A4 -15%↓·전일 하락·저가권 아님 → 다음 날 종가",ts,lambda x,v:(x.r<=-.15)&(x.r.shift(1)<0)&(x.ibs>=.2),lambda x:fwd(x,1),0)
    go("A5 +15%↑ 다음 날 종가까지 더 들기",ts,lambda x,v:x.r>=.15,lambda x:fwd(x,1),0)
    go("A5 +15%↑ & 하락장, 다음 날까지 더 들기",ts,lambda x,v:(x.r>=.15)&bear(x),lambda x:fwd(x,1),0)
for t in ("SOXL","KORU"):
    x=load(t); v=(fwd(x,1)[D(x)]-C).dropna(); print(t,"D 1회 표준편차 %.1f%%"%(v.std()*100),"연속 손실 최장",max(len(list(g)) for k,g in __import__("itertools").groupby(v<=0) if k),"하위 10%% %.1f%%"%(v.quantile(.1)*100))
