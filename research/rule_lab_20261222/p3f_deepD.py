from lab import *
from p1_old_rules import D
from p3e_depth import get,ot
VIX=raw("^VIX").close
def sh(nm,s):
    print(line(nm,summ(s.values,s.index),40))
for nm,ts in (("SOXL",["SOXL"]),("KORU",["KORU"]),("다른 주식형 11종",ot)):
    s=get(ts,-1,-.12); v=VIX.reindex(s.index,method="ffill").values
    for l,m in (("전체",v>0),("~2019",s.index<"2020"),("2020~",s.index>="2020"),("VIX<25",v<25),("VIX≥25",v>=25)):
        sh(f"{nm} 깊은 D {l}",s[m]); 
        if len(ts)>1 and m.sum(): sh("      하루 1표",s[m].groupby(level=0).mean())
C=.002; S,K=load("SOXL"),load("KORU")
def sim(a,th,f,use,vmin=0):
    cal=S.index[S.index>=a]; R={}
    for t in use:
        x=load(t); vx=VIX.reindex(x.index).ffill(); R[t]=(fwd(x,1)-C).where(D(x,th)&(vx>=vmin))
    r=pd.DataFrame(R).reindex(cal).mean(axis=1).shift(1).fillna(0)*f; q=(1+r).cumprod()
    return f"연 {(q.iloc[-1]**(252/len(q))-1)*100:+5.1f}% 최대낙폭 {(q/q.cummax()-1).min()*100:4.0f}% 매매 {(r!=0).sum():3d}일 최악 {r.min()*100:+5.1f}% 2020~ {q.iloc[-1]/q.loc[:'2019-12-31'].iloc[-1]:5.1f}배"
print("\n=== 계좌 (2013-04-10~2026-12-21)")
for th in (-.08,-.10,-.12,-.15):
    for use in (["SOXL"],["SOXL","KORU"]):
        for f in (1,.5): print(f"문턱 {th*100:.0f}% {'+'.join(use):10s} 자금 {f*100:.0f}%",sim("2013-04-10",th,f,use))
x=load("SOXL"); s=D(x,-.12); print("SOXL 깊은 D 연도별",{int(y):int(n) for y,n in s[s].groupby(s[s].index.year).size().items()}); x=load("KORU"); s=D(x,-.12); print("KORU 깊은 D 연도별",{int(y):int(n) for y,n in s[s].groupby(s[s].index.year).size().items()})
