"""M 규칙 세부: 11/20 이후 사례와 오늘(12/22) 신호, 손실 사례, 손익분기 승률, 진입이 3분·15분 늦을 때."""
from s11_toss import *
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): L=rd("SOXL_5m.csv"); m15=rd("SOXL_15m.csv")
R=raw("SOXL"); rg=((R.high-R.low)/R.close.shift(1)).rolling(10).mean().shift(1)
for t in (m15,L): t["ed"]=t.et.dt.normalize().dt.tz_localize(None); t["eh"]=t.et.dt.hour*100+t.et.dt.minute
def run(b,lag=0,cost=C,tp=.013,sl=.05,q0=25):
    q=rsi(b.close); sig=(q<q0)&(q.shift(1)>=q0)&(b.eh>=930)&(b.eh<1545); o=[]
    for d,z in b[sig].groupby("ed"):
        if not rg.get(d,rg.iloc[-1] if d>rg.index[-1] else 0)>=.10: continue
        t=z.time.iloc[0]+900+lag; f=L[(L.time>=t)&(L.ed==d)&(L.eh<1600)]
        if not len(f): f=m15[(m15.time>=t)&(m15.ed==d)&(m15.eh<1600)]
        if not len(f): continue
        e=f.open.iloc[0]; r=None
        for a_,h_,l_ in f[["open","high","low"]].values:
            if l_<=e*(1-sl): r=min(a_,e*(1-sl))/e-1;break
            if h_>=e*(1+tp): r=max(tp,0);break
        o.append((d,(f.close.iloc[-1]/e-1 if r is None else r)-cost,f.et.iloc[0].tz_convert("Asia/Seoul").strftime("%m-%d %H:%M"),round(float(e),2)))
    return o
for nm,b in (("24시간 RSI",m15),("정규장 RSI",m15[(m15.eh>=930)&(m15.eh<1600)])):
    o=run(b); show(nm,[(d,r) for d,r,*_ in o]); print("  11/20~",[(t,e,round(r*100,1)) for d,r,t,e in o if d>=pd.Timestamp("2026-11-20")]); print("  손실",[(str(d.date()),round(r*100,1)) for d,r,*_ in o if r<0])
    show("  5분 늦게",[(d,r) for d,r,*_ in run(b,300)]); show("  15분 늦게",[(d,r) for d,r,*_ in run(b,900)]); show("  비용 0.4%",[(d,r) for d,r,*_ in run(b,0,.004)])
    for q0 in (20,30,35): show(f"  RSI {q0}",[(d,r) for d,r,*_ in run(b,q0=q0)])
