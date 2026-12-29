import pandas as pd, numpy as np, glob, os, sys
from p1 import *
ALL.clear()
x=X["SOXL"]; s=X["SOXS"].reindex(x.index); v=X["_VIX"].close.reindex(x.index).ffill()
c=x.close; ma=c.rolling(200).mean(); n=len(x)
def leg(e,j,at_open=False,tp=.10,sl=.15,hold=5,slfirst=True):
    # entry at close of day j (or open of j+1 if at_open); exit by 5th trading day after signal day
    for k in range(j+1,min(n,j+hold+1)):
        o,h,l,cl=s.open.iloc[k],s.high.iloc[k],s.low.iloc[k],s.close.iloc[k]
        if np.isnan(cl): continue
        if not(at_open and k==j+1):
            if o<=e*(1-sl) or o>=e*(1+tp): return o/e-1
        hitS,hitT=l<=e*(1-sl),h>=e*(1+tp)
        if hitS and hitT: return -sl if slfirst else tp
        if hitS: return -sl
        if hitT: return tp
        if k==j+hold: return cl/e-1
    return None
def run(thr=-.08,reb=.10,first=2,last=7,vixmax=30,use_ma=True,use_vix=True,ban=True,at_open=False,overlap=False,slfirst=True,col="close"):
    Ds=dsig(x,thr,col); tr={}; busy=-1; info=[]
    for i in np.where(Ds)[0]:
        if i+1>=n: continue
        if ban and c.iloc[i+1]/c.iloc[i]-1>=reb: continue
        hit=next((j for j in range(i+first,min(i+last+1,n)) if c.iloc[j]>=c.iloc[i]*(1+reb)),None)
        if hit is None: continue
        if use_ma and not c.iloc[hit]<ma.iloc[hit]: continue
        if use_vix and not v.iloc[hit]<vixmax: continue
        if not overlap and hit<=busy: continue
        if at_open:
            if hit+1>=n: continue
            e=s.open.iloc[hit+1]
        else: e=s.close.iloc[hit]
        if np.isnan(e): continue
        r=leg(e,hit,at_open,slfirst=slfirst)
        if r is None: continue
        busy=hit+5; tr[x.index[hit]]=r-COST; info.append((str(x.index[i].date()),str(x.index[hit].date()),round(r*100,1)))
    return pd.Series(tr,dtype=float),info
t,info=run(); rep(t,"Rebound short, SOXS at close"); print(info)
t2,_=run(at_open=True); rep(t2,"Rebound short, SOXS next open")
t3,_=run(slfirst=False); rep(t3,"  same, TP-first if both hit same day")
rep(run(use_ma=False,use_vix=False)[0],"  no MA200/VIX filter")
rep(run(use_ma=False)[0],"  VIX<30 only"); rep(run(use_vix=False)[0],"  below MA200 only")
rep(run(ban=False)[0],"  without day-1 ban"); rep(run(overlap=True)[0],"  overlaps allowed")
print("signals raw vs adj-based D:",len(run()[0]),len(run(col="adj")[0]))
# threshold neighbourhood
g=[]
for reb in (.06,.08,.10,.12,.15):
    for vm in (25,30,35,99):
        for last in (5,7,10):
            q,_=run(reb=reb,vixmax=vm,last=last); g.append((reb,vm,last,len(q),round(q.mean()*100,2) if len(q) else np.nan,round((q>0).mean()*100) if len(q) else np.nan))
G=pd.DataFrame(g,columns=["reb","vix","last","n","mean","win"]); print(G.pivot_table(index=["reb","last"],columns="vix",values=["n","mean"]).to_string())
# always-short baseline: SOXS 5-day with same exits on any day below MA200 & VIX<30
base={}
for j in range(200,n-6):
    if c.iloc[j]<ma.iloc[j] and v.iloc[j]<30 and not np.isnan(s.close.iloc[j]):
        r=leg(s.close.iloc[j],j); 
        if r is not None: base[x.index[j]]=r-COST
rep(pd.Series(base),"  baseline: any day <MA200 & VIX<30, same exits")
b2={}
for j in range(200,n-6):
    if c.iloc[j]<ma.iloc[j] and v.iloc[j]<30 and c.iloc[j]/c.iloc[j-1]-1>=.08 and not np.isnan(s.close.iloc[j]):
        r=leg(s.close.iloc[j],j)
        if r is not None: b2[x.index[j]]=r-COST
rep(pd.Series(b2),"  baseline: SOXL up>=8% day, <MA200 & VIX<30")
# ---- panic
st={}
for f in glob.glob(D+"stocks/*.csv"):
    d=pd.read_csv(f,parse_dates=["date"]).set_index("date"); d=d[d.index<"2026-12-22"]; st[os.path.basename(f)[:-4]]=d
print("stocks",len(st),"first dates quantiles",pd.Series({k:v.index[0] for k,v in st.items()}).quantile([0,.25,.5,.75,1]).to_dict())
def panic(col):
    sig=pd.DataFrame({k:dsig(d,-.08,col) for k,d in st.items()}); have=pd.DataFrame({k:d.close.notna() for k,d in st.items()}).reindex(sig.index).fillna(False)
    return sig.fillna(False).sum(1)/have.sum(1),have.sum(1)
sh,cnt=panic("close"); sha,_=panic("adj")
days=sh.index[(sh>=.035)&(cnt>=100)]; daysa=sha.index[(sha>=.035)&(cnt>=100)]
print("panic days raw",len(days),"adj",len(daysa),"differ",sorted(set(days)^set(daysa)))
print("by year",pd.Series(days.year).value_counts().sort_index().to_dict())
for t in ("SOXL","QQQ"):
    d=X[t]; nr=nextret(d)-COST; rep(nr.reindex(days).dropna(),f"Panic >=3.5% -> {t} next close")
    rep(nr[nr.index>=d.index[0]].dropna(),f"  any day {t}")
    for th in (.02,.03,.05,.07): 
        dd=sh.index[(sh>=th)&(cnt>=100)]; q=nr.reindex(dd).dropna(); print(f"  {t} thr {th}: n={len(q)} mean={q.mean()*100:.2f} win={(q>0).mean()*100:.0f} mean_ex3={q.sort_values().iloc[:-3].mean()*100:.2f}")
q=(nextret(X["QQQ"])-COST).reindex(days).dropna(); print("QQQ panic by era:",{k:(len(g),round(g.mean()*100,2)) for k,g in q.groupby(pd.cut(q.index.year,[1990,2004,2009,2019,2030]))})
df=pd.DataFrame(ALL,columns=["rule","period","n","win%","median","mean","mean_ex3","worst"]); print(df.to_string(index=False)); df.to_csv("p1_rest.csv",index=False)
