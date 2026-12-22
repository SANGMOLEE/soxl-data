"""대형주 투매 신호를 처음 보는 1986~2004에서 확인 + 2005~ 사례 목록 + 실전용 세부."""
from lab2 import *
from s9_panic import fr as _f, S, A
N=pd.DataFrame({t:px(t).close.notna() for t in A}).fillna(False); g=load("^GSPC").index; fr=(S.sum(axis=1)/N.sum(axis=1)).reindex(g); nn=N.sum(axis=1).reindex(g)
print("종목 수",{y:int(nn[str(y)].iloc[0]) for y in(1986,1990,1995,2000,2005,2015,2025)})
def ev(t,a,b,th,h,sh=None):
    x=load(t).loc[a:b]; r=fwd(load(t),h).reindex(x.index)-C; e=r-r.mean(); m=(fr.reindex(x.index)>=th)&r.notna(); 
    if sh is not None: m&=sh(x.index)
    return summ(r[m].values,x.index[m]),cl_t(e[m].values,x.index[m]) if m.sum()>2 else np.nan
print("\n=== 확인 시험 1986~2004, 문턱 3.5%")
for t in("^NDX","^GSPC","^SOX"):
    for h in(1,2,5,20): o,te=ev(t,"1986","2004",.035,h); print(line(f"{t} {h}일",o,14),f"| 초과 t {te:+.1f}")
ex=lambda i:~((i>="1987-10-01")&(i<="1987-11-30"))
print("\n1987-10~11 뺌"); [print(line(f"^NDX {h}일",(q:=ev("^NDX","1986","2004",.035,h,ex))[0],14),f"| 초과 t {q[1]:+.1f}") for h in(1,5,20)]
ex2=lambda i:ex(i)&~((i>="2000-03-01")&(i<="2002-12-31"))
print("2000-03~2002도 뺌"); [print(line(f"^NDX {h}일",(q:=ev("^NDX","1986","2004",.035,h,ex2))[0],14),f"| 초과 t {q[1]:+.1f}") for h in(1,5,20)]
print("\n문턱별 ^NDX 다음 날 / 5일 (1986~2004 | 2005~2026)")
for th in(.01,.02,.035,.05,.07,.10):
    print(f"{th*100:4.1f}%↑ ",*[f"{h}일 {l}: {o['n']}건 {o.get('win',0)*100:.0f}% {o.get('mean',0)*100:+.2f}% t {te:+.1f} |" for h in(1,5) for l,a,b in(("전","1986","2004"),("후","2005","2026-12-21")) for o,te in [ev("^NDX",a,b,th,h)]])
print("\n=== 2005~ 신호일(3.5%↑)과 SOXL/TQQQ 다음 날·5일·20일"); q=fr[(fr>=.035)&(fr.index>="2010-03-11")]; X={t:px(t) for t in("SOXL","TQQQ","QQQ")}; V=raw("^VIX").close
for d in q.index: print(d.date(),f"비율 {fr[d]*100:4.1f}% VIX {V.get(d,np.nan):.0f} SOXL 당일 {X['SOXL'].r.get(d,np.nan)*100:+.1f}% | "+" | ".join(f"{t} "+"/".join(f"{fwd(X[t],h).get(d,np.nan)*100:+.1f}" for h in(1,5,20)) for t in("SOXL","TQQQ")))
print("\n=== D(SOXL)와의 관계: 신호일이면서 SOXL D인 날 / 아닌 날"); x=px("SOXL"); Ds=(x.r<=-.08)&(x.ibs<.2)&(x.r.shift(1)<0); m=(fr.reindex(x.index)>=.035)
for nm,k in(("투매 신호 & SOXL D",m&Ds),("투매 신호, SOXL D 아님",m&~Ds),("SOXL D인데 투매 신호 아님",Ds&~m),("SOXL D -10%↓ 투매 아님",Ds&~m&(x.r<=-.10))):
    for h in(1,5): r=fwd(x,h)-C; j=k&r.notna(); print(line(f"{nm} {h}일",summ(r[j].values,x.index[j]),34))
