"""배당락 점검: 지난 D·E 신호의 등락을 기초 ETF의 3배와 견주어, 배당락 때문에 잘못 켜진 신호가 있는지 본다. 실시간 안전장치의 허용 폭도 여기서 정한다."""
import sys; sys.path.insert(0,"/home/user/soxl-data/research/rule_lab_20261222")
from lab import *
for t,u in (("SOXL","SOXX"),("KORU","EWY")):
    x,R=load(t),raw(t); w=load(u); w=w.reindex(x.index); e=(x.r-3*w.r.reindex(x.index)); rr=R.close.pct_change()
    m=x.index>=("2010-06-01" if t=="SOXL" else "2013-06-01"); e=e[m]; big=e[(x.r[m].abs()>=.05)]
    print(f"\n== {t} − 3×{u}: 전체 |차이| 중앙 {e.abs().median()*100:.2f}%p, 99% {e.abs().quantile(.99)*100:.2f}, 최대 {e.abs().max()*100:.2f} | ±5% 넘게 움직인 날 {len(big)}일 95% {big.abs().quantile(.95)*100:.2f}, 99% {big.abs().quantile(.99)*100:.2f}")
    y=e["2022":]; yb=y[x.r.reindex(y.index).abs()>=.05]; print(f"   2022년 이후 99% {y.abs().quantile(.99)*100:.2f}, ±5% 날 99% {yb.abs().quantile(.99)*100:.2f}; 3%p 넘는 날:",[(str(d.date()),round(v*100,1)) for d,v in y[y.abs()>.03].items()])
    f=(R.adj/R.close); dv=(f.shift(1)/f-1); dv=dv[dv.abs()>2e-4]; print("   배당락 횟수",len(dv),"큰 것",[(str(d.date()),round(v*100,2)) for d,v in dv.sort_values().head(4).items()])
    D=(x.r<=-.08)&(x.ibs<.2)&(x.r.shift(1)<0)&x.ok; ibr=(R.close-R.low)/(R.high-R.low); D0=(rr<=-.08)&(ibr<.2)&(rr.shift(1)<0)&x.ok
    print(f"   D 배당 조정 {int(D.sum())}건, 조정 안 하면 {int(D0.sum())}건, 서로 다른 날:",[str(d.date()) for d in x.index[D!=D0]])
    q=pd.DataFrame({"r":x.r,"u3":3*w.r.reindex(x.index),"p":x.r.shift(1),"pu3":3*w.r.shift(1).reindex(x.index)})[D]; q["d"]=q.r-q.u3
    print("   D 신호 가운데 기초 3배와 3%p 넘게 더 빠진 날:\n",(q[q.d<-.03]*100).round(1).to_string())
    print("   전일 하락이 배당락 탓일 수 있는 날(전일 -1.5% 안, 기초는 상승):\n",(q[(q.p>-.015)&(q.pu3>0)]*100).round(1).to_string())
    print("   기초 3배로도 -8% 이하인 D:",int((q.u3<=-.08).sum()),"/",len(q))
    if t=="SOXL":
        E=(x.r.shift(1)<=-.12)&(x.gap<=-.03); g=pd.DataFrame({"p":x.r.shift(1),"pu3":3*w.r.shift(1),"gap":x.gap,"gu3":3*w.gap})[E].dropna(); print("   E",int(E.sum()),"건, 전일이 기초 3배와 3%p·갭이 2%p 넘게 더 빠진 날:\n",(g[(g.p-g.pu3<-.03)|(g.gap-g.gu3<-.02)]*100).round(1).to_string())
        E0=(rr.shift(1)<=-.12)&(R.open/R.close.shift(1)-1<=-.03); print("   E 조정 여부로 다른 날:",[str(d.date()) for d in x.index[(E!=E0)]])
