import pandas as pd, numpy as np, glob, os, sys
from p1 import *
ALL.clear()
def h60(t):
    h=pd.read_csv(D+f"{t}_60m.csv"); h["et"]=pd.to_datetime(h.et,utc=True).dt.tz_convert("America/New_York"); h=h.set_index("et")
    return h
def sess(t):
    h=h60(t); d=X[t]; rows={}
    tm=h.index.time; import datetime as dt
    reg=h[(tm>=dt.time(9,30))&(tm<dt.time(16,0))]
    for day,g in reg.groupby(reg.index.date):
        day=pd.Timestamp(day)
        if day not in d.index: continue
        # early close days: bars count
        last=g.index[-1].time()
        pre=g[g.index.time<dt.time(15,30)]; b1530=g[g.index.time==dt.time(15,30)]; b1030=g[g.index.time==dt.time(10,30)]
        rows[day]=dict(o=g.open.iloc[0],h=g.high.max(),l=g.low.min(),c=g.close.iloc[-1],nb=len(g),lastbar=last,
            p1530=b1530.open.iloc[0] if len(b1530) else np.nan, h1530=max(pre.high.max(),b1530.open.iloc[0]) if len(b1530) else np.nan, l1530=min(pre.low.min(),b1530.open.iloc[0]) if len(b1530) else np.nan,
            p1030=b1030.open.iloc[0] if len(b1030) else np.nan, first=g.index[0].time())
    s=pd.DataFrame(rows).T; 
    for c in "o h l c p1530 h1530 l1530 p1030".split(): s[c]=s[c].astype(float)
    s=s.join(d[["open","high","low","close","adj"]])
    s["f"]=s.close/s.c   # split factor / mismatch
    return s
out={}
for t in ("SOXL","KORU"):
    s=sess(t); d=X[t]; out[t]=s
    print(t,"60m sessions",len(s),s.index[0].date(),s.index[-1].date(),"| trading days in daily over span:",((d.index>=s.index[0])&(d.index<=s.index[-1])).sum())
    bad=s[(s.f-1).abs()>.02]; print(" days 60m close vs daily close differ >2%:",len(bad)); print(bad[["c","close","f","nb"]].head(12).to_string())
    print(" days without 15:30 bar:",[(str(k.date()),str(v)) for k,v in s.lastbar[s.p1530.isna()].items()])
    print(" bar-count distribution",s.nb.value_counts().to_dict())
    # scale 60m to daily basis
    for c in "o h l c p1530 h1530 l1530 p1030".split(): s[c+"_a"]=s[c]*s.f
    pc=d.close.shift(1).reindex(s.index); ppc=d.close.shift(2).reindex(s.index)
    r1530=s.p1530_a/pc-1; pos=(s.p1530_a-s.l1530_a)/(s.h1530_a-s.l1530_a); prevdown=pc<ppc
    nxt_adj=d.adj.shift(-1).reindex(s.index); 
    # buy at 15:30 price, sell at next close; total return via adj: p1530->close today (price), close->next close (adj)
    ret=(s.close/s.p1530_a)*(nxt_adj/s.adj)-1-COST
    dd=d.reindex(s.index); nrc=(nxt_adj/s.adj-1-COST)
    for thr in (-.08,-.10):
        sig=(r1530<=thr)&(pos<=.2)&prevdown
        sigc=dsig(d,thr).reindex(s.index)
        rep(ret[sig].dropna(),f"D {t} {int(thr*100)}% 15:30 entry (60m, 2024-01+)")
        rep(nrc[sigc].dropna(),f"D {t} {int(thr*100)}% daily c2c same span")
        print(f" {t} {thr}: 15:30 signals {sig.sum()}, close signals {sigc.sum()}, both {(sig&sigc).sum()}, 15:30 only {(sig&~sigc).sum()}, close only {(~sig&sigc).sum()}")
        if thr==-.08:
            x=pd.DataFrame({"r1530":r1530,"pos":pos,"ret1530":ret,"sigc":sigc,"retc":nrc})[sig|sigc]; print((x*1).round(3).to_string())
    rep(nrc.dropna(),f"   any day {t} c2c same span")
    rc=d.close.pct_change().reindex(s.index); rep(nrc[rc<=-.08].dropna(),f"   every -8% day {t} c2c same span")
    rep(ret[r1530<=-.08].dropna(),f"   every -8%@15:30 day {t}, 15:30 entry")
# E with 10:30 entry
s=out["SOXL"]; d=X["SOXL"]; r=d.close.pct_change(); pc=d.close.shift(1).reindex(s.index)
e=(r.shift(1).reindex(s.index)<=-.12)&(s.open/pc-1<=-.03)
re=s.close/s.p1030_a-1-COST; rep(re[e].dropna(),"E SOXL 10:30 entry -> close (60m)")
rep((s.close/s.open-1-COST)[e],"E SOXL daily open->close same span")
r1530=s.p1530_a/pc-1; pos=(s.p1530_a-s.l1530_a)/(s.h1530_a-s.l1530_a); sigD=(r1530<=-.08)&(pos<=.2)&(pc<d.close.shift(2).reindex(s.index))
sw=re.copy(); sw[e&sigD]=(s.close/s.p1030_a*(d.adj.shift(-1).reindex(s.index)/s.adj)-1-COST)[e&sigD]; rep(sw[e].dropna(),"E SOXL 10:30 entry, switch to D at 15:30")
print("E days 60m:",e.sum(),"of which D at 15:30:",(e&sigD).sum()); print(pd.DataFrame({"gap":s.open/pc-1,"prev":r.shift(1).reindex(s.index),"o2c":s.close/s.open-1,"1030toC":s.close/s.p1030_a-1})[e].round(3).to_string())
df=pd.DataFrame(ALL,columns=["rule","period","n","win%","median","mean","mean_ex3","worst"]); print(df[df.period=="all"].to_string(index=False)); df.to_csv("p1_60m.csv",index=False)
