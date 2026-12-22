from lab import *
from p1_old_rules import D,E
import sys
C=.002
for t in ("KORU",):
    x=load(t); s=D(x)
    v=pd.DataFrame(dict(r=x.r,prev=x.r.shift(1),ibs=x.ibs,vol=x.vol,next=fwd(x,1),nopen=overnight(x),noc=next_oc(x),d2=fwd(x,2),d5=fwd(x,5)))[s]
    print((v.drop(columns="vol")*100).round(1).assign(vol=v.vol).to_string())
    for nm,m in (("~2019",v.index<"2020"),("2020~25",(v.index>="2020")&(v.index<"2026")),("2026",v.index>="2026"),("SOXL D와 같은 날",v.index.isin(load("SOXL").index[D(load("SOXL"))])),("SOXL D와 다른 날",~v.index.isin(load("SOXL").index[D(load("SOXL"))]))):
        print(line(nm,summ(v.next[m]-C,v.index[m]),22))
    for k in (1,2,3,5,10): print(line(f"{k}일 보유",summ(fwd(x,k)[s]-C,x.index[s]),22))
    print(line("밤만(종가→다음 시가)",summ(v.nopen-C,v.index),22)); print(line("다음 날 시가→종가",summ(v.noc-C,v.index),22))
    print("문턱 변화"); 
    for th in (-.05,-.06,-.07,-.08,-.09,-.10,-.12):
        for pz in (.1,.2,.3):
            m=D(x,th,pz); print(line(f"  {th*100:.0f}% 위치<{pz}",summ(fwd(x,1)[m]-C,x.index[m]),22))
    m=D(x,prev=False)&(x.r.shift(1)>=0); print(line("전일 상승",summ(fwd(x,1)[m]-C,x.index[m]),22))
    m=(x.r<=-.08)&(x.ibs>=.2)&(x.r.shift(1)<0); print(line("저가권 아님",summ(fwd(x,1)[m]-C,x.index[m]),22))
