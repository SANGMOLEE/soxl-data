import pandas as pd, numpy as np, glob, os
pd.set_option("display.width",250)
D="/tmp/w/fable/data/"
def daily(t):
    d=pd.read_csv(D+f"daily/{t}.csv",parse_dates=["date"]).set_index("date")
    return d[d.index<"2026-12-22"]   # last row is a partial intraday bar
COST=.002
def stats(tr,label):
    """tr: Series of net returns indexed by entry date"""
    rows=[]
    for nm,x in (("all",tr),("<=2019",tr[tr.index<"2020"]),("2020+",tr[tr.index>="2020"])):
        if len(x)==0: rows.append((label,nm,0)+(np.nan,)*5); continue
        s=x.sort_values(); ex3=s.iloc[:-3].mean() if len(s)>3 else np.nan
        rows.append((label,nm,len(x),round((x>0).mean()*100,1),round(x.median()*100,2),round(x.mean()*100,2),round(ex3*100,2),round(x.min()*100,2)))
    return rows
ALL=[]
def rep(tr,label): ALL.extend(stats(tr,label))
def dsig(d,thr,col="close"):
    r=d[col].pct_change(); pos=(d.close-d.low)/(d.high-d.low)
    return (r<=thr)&(pos<=.2)&(r.shift(1)<0)
def nextret(d):  # close->next close total return (adj) 
    return d.adj.shift(-1)/d.adj-1
X={t:daily(t) for t in ("SOXL","KORU","SOXS","QQQ","_VIX","SOXX","EWY")}
if __name__=="__main__":
    for t in ("SOXL","KORU"):
        d=X[t]; nr=nextret(d)-COST
        for thr in (-.08,-.10):
            s=dsig(d,thr); rep(nr[s].dropna(),f"D {t} {int(thr*100)}% daily c2c")
            s2=dsig(d,thr,"adj"); diff=d.index[s!=s2]
            print(t,thr,"signals raw",s.sum(),"adj",s2.sum(),"differ on",[str(x.date()) for x in diff])
        rep(nr.dropna(),f"   any day {t}")
        r=d.close.pct_change(); rep(nr[r<=-.08].dropna(),f"   every -8% day {t}")
        rep(nr[(r<=-.08)&~dsig(d,-.08)].dropna(),f"   -8% day but NOT D {t}")
        rep(nr[r<=-.10].dropna(),f"   every -10% day {t}")
        # ex-div days near signals
        div=(d.close.pct_change()-d.adj.pct_change()).abs()>1e-4
        print(t,"ex-div days:",div.sum(),"; ex-div days with raw r<=-6%:",[(str(k.date()),round(d.close.pct_change()[k]*100,2),round(d.adj.pct_change()[k]*100,2)) for k in d.index[div&(d.close.pct_change()<=-.06)]])
    # E daily approx
    d=X["SOXL"]; r=d.close.pct_change(); r_adj=d.adj.pct_change(); gap=d.open/d.close.shift(1)-1
    e=(r.shift(1)<=-.12)&(gap<=-.03); oc=d.close/d.open-1-COST
    rep(oc[e],"E SOXL daily open->close")
    Dd=dsig(d,-.08); sw=oc.copy(); sw[e&Dd]=(d.adj.shift(-1)/d.adj*d.close/d.open-1-COST)[e&Dd]
    rep(sw[e].dropna(),"E SOXL daily, switch to D")
    print("E days that were also D:",(e&Dd).sum())
    rep((d.close/d.open-1-COST),"   any day SOXL open->close")
    rep(oc[r.shift(1)<=-.12],"   prev<=-12% any gap, o->c")
    rep(oc[gap<=-.03],"   gap<=-3% any prev, o->c")
    df=pd.DataFrame(ALL,columns=["rule","period","n","win%","median","mean","mean_ex3","worst"]); print(df.to_string(index=False)); df.to_csv("p1_daily.csv",index=False)
