"""사건표와 덧셈: 겹칠 때까지 더 내린 폭, 걸린 시간, 일봉이 30까지 가려면"""
from tab import *;from r1 import *
out=[]
for t in('SOXL','KORU'):
    s,B=full(t);o=s.o;E,k=levels(s,o,zones(o,22,25,30))
    for a,b in((1,2),(2,3),(1,3)):
        q=[(B.e[e[b]]/B.e[e[a]]-1,(s.ix[e[b]]-s.ix[e[a]]).total_seconds()/3600) for e in E if a in e and b in e];r=np.array(q);print(t,f'{a}→{b}개',len(r),'값 가운데',round(100*np.median(r[:,0]),1),'평균',round(100*r[:,0].mean(),1),'시간 가운데',np.median(r[:,1]),'같은 봉에 겹침',int((r[:,1]==0).sum()))
    for n,e in enumerate(E,1):
        for q in(1,2,3):
            if q not in e: continue
            i=e[q];b=B.iloc[i];out.append(dict(종목=t,묶음=n,겹친수=q,신호_한국시각=(s.ix[i]+pd.Timedelta(hours=1)).tz_convert('Asia/Seoul').strftime('%Y-%m-%d %H:%M'),RSI_1h=round(o.R1.values[i],1),RSI_4h=round(o.R4.values[i],1),RSI_일=round(o.RD.values[i],1),장세='강세' if o.bull.values[i]==1 else '약세',매수가=round(b.e,2),RSI50매도=round(100*b.x,1),뒤5일=round(100*b.f5,1),뒤10일=round(100*b.f10,1),뒤20일=round(100*b.f20,1),최대추가하락20일=round(100*b.mae,1),최대상승20일=round(100*b.mfe,1)))
D=pd.DataFrame(out);D.to_csv('/mnt/project-files/rsi_overlap/rsi_overlap_events_2026-12-30.csv',index=False,encoding='utf-8-sig');print(len(D))
for t in('SOXL','KORU'):
    y=daily(t);c=y.close.values;c=c[:-1];r,U,D_=wilder(c)
    for dr in(.03,.05,.08):
        x=list(c);n=0
        while True:
            x.append(x[-1]*(1-dr));n+=1;v=wilder(x)[0][-1]
            if v<=30 or n>60: break
        print(t,f'12/28 종가 {c[-1]:.2f}에서 하루 -{dr:.0%}씩',n,'일 → 값',round(x[-1],2),'누적',round(100*(x[-1]/c[-1]-1),1))
# 강세·약세별 2개: RSI50 대 10일 합계표(두 종목)
for t in('SOXL','KORU'):
    s,B=full(t);E,_=levels(s,s.o,zones(s.o,22,25,30));bg=s.o.bull.values
    for g in(1,0):
        for q in(1,2,3):
            b=B.iloc[[e[q] for e in E if q in e and bg[e[q]]==g]]
            if len(b): print(t,'강세' if g else '약세',q,len(b),'RSI50',f'{100*b.x.mean():+.1f} {(b.x>0).sum()}/{b.x.notna().sum()}','10일',f'{100*b.f10.mean():+.1f} {(b.f10>0).sum()}/{b.f10.notna().sum()}','20일',f'{100*b.f20.mean():+.1f} {(b.f20>0).sum()}/{b.f20.notna().sum()}')
