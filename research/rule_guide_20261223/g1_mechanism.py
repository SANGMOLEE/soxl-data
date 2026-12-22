"""D 규칙 원리 확인: 조건별 기여, 밤사이/장중 나누기, 기초지수 반등, 보유 중 흔들림, 해별·연간 횟수. 비용 0.2%."""
import sys; sys.path.insert(0,"../rule_lab_20261222")
from lab import *
C=.002
def S(nm,v): v=v.dropna(); print(line(nm,summ(v.values,v.index),40))
for t in ("SOXL","KORU"):
    x=load(t); u=load(U[t]); v=raw("^VIX").close.reindex(x.index).ffill(); n1=fwd(x,1)-C; ok=x.ok
    for th in (.08,.10):
        a=(x.r<=-th)&ok; lo=x.ibs<=.2; pd_=x.r.shift(1)<0; d=a&lo&pd_
        print(f"\n=== {t} 문턱 -{th*100:.0f}%"); S("하락 폭만",n1[a]); S("하락+저가권",n1[a&lo]); S("하락+전일 하락",n1[a&pd_]); S("셋 다(D)",n1[d]); S("셋 다인데 전일은 상승",n1[a&lo&~pd_]); S("셋 다인데 저가권 아님",n1[a&~lo&pd_])
        on=overnight(x)[d]; dy=next_oc(x)[d]; S("D 종가→다음 시가(비용 전)",on); S("D 다음 시가→종가(비용 전)",dy); print("   밤사이 몫",round(on.mean()/(fwd(x,1)[d].mean())*100),"%")
        S(f"기초 {U[t]} 다음 날(비용 전)",fwd(u,1).reindex(x.index)[d]); mae=(x.low.shift(-1)/x.close-1)[d]; mfe=(x.high.shift(-1)/x.close-1)[d]; print("   다음 날 장중 저점 중앙",round(mae.median()*100,1),"최악",round(mae.min()*100,1),"| -5%↓ 닿은 비율",round((mae<=-.05).mean()*100),"-10%↓",round((mae<=-.10).mean()*100),"| 장중 고점 중앙",round(mfe.median()*100,1)); z=n1[d]; w=z[mae<=-.05]; S("   그중 장중 -5%↓ 닿은 날의 최종",w)
        for k in (2,3,5): S(f"D {k}일 보유",fwd(x,k)[d]-C)
        S("D VIX<25",n1[d&(v<25)]); S("D VIX≥25",n1[d&(v>=25)])
        S("D 200일선 위",n1[d&(x.close>=x.ma200)]); S("D 200일선 아래",n1[d&(x.close<x.ma200)])
        g=n1[d].dropna(); print("   해별",{y:(len(q),int((q>0).sum()),round(q.mean()*100,1)) for y,q in g.groupby(g.index.year)})
        l=(g<=0).astype(int).values; m=c=0
        for i in l: c=c+1 if i else 0; m=max(m,c)
        print("   최대 연속 손실",m,"| 최악 5건",[(str(i.date()),round(a_*100,1)) for i,a_ in g.nsmallest(5).items()])
# KORU: 한국 증시는 다음 날 어떻게 움직이나
x=load("KORU"); k=raw("^KS11").close; kr=k.pct_change(); D=(x.r<=-.08)&(x.ibs<=.2)&(x.r.shift(1)<0)&x.ok
r=[]
for d in x.index[D]:
    i=k.index.searchsorted(d,side="right"); p=k.index.searchsorted(d)
    if i<len(k): r.append((d,kr.get(d,np.nan),kr.iloc[i],x.close.shift(-1)[d]/x.close[d]-1,x.open.shift(-1)[d]/x.close[d]-1))
r=pd.DataFrame(r,columns=["d","ks_same","ks_next","koru_next","koru_open"]).set_index("d"); print("\nKORU D 날과 코스피"); print("  같은 날짜 코스피(미국장 전) 중앙",round(r.ks_same.median()*100,2),"하락 비율",round((r.ks_same<0).mean()*100)); print("  다음 한국장 코스피 중앙",round(r.ks_next.median()*100,2),"평균",round(r.ks_next.mean()*100,2),"상승 비율",round((r.ks_next>0).mean()*100),len(r)); print("  코스피 다음 날과 KORU 다음 시가 상관",round(r.ks_next.corr(r.koru_open),2)); 
print("  코스피가 오른 다음 날 KORU",line("",summ(r.koru_next[r.ks_next>0]-C),2)); print("  코스피가 내린 다음 날 KORU",line("",summ(r.koru_next[r.ks_next<=0]-C),2))
print("  SOXL D와 KORU D가 같은 날:",len(set(x.index[D])&set(load("SOXL").index[(load("SOXL").r<=-.08)&(load("SOXL").ibs<=.2)&(load("SOXL").r.shift(1)<0)])),"/",int(D.sum()))
# E
print("\n=== E 분해 (시가→종가)")
for t in ("SOXL","KORU"):
    x=load(t); oc=x.oc-C; p=x.r.shift(1); S(f"{t} E",oc[(p<=-.12)&(x.gap<=-.03)&x.ok]); S("  전일 -12%↓만, 갭 무관",oc[(p<=-.12)&x.ok]); S("  갭 -3%↓만, 전일 무관",oc[(x.gap<=-.03)&x.ok]); S("  전일 -12%↓ & 갭 -3% 위",oc[(p<=-.12)&(x.gap>-.03)&x.ok]); e=oc[(p<=-.12)&(x.gap<=-.03)&x.ok]; S("  ~2019",e[:"2019"]); S("  2020~",e["2020":])
