"""N6 추세 보유, N12 순환매, 두 구간 성적 (연수익·최대낙폭·샤프)."""
from lab import *
C=.002; D1=("2010-06-01","2019-12-31"); D2=("2020-01-01","2026-12-21")
def perf(r):
    r=r.dropna(); e=(1+r).cumprod(); y=len(r)/252
    return dict(cagr=e.iloc[-1]**(1/y)-1 if e.iloc[-1]>0 else -1,mdd=(e/e.cummax()-1).min(),sh=r.mean()/r.std()*252**.5 if r.std()>0 else np.nan)
f=lambda p:f"연 {p['cagr']*100:+6.1f}% 낙폭 {p['mdd']*100:4.0f}% 샤프 {p['sh']:+.2f}"
print("=== N6: 기초지수 종가>N일선이면 다음 날 보유 (전환 때마다 0.1%)"); win={}
for t in CORE:
    x=load(t); u=load(U[t]).close
    print(t); 
    for nm in ("단순 보유",50,100,150,200):
        if nm=="단순 보유": r=x.r
        else:
            pos=(u>u.rolling(nm).mean()).reindex(x.index).shift(1).fillna(False).astype(float); r=pos*x.r-pos.diff().abs().fillna(0)*C/2
        a,b=perf(r.loc[slice(*D1)]),perf(r.loc[slice(*D2)])
        if nm=="단순 보유": B=(a,b)
        else: win.setdefault(nm,[]).append((t,a["sh"]>B[0]["sh"],b["sh"]>B[1]["sh"],a["mdd"]>B[0]["mdd"] and b["mdd"]>B[1]["mdd"]))
        if nm=="단순 보유" or t in("SOXL","KORU","TQQQ","UPRO"): print(f"   {str(nm):8s} 개발 {f(a)} | 확인 {f(b)}")
for k,v in win.items(): print(k,"일선: 두 구간 모두 샤프 개선",sum(a and b for _,a,b,_ in v),"/17, 두 구간 모두 낙폭 감소",sum(m for *_,m in v),"/17", [t for t,a,b,_ in v if a and b])
print("\n=== N12: 월말 M개월 수익률 1위(플러스일 때만), 없으면 현금")
for ts,nm in ((CORE,"17종"),(["SOXL","TQQQ","UPRO","TNA","TECL","FAS","KORU","YINN","TMF"],"주요 9종")):
    X=pd.DataFrame({t:load(t).close for t in ts}).dropna(how="all"); R=X.pct_change(fill_method=None); me=pd.Series(X.index,X.index).groupby(X.index.to_period("M")).last()
    eq=perf(R.mean(axis=1).loc[slice(*D1)]),perf(R.mean(axis=1).loc[slice(*D2)]); print(nm,"동일비중 보유",f(eq[0]),"|",f(eq[1]))
    for M in (3,6,12):
        mo=(X/X.shift(21*M)-1).loc[me]; best=mo.fillna(-9).idxmax(axis=1).where(mo.max(axis=1)>0,"CASH")
        pick=best.reindex(X.index).ffill().shift(1); r=pd.Series([R.at[d,p] if isinstance(p,str) and p!="CASH" else 0. for d,p in pick.items()],X.index)-(pick!=pick.shift(1))*C
        a,b=perf(r.loc[slice(*D1)]),perf(r.loc[slice(*D2)]); print(f"  {M}개월 1위",f(a),"|",f(b),"통과" if a["sh"]>eq[0]["sh"] and b["sh"]>eq[1]["sh"] else "탈락")
