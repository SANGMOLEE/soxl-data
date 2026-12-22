"""D의 하락 깊이별 효과: SOXL / KORU / 다른 주식형 11종. 코로나 제외, 하루 1표도 함께. (사후)"""
from lab import *
C=.002; EQ=[t for t in CORE if t not in("NUGT","UCO","AGQ","TMF")]; ot=[t for t in EQ if t not in("SOXL","KORU")]
BINS=[(-.10,-.08),(-.12,-.10),(-.15,-.12),(-1,-.15)]
def get(ts,a,b):
    v=[];d=[]
    for t in ts:
        x=load(t); r=fwd(x,1); s=(x.r<=b)&(x.r>a)&(x.ibs<.2)&(x.r.shift(1)<0)&x.ok&r.notna(); v+=list(r[s]-C); d+=list(x.index[s])
    return pd.Series(v,pd.DatetimeIndex(d))
if __name__=="__main__":
    for nm,ts in (("SOXL",["SOXL"]),("KORU",["KORU"]),("다른 주식형 11종",ot)):
        for a,b in BINS+[(-1,-.08),(-1,-.12)]:
            s=get(ts,a,b); print(line(f"{nm} {b*100:.0f}%~{'' if a==-1 else f'{a*100:.0f}%'}",summ(s.values,s.index),30))
            if len(ts)>1:
                g=s.groupby(level=0).mean(); print(line("      하루 1표",summ(g.values,g.index),30)); k=~((s.index>="2020-02-20")&(s.index<="2020-04-30")); print(line("      코로나 뺌",summ(s.values[k],s.index[k]),30)); g=s[k].groupby(level=0).mean(); print(line("      코로나 빼고 하루 1표",summ(g.values,g.index),30))
