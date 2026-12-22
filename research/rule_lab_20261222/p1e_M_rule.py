"""1부-4: M (10일 평균 일중폭 10%↑ & 15분봉 RSI14가 25를 처음 하향 돌파 마감, 하루 1회 → +1.3%/-5%, 장 마감 정리). 체결은 5분봉으로."""
from lab import *
B=os.environ.get("RULELAB_INTRA","/tmp/w/rsi/scripts/rsi_intraday_20261203/data/")
def rd(f):
    h=pd.read_csv(B+f,index_col=0); h.index=pd.to_datetime(h.index,utc=True).tz_convert("America/New_York"); return h[~h.index.duplicated()].sort_index()
def rsi(c,n=14):
    d=c.diff(); u=d.clip(lower=0).ewm(alpha=1/n,adjust=False,min_periods=n).mean(); w=(-d).clip(lower=0).ewm(alpha=1/n,adjust=False,min_periods=n).mean(); return 100-100/(1+u/w)
R=raw("SOXL"); rng=((R.high-R.low)/R.close.shift(1)).rolling(10).mean().shift(1)
m5=rd("SOXL_5m_ext.csv"); m15=rd("SOXL_15m_ext.csv")
def rth(x): t=x.index.strftime("%H:%M"); return x[(t>="09:30")&(t<"16:00")]
f5=rth(m5)
for nm,b in (("RSI를 정규장 봉만으로",rth(m15)),("RSI를 프리·애프터 포함으로",m15)):
    r=rsi(b.Close); sig=(r<25)&(r.shift(1)>=25); t=b.index.strftime("%H:%M"); sig&=(t>="09:30")&(t<"15:45")
    out=[]
    for d,ix in pd.Series(b.index[sig]).groupby(b.index[sig].tz_localize(None).normalize()):
        if d not in rng.index or not rng[d]>=.10: continue
        ts=ix.iloc[0]+pd.Timedelta(minutes=15); f=f5[(f5.index>=ts)&(f5.index.tz_localize(None).normalize()==d)]
        if not len(f): continue
        e=f.Open.iloc[0]; res=None
        for o,h,l,c in f[["Open","High","Low","Close"]].values:
            if l<=e*.95: res=min(o,e*.95)/e-1;break
            if h>=e*1.013: res=max(o,e*1.013)/e-1 if o>e*1.013 else .013;break
        if res is None: res=f.Close.iloc[-1]/e-1
        out.append((ts,res))
    o=pd.DataFrame(out,columns=["t","r"]); print(nm); 
    for a,q in (("전체",o),("~11/19 (규칙 만들 때 본 구간)",o[o.t<"2026-11-20"]),("11/20~12/2 (처음 보는 구간)",o[o.t>="2026-11-20"])):
        if len(q): print(line("  "+a,summ(q.r-.002,None),34))
    print("  ",[(str(a)[5:16],round(b*100,1)) for a,b in out])
