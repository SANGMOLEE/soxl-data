"""추가 1: 대형주 D(당일 -8%↓, 하위 20%, 전일 하락 → 5일)를 처음 보는 약 170종에 그대로 적용."""
from lab2 import *
NEW=[t for t in open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"new170.txt")).read().split() if os.path.exists(D+t+".csv")]
sig=lambda x:(x.r<=-.08)&(x.ibs<.2)&(x.r.shift(1)<0); ret=lambda x:fwd(x,5)
def rep(nm,ts,sig=sig,ret=ret):
    d,a=panel(ts,sig,ret); print(f"\n[{nm}] 종목 {len(ts)}")
    for l,z,b in (("전체 하루 1표",d,a),("~2019",d[d.index<CUT],a[a.index<CUT]),("2020~",d[d.index>=CUT],a[a.index>=CUT]),("2008~09·2020-03 뺌",d[~((d.index.year==2008)|(d.index.year==2009)|((d.index>="2020-02-20")&(d.index<="2020-04-10")))],None)):
        print(line("  "+l,summ(z.net.values,z.index),30),f"| 초과 {z.ex.mean()*100:+.2f}% t {cl_t(z.ex.values,z.index):+.1f}"+(f" | 거래 단위 {len(b)}건 평균 {b.net.mean()*100:+.2f}%" if b is not None else ""))
    return d,a
if __name__=="__main__":
    d,a=rep("처음 보는 종목",NEW); d0,a0=rep("대형주 BIG",BIG); d1,a1=rep("모두 합침 BIG+HOT+NEW",BIG+HOT+NEW)
    spy=px("SPY").r; n=a1.groupby(level=0).size(); a1["mkt"]=spy.reindex(a1.index).values; a1["cnt"]=n.reindex(a1.index).values
    print("\n아래는 사후 분해(모두 합침, 하루 1표)")
    for l,m in (("SPY ≤-2%인 날",a1.mkt<=-.02),("SPY -2~0%",(a1.mkt>-.02)&(a1.mkt<=0)),("SPY 오른 날",a1.mkt>0),("같은 날 신호 1종",a1.cnt==1),("2~4종",(a1.cnt>=2)&(a1.cnt<=4)),("5종 이상",a1.cnt>=5),("10종 이상",a1.cnt>=10)):
        z=a1[m].groupby(level=0)[["net","ex"]].mean(); print(line("  "+l,summ(z.net.values,z.index),24),f"| 초과 {z.ex.mean()*100:+.2f}%"); q=z[z.index>=CUT]; print(line("     2020~",summ(q.net.values,q.index),24))
    for h in (1,2,3,5,10,20): z,_=panel(BIG+HOT+NEW,sig,lambda x:fwd(x,h)); print(line(f"  보유 {h}일",summ(z.net.values,z.index),24),f"| 초과 {z.ex.mean()*100:+.2f}% t {cl_t(z.ex.values,z.index):+.1f}")
