import warnings; warnings.simplefilter("ignore")
from p1 import *
for t in ("SOXL","KORU"):
    d=X[t]; r=d.close.pct_change(); pos=(d.close-d.low)/(d.high-d.low); nr=nextret(d)-COST
    print(t,"mean net % (n) by drop threshold x range-position cap; prior day down required")
    for thr in (-.05,-.06,-.07,-.08,-.09,-.10,-.12):
        print(f" {thr:+.2f}"," ".join(f"pos<={pc:.1f}: {nr[(r<=thr)&(pos<=pc)&(r.shift(1)<0)].mean()*100:5.2f}({((r<=thr)&(pos<=pc)&(r.shift(1)<0)).sum():3d})" for pc in (.1,.2,.3,.5,1.0)), "| no prior-down req pos<=.2: %.2f(%d)"%(nr[(r<=thr)&(pos<=.2)].mean()*100,((r<=thr)&(pos<=.2)).sum()), "| prior UP pos<=.2: %.2f(%d)"%(nr[(r<=thr)&(pos<=.2)&(r.shift(1)>=0)].mean()*100,((r<=thr)&(pos<=.2)&(r.shift(1)>=0)).sum()))
    s=dsig(d,-.08); q=nr[s].dropna(); print(" by year:",{y:(len(g),round(g.mean()*100,1)) for y,g in q.groupby(q.index.year)})
    print(" top3 share of total sum: %.0f%%"%(q.sort_values().iloc[-3:].sum()/q.sum()*100), "| t-stat %.2f"%(q.mean()/q.std()*len(q)**.5), "| compounded all-in x%.1f, worst 3:"%((1+q).prod()),q.sort_values().iloc[:3].round(3).to_dict())
