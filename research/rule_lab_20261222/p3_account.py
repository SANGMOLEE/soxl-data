"""3부: D의 기대값 줄여 보기(종목 간 수축), 매수 시점 차이, 계좌 전체로 굴린 성적, 손절. (이 파일은 모두 '사후' 분석)"""
from lab import *
from p1_old_rules import D,E
from p1d_exits_short import pol,lim
C=.002; VIX=raw("^VIX").close
def main():
    print("=== 종목 간 수축 추정 (무작위효과): 종목별 평균을 전체 쪽으로 당긴 값")
    ts=CORE+LATE; r=[]
    for t in ts:
        x=load(t); s=D(x)&fwd(x,1).notna(); v=(fwd(x,1)[s]-C); 
        if len(v)>=10: tt=cl_t(v,v.index); r.append((t,len(v),v.mean(),abs(v.mean()/tt)))
    T=pd.DataFrame(r,columns=["t","n","m","se"]); T["se"]=np.maximum(T.se,[load(t).pipe(lambda x:(fwd(x,1)[D(x)]).std())/n**.5 for t,n in zip(T.t,T.n)]); w=1/T.se**2; mu=(w*T.m).sum()/w.sum(); Q=(w*(T.m-mu)**2).sum(); tau2=max(0,(Q-len(T)+1)/(w.sum()-(w**2).sum()/w.sum()))
    w2=1/(T.se**2+tau2); mu2=(w2*T.m).sum()/w2.sum(); T["shr"]=(T.m/T.se**2+mu2/tau2)/(1/T.se**2+1/tau2) if tau2>0 else mu2
    print(f"전체 평균 {mu2*100:+.2f}% (SE {w2.sum()**-.5*100:.2f}, 종목 간 SD {tau2**.5*100:.2f}%)"); print((T.set_index('t')[['m','shr']]*100).round(2).T.to_string())
    x=load("KORU"); s=D(x)&fwd(x,1).notna(); print("KORU 무작위 대비 p (20만 회)",placebo(x,s,fwd(x,1),n=200000)[2],"× 40종목 보정"); x=load("SOXL"); s=D(x)&fwd(x,1).notna(); print("SOXL p",placebo(x,s,fwd(x,1),n=200000)[2])
    print("\n=== 언제 사고 언제 파나 (전 기간)")
    for nm,tt in (("SOXL",["SOXL"]),("KORU",["KORU"]),("나머지 15종",[t for t in CORE if t not in("SOXL","KORU")])):
        for lab_,f in (("종가 매수→다음 종가",lambda x:fwd(x,1)),("종가 매수→다음 시가(밤만)",overnight),("다음 시가 매수→종가(하루 늦게)",next_oc)):
            V=[];Dt=[]
            for t in tt: x=load(t); s=D(x)&f(x).notna(); V+=list(f(x)[s]-C); Dt+=list(x.index[s])
            print(line(f"{nm} {lab_}",summ(V,Dt),40))
    print("\n=== SOXL D 연도별 / 국면별"); x=load("SOXL"); s=D(x)&fwd(x,1).notna(); v=fwd(x,1)[s]-C; vx=VIX.reindex(x.index).ffill()
    print(" ".join(f"{y}:{len(g)}건 {g.mean()*100:+.1f}%" for y,g in v.groupby(v.index.year)))
    be=x.close<x.ma200
    for nm,m in (("하락장&VIX<25",be&(vx<25)),("하락장&VIX25~30",be&(vx>=25)&(vx<30)),("하락장&VIX≥30",be&(vx>=30)),("상승장",~be),("당일≤-12%",x.r<=-.12),("당일≤-12% & VIX<25",(x.r<=-.12)&(vx<25)),("당일≤-15%",x.r<=-.15)): print(line("  "+nm,summ(v[m[s]],v.index[m[s]]),30))
    print("\n=== 손절을 넣으면 (D+ 청산: 첫날 +10%면 정리, 아니면 +15%/+25%/10일)")
    def dstop(x,i,sl):
        c,o,l,h=(x[k].values for k in("close","open","low","high")); a=c[i+1]/c[i]-1; n=len(c); tot=0
        for T in (.15,.25):
            res=None
            for j in range(i+1,min(n,i+11)):
                L=c[i]*(1+T); S=c[i]*(1-sl)
                if o[j]<=S: res=o[j]/c[i]-1;break
                if o[j]>=L: res=o[j]/c[i]-1;break
                if l[j]<=S: res=-sl;break
                if j==i+1 and a>=.10 and h[j]<L: res=a;break
                if h[j]>=L: res=T;break
            if res is None: res=c[min(n-1,i+10)]/c[i]-1
            tot+=res/2
        return tot-C
    for nm,tt in (("SOXL",["SOXL"]),("KORU",["KORU"]),("나머지 15종",[t for t in CORE if t not in("SOXL","KORU")])):
        for sl in (.10,.15,.20,.30,9.):
            V=[];Dt=[]
            for t in tt:
                x=load(t)
                for i in np.flatnonzero(D(x).values):
                    if i+1<len(x): V.append(dstop(x,i,sl)); Dt.append(x.index[i])
            print(line(f"{nm} 손절 {'없음' if sl>1 else f'-{sl*100:.0f}%'}",summ(V,Dt),24))
    print("\n=== 계좌 전체로 굴리기 (2013-04-10~2026-12-21, 신호 없으면 현금 이자 0%)")
    S,K=load("SOXL"),load("KORU"); cal=S.index[S.index>="2013-04-10"]; ds=D(S).reindex(cal,fill_value=False); dk=D(K).reindex(cal,fill_value=False); e=E(S).reindex(cal,fill_value=False)
    rs,rk,oc=(z.reindex(cal) for z in(S.r,K.r,S.oc)); ps,pk=ds.shift(1,fill_value=False),dk.shift(1,fill_value=False)
    n=ps.astype(int)+pk.astype(int); both=((ps*(rs-C)).fillna(0)+(pk*(rk-C)).fillna(0))/n.replace(0,1)
    dS=(ps*(rs-C)).fillna(0); eS=(e&~ps)*(oc-C)
    def rep(nm,r):
        q=(1+r).cumprod(); y=len(r)/252; act=(r!=0).sum(); print(f"{nm:44s} 최종 {q.iloc[-1]:8.1f}배 연 {(q.iloc[-1]**(1/y)-1)*100:+6.1f}% 최대낙폭 {(q/q.cummax()-1).min()*100:5.0f}% 거래 {act}일 | 2020~ {q.iloc[-1]/q.loc[:'2019-12-31'].iloc[-1]:6.1f}배")
    rep("SOXL 단순 보유",rs.fillna(0)); rep("KORU 단순 보유",rk.fillna(0)); rep("QQQ 단순 보유",load("QQQ").r.reindex(cal).fillna(0))
    for f in (1,.5,.25): rep(f"D(SOXL) 자금의 {f*100:.0f}%",dS*f)
    rep("D(SOXL)+D(KORU) 100% (겹치면 반반)",both); rep("D(SOXL)+D(KORU) 50%",both*.5); rep("D(SOXL)+E(SOXL) 100%",dS+eS); rep("E(SOXL)만 100%",(e*(oc-C)).fillna(0))
    rep("D(SOXL)+D(KORU) 100%, 비용 0.4%",both-(n>0)*.002)
    m=ds&dk; a=fwd(S,1).reindex(cal)[m]-C; b=fwd(K,1).reindex(cal)[m]-C; print(line("같은 날 둘 다 신호: SOXL",summ(a,a.index),28)); print(line("   KORU",summ(b,b.index),28)); print(line("   반반",summ((a+b)/2,a.index),28))
main()
