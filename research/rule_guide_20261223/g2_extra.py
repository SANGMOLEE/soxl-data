"""KORU 과잉 하락 대 다음 한국장, 손절을 붙였을 때, 05:30 신호의 사례, 여름·겨울 시각."""
import sys; sys.path.insert(0,"../rule_lab_20261222")
from lab import *
C=.002
def S(nm,v): v=v.dropna(); print(line(nm,summ(v.values,v.index),40))
x=load("KORU"); k=raw("^KS11").close; kr=k.pct_change(); D=(x.r<=-.08)&(x.ibs<=.2)&(x.r.shift(1)<0)&x.ok
r=pd.DataFrame([(d,x.gap[d],x.oc[d],x.r[d],kr.iloc[k.index.searchsorted(d,side="right")],x.open.shift(-1)[d]/x.close[d]-1,x.close.shift(-1)[d]/x.close[d]-1) for d in x.index[D]],columns="d gap intr r ksn on nx".split()).set_index("d")
print("KORU D 37일: 당일 갭",round(r.gap.mean()*100,2),"미국장 중 하락",round(r.intr.mean()*100,2),"÷3 =",round(r.intr.mean()/3*100,2),"| 다음 한국장 코스피 평균",round(r.ksn.mean()*100,2),"중앙",round(r.ksn.median()*100,2),"(미국장중÷3 중앙",round(r.intr.median()/3*100,2),")")
print("코스피가 미국장 중 하락분의 1/3보다 덜 빠진 날",int((r.ksn>r.intr/3).sum()),"/",len(r)); m=r.ksn>r.intr/3; S(" 덜 빠진 날의 KORU 다음 날",r.nx[m]-C); S(" 더 빠진 날",r.nx[~m]-C); print(r.tail(12).mul(100).round(1))
for t in ("SOXL","KORU"):
    x=load(t); o,h,l,c=[x[a].shift(-1) for a in("open","high","low","close")]; print()
    for th in (.08,.10):
        d=(x.r<=-th)&(x.ibs<=.2)&(x.r.shift(1)<0)&x.ok; S(f"{t} -{th*100:.0f}% 손절 없음",fwd(x,1)[d]-C)
        for s in (.05,.08,.10): e=x.close; v=pd.Series(np.where(o<=e*(1-s),o/e-1,np.where(l<=e*(1-s),-s,c/e-1)),x.index); S(f"   손절 -{s*100:.0f}%",v[d]-C)
        g=pd.Series(np.where(o/x.close-1>0,o/x.close-1,c/x.close-1),x.index); S("   오르며 시작하면 시가 매도, 아니면 종가",g[d]-C); S("   다음 시가 매도",(o/x.close-1)[d]-C)
