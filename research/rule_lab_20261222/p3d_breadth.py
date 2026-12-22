from lab import *
from p1_old_rules import D
from p3c_confirm import N,OLD2
C=.002; EQ="SOXL TQQQ UPRO TNA TECL FAS KORU YINN EDC DRN CURE LABU".split()
B=pd.DataFrame({t:D(load(t)) for t in EQ}).fillna(False).astype(bool).sum(axis=1)
def go(nm,ts,a=None,b=None):
    v=[];d=[]
    for t in ts:
        x=load(t); r=fwd(x,1); s=D(x)&r.notna(); v+=list(r[s]-C); d+=list(x.index[s])
    s=pd.Series(v,pd.DatetimeIndex(d)); s=s[(s.index>=(a or "1900"))&(s.index<=(b or "2100"))]; k=B.reindex(s.index).fillna(0).values
    for lab_,m in (("폭 0~1",k<=1),("폭 2~3",(k>=2)&(k<=3)),("폭 4↑",k>=4)):
        g=s[m].groupby(level=0).mean(); print(line(f"{nm} {lab_}",summ(s[m].values,s.index[m]),40)); print(line("      하루 1표",summ(g.values,g.index),40))
go("주식형 12종 ~2019",EQ,None,"2019-12-31"); go("주식형 12종 2020~",EQ,"2020-01-01"); go("SOXL",["SOXL"]); go("KORU",["KORU"]); go("2배 29종",OLD2+N); go("SOXL·KORU 제외 10종",[t for t in EQ if t not in("SOXL","KORU")])
