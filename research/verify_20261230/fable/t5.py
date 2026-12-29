import pandas as pd, numpy as np, datetime as dt, warnings; warnings.simplefilter("ignore")
from p1 import *
t=pd.read_csv(D+"toss_SOXL_5m.csv.gz"); t["et"]=pd.to_datetime(t.time,unit="s",utc=True).dt.tz_convert("America/New_York"); t=t.set_index("et")
tm=t.index.time; r=t[(tm>=dt.time(9,30))&(tm<dt.time(16,0))]
d=X["SOXL"]; pc_raw=d.close.shift(1); pc=pc_raw*(d.adj.shift(1)/d.adj)/(d.close.shift(1)/d.close)  # ex-div adjusted prev close
res=[]
for day,g in r.groupby(r.index.date):
    day=pd.Timestamp(day)
    if day not in d.index or len(g)<70: continue
    p=pc[day]; pr=d.close.shift(1)[day]<d.close.shift(2)[day]
    a=g[g.index.time<dt.time(15,20)]; b=g[g.index.time<dt.time(15,30)]
    if len(a)==0: continue
    def st(x):
        h,l,c=x.high.max(),x.low.min(),x.close.iloc[-1]; return h,l,c,c/p-1,(c-l)/(h-l) if h>l else .5
    h1,l1,c1,r1,pos1=st(a); h2,l2,c2,r2,pos2=st(b)
    D19=pr and r1<=-.08 and pos1<=.2; near=pr and r1<=-.07 and pos1<=.35; D30=pr and r2<=-.08 and pos2<=.2
    lim=min(l1+.2*(h1-l1),p*.92)
    res.append(dict(day=day.date(),r19=r1,pos19=pos1,r30=r2,pos30=pos2,D19=D19,near=near and not D19,D30=D30,lim=lim,c30=c2,follow=(D19 or near) and c2<=lim,scale=d.close[day]/g.close.iloc[-1]))
R=pd.DataFrame(res).set_index("day"); print("days",len(R),R.index[0],R.index[-1],"scale off>2%:",((R.scale-1).abs()>.02).sum())
print("D at 15:30:",R.D30.sum(),"| alerted (D or near) at 15:19:",(R.D30&(R.D19|R.near)).sum(),"| D30 with NO alert at 15:19 (missed):",(R.D30&~(R.D19|R.near)).sum())
print(R[R.D30&~(R.D19|R.near)].round(3).to_string())
print("alerted & 15:30 price<=stated limit:",R.follow.sum(),"| of those not a true D at 15:30 (limit wrong because low moved):",(R.follow&~R.D30).sum())
print(R[R.follow&~R.D30].round(3).to_string())
print("true D30 but 15:30 price > stated limit (user told not to buy):",(R.D30&(R.D19|R.near)&~R.follow).sum())
print("alerts at 15:19 (D):",R.D19.sum(),"near:",R.near.sum(),"| D19 not D30:",(R.D19&~R.D30).sum())
# toss-vs-yahoo timing tolerance: |1-bar (5m) return| on alert days in 15:00-15:20 window
days=set(R.index[R.D19|R.near]); x=r[[k.date() in days for k in r.index]]; x=x[(x.index.time>=dt.time(15,0))&(x.index.time<dt.time(15,20))]
mv=(x.close/x.open-1).abs(); print("5-min |move| on alert days 15:00-15:20: median %.2f%% p90 %.2f%% share>0.7%%: %.0f%%"%(mv.median()*100,mv.quantile(.9)*100,(mv>.007).mean()*100))
