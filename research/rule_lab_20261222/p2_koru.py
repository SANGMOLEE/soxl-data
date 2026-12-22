"""N11 KORU 전용: 코스피 낮장(미국 개장 전에 끝남)·KORU 갭·전일 SOXX. 개발 2013-04~2019, 확인 2020~."""
from lab import *
C=.002; x=load("KORU"); k=load("^KS11"); sx=load("SOXX")
ks=k.close/k.close.shift(1)-1; ks=ks.reindex(x.index)          # 같은 날짜의 코스피 낮장은 그날 미국 개장 전에 끝난다
koc=(k.close/k.open-1).reindex(x.index); s1=sx.r.reindex(x.index).shift(1); s0=sx.r.reindex(x.index)
ewy=load("EWY"); 
R={}
for a in (.01,.02):
    R[f"코스피 낮장 ≤-{a*100:.0f}% → KORU 시가→종가"]=((ks<=-a),x.oc); R[f"코스피 낮장 ≥+{a*100:.0f}% → KORU 시가→종가"]=((ks>=a),x.oc)
    R[f"코스피 ≤-{a*100:.0f}% & KORU 갭≤-3% → 시가→종가"]=((ks<=-a)&(x.gap<=-.03),x.oc)
    R[f"전일 SOXX ≤-{a*100:.0f}% & 코스피 ≥0 → 시가→종가"]=((s1<=-a)&(ks>=0),x.oc); R[f"전일 SOXX ≥+{a*100:.0f}% & 코스피 ≤0 → 시가→종가"]=((s1>=a)&(ks<=0),x.oc)
    R[f"당일 SOXX ≤-{a*100:.0f}% → KORU 종가→다음 시가"]=((s0<=-a),overnight(x)); R[f"당일 SOXX ≥+{a*100:.0f}% → KORU 종가→다음 시가"]=((s0>=a),overnight(x))
    R[f"당일 SOXX ≤-{a*100:.0f}% & KORU 덜 빠짐(>-{a*100:.0f}%) → 종가→다음 종가"]=((s0<=-a)&(x.r>-a),fwd(x,1))
exp=(ks*3); R["갭이 코스피×3보다 3%p 넘게 낮음 → 시가→종가"]=((x.gap-exp<=-.03),x.oc); R["갭이 코스피×3보다 3%p 넘게 높음 → 시가→종가"]=((x.gap-exp>=.03),x.oc)
print("KORU 조합 수",len(R))
for nm,(s,r) in R.items():
    s=s&r.notna()&x.ok; a=s&(x.index<"2020"); b=s&(x.index>="2020"); o1,o2=summ(r[a]-C,x.index[a]),summ(r[b]-C,x.index[b])
    ok=o1["n"]>=20 and abs(o1["t"])>=2.5
    print(line(nm,o1,50)); 
    if ok: print(line("      ▶ 확인 구간",o2,50))
