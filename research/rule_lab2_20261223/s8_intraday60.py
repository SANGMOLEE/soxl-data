"""KORU·SOXL D를 15:30 ET 가격으로 판정·매수(야후 60분봉 2024-01-26~2026-12-21), R16 장중 규칙, 투매 폭 신호."""
from lab2 import *
def h60(t):
    d=pd.read_csv(f"/tmp/w/intra/{t}_60m.csv"); d["et"]=pd.to_datetime(d.et,utc=True).dt.tz_convert("America/New_York"); d["day"]=d.et.dt.normalize().dt.tz_localize(None); d["hm"]=d.et.dt.hour*100+d.et.dt.minute
    r=d[(d.hm>=930)&(d.hm<1600)&(d.day<="2026-12-21")]; g=r[r.hm<1530].groupby("day"); o=pd.DataFrame({"open":g.open.first(),"hi":g.high.max(),"lo":g.low.min(),"n":g.size()}); q=r[r.hm==1530].set_index("day"); o["p"]=q.open; o["c"]=q.close; o["h1"]=r[r.hm==930].set_index("day").close; o["p15"]=r[r.hm==1430].set_index("day").close
    o=o[(o.n==6)&o.p.notna()]; x=raw(t); f=(o.c/x.close.reindex(o.index)); print(t,"60분봉/일봉 종가 비율",round(f.min(),3),round(f.max(),3),"거래일",len(o)); o["pc"]=x.close.shift(1).reindex(o.index); o["prev"]=x.close.pct_change().shift(1).reindex(o.index); o["cl"]=x.close.reindex(o.index); o["nx"]=x.close.shift(-1).reindex(o.index); return o
O={t:h60(t) for t in("SOXL","KORU","SOXS")}
for t in("SOXL","KORU"):
    o=O[t]; r=o.p/o.pc-1; hi=np.maximum(o.hi,o.p);lo=np.minimum(o.lo,o.p); pos=(o.p-lo)/(hi-lo)
    for k in (-.08,-.10,-.12):
        m=(r<=k)&(pos<.2)&(o.prev<0)&o.nx.notna(); v=o.nx/o.p-1-C; print(line(f"{t} D {k*100:.0f}% 15:30 판정·매수 → 다음 종가",summ(v[m].values,o.index[m]),44))
        if k==-.10: print("     ",[(str(d.date()),round(a*100,1)) for d,a in v[m].items()])
    x=px(t); s=(x.r<=-.08)&(x.ibs<.2)&(x.r.shift(1)<0)&(x.index>=o.index[0]); s=s[s].index; m15=(r<=-.08)&(pos<.2)&(o.prev<0); s15=m15[m15].index; print("   종가 신호",len(s),"15:30 신호",len(s15),"겹침",len(s.intersection(s15)))
print("\n=== R16 장중(개발 2024~25, 확인 2026)")
for t in("SOXL","KORU"):
    o=O[t]; last=o.cl/o.p-1; first=o.h1/o.pc-1; lh=o.cl/o.p15-1; d=o.p/o.pc-1
    for nm,m,sg,v in (("15:30까지 ±5%↑ → 마지막 30분 같은 방향",d.abs()>=.05,np.sign(d),last),("15:30까지 ±8%↑ → 마지막 30분 같은 방향",d.abs()>=.08,np.sign(d),last),("첫 1시간(갭 포함) ±3%↑ → 마지막 30분 같은 방향",first.abs()>=.03,np.sign(first),last),("첫 1시간 뒤 방향 그대로 종가까지(±3%↑)",first.abs()>=.03,np.sign(first),o.cl/o.h1-1)):
        q=(sg*v-C)[m]
        for l,z in (("~2025",q[:"2025"]),("2026",q["2026":])): print(line(f"{t} {nm} {l}",summ(z.values,z.index),60))
