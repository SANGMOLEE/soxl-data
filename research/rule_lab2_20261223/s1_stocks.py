"""R1~R5: 대형 단일 종목(BIG). 통과하면 HOT 에도 참고로 적용."""
from lab2 import *
spy=px("SPY").r
F={}
for lab,c in (("≤-2σ",lambda x:x.r<=-2*x.s20),("≤-3σ",lambda x:x.r<=-3*x.s20),("≤-5%",lambda x:x.r<=-.05),("≤-8%",lambda x:x.r<=-.08)):
    for h in (1,5): F[("R1",f"당일{lab} 하위20% 전일하락 {h}일")]=(lambda x,c=c:c(x)&(x.ibs<.2)&(x.r.shift(1)<0),h)
for lab,c in (("동반(SPY≤-1.5%)",lambda s:s<=-.015),("혼자(SPY>-0.5%)",lambda s:s>-.005)):
    for h in (1,5,20): F[("R2",f"-2σ 급락 {lab} {h}일")]=(lambda x,c=c:(x.r<=-2*x.s20)&(x.ibs<.2)&c(spy.reindex(x.index)),h)
for h in (5,20,60): F[("R3",f"위로 갭5%·거래량3배·상단마감 {h}일")]=(lambda x:(x.gap>=.05)&(x.volx>=3)&(x.ibs>=.5),h)
for h in (5,20): F[("R3",f"아래로 갭5%·거래량3배·되감아 상단마감 {h}일")]=(lambda x:(x.gap<=-.05)&(x.volx>=3)&(x.ibs>=.5),h)
for h in (5,10): F[("R4",f"5일-10%·거래량2배·종가위치.6↑ {h}일")]=(lambda x:(x.r5<=-.10)&(x.volx>=2)&(x.ibs>=.6),h)
def nh(x):
    m=x.close>=x.close.rolling(250).max(); return m&(m.shift(1).rolling(60).sum()==0)
for h in (20,60): F[("R5",f"60일 만의 52주 신고가 {h}일")]=(nh,h)
for (f,n),(s,h) in F.items():
    d,a=panel(BIG,s,lambda x,h=h:fwd(x,h)); judge(f,n,d,a)
L=final()
print("\n참고: 인기주 25종에 같은 규칙(지금 고른 종목이라 부풀려짐, 초과수익 위주로 볼 것)")
for f,n,g in L:
    s,h=F[(f,n)]; d,_=panel(HOT,s,lambda x:fwd(x,h)); 
    for lab,z in (("~2019",d[d.index<CUT]),("2020~",d[d.index>=CUT])): print(line(f"  {n} {lab}",summ(z.net.values,z.index),50),f"초과 {z.ex.mean()*100:+.2f}% t {cl_t(z.ex.values,z.index):+.1f}")
