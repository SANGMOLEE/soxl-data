"""후보 정밀 검사(사후): 연도별, 비용 2배, 진입 지연, 이웃 값, 손절 유무, 같은 장세 무작위 진입과 비교, 최대 평가손."""
from engine import *
bk=Book(); S=signals(bk); G=regimes(bk); ex=bk.exits; T=bk.T; f=bk.f; hi,lo=f.h.values,f.l.values
def eid(side,kind,a,b=None):
    for i,x in enumerate(ex):
        if x[0]==side and x[1]==kind and abs(x[2]-a)<1e-9 and (kind=='hold' or (b is None and x[3]!=x[3]) or (b is not None and x[3]==x[3] and abs(x[3]-b)<1e-9)): return i
def trades(idx,e,p=None,delay=0):
    if p: a,b=rng_(bk,p); idx=idx[(idx>=a)&(idx<b)]
    out=[];fr=-1
    for i in idx+delay:
        if i>=len(T) or i<fr or np.isnan(bk.R[e,i]): continue
        out.append(i); fr=bk.X[e,i]
    return np.array(out,int)
def mae(i,e):
    j=bk.ent[i]; k=np.searchsorted(bk.t,T[min(bk.X[e,i],len(T)-1)]); k=max(k,j+1); p=bk.o[j]; s=ex[e][0]
    return (lo[j:k].min()/p-1) if s>0 else -(hi[j:k].max()/p-1)
def line(r,xc=0):
    r=r-xc
    if not len(r): return 'n=0'
    g,l=r[r>0].sum(),-r[r<=0].sum(); return f'n={len(r):3d} 승률 {np.mean(r>0)*100:5.1f}% 평균 {r.mean()*100:+5.2f}% PF {g/l if l>0 else 99:5.2f} 최악 {r.min()*100:+6.1f}%'
def rand_p(rn,e,p,reg,m,sims=1000,seed=3):
    a,b=rng_(bk,p); ok=np.where(G[reg][a:b]&~np.isnan(bk.R[e,a:b]))[0]+a; g=np.random.default_rng(seed); ms_=[];ws=[]
    for _ in range(sims):
        r=bk.R[e,g.choice(ok,rn)]; ms_.append(r.mean()); ws.append((r>0).mean())
    return np.mean(np.array(ms_)>=m),np.mean(ws),np.mean(ms_)
if __name__=='__main__':
    C=[('A 상승장 과열 롱','1일','RSI14>75','200일선 위',1,[(.03,None),(.05,None),(.05,.15),(.05,.10),(.03,.10)]),
       ('B 하락장 폭락 롱','1일','30봉 고점 대비 -30%↓','200일선 아래',1,[(.03,None),(.05,None),(.03,.15),(.03,.10),(.05,.15)]),
       ('C 상승장 신고가 롱','1일','20봉 신고가','200일선 위',1,[(.03,None),(.03,.15),(.03,.10)]),
       ('D 하락장 과매도 숏','4시간','RSI14<25','200일선 아래',-1,[(.02,None),(.02,.15),(.02,.08),(.03,.08)]),
       ('E 하락장 과매도 숏(1시간)','1시간','RSI14<20','200일선 아래',-1,[(.02,None),(.02,.15),(.02,.08)])]
    for nm,tf,c,rg,side,xs in C:
        idx=S[(tf,c,rg)]; print(f'\n=== {nm}: {tf} {c} / {rg}')
        for a,b in xs:
            e=eid(side,'tpsl',a,b); be=((b or 0)+COST)/(a+b) if b else None
            print(f' 익절{a*100:.0f}% 손절{"없음" if b is None else f"{b*100:.0f}%"}'+(f' (손익분기 승률 {be*100:.0f}%)' if be else ''))
            for p,l in (('old','2012~17'),('find','2017~21'),('check','2022~26')):
                q=trades(idx,e,p); r=bk.R[e,q]; pv,bw,bm=rand_p(len(q),e,p,rg,r.mean()); M=np.array([mae(i,e) for i in q]); hd=(T[np.minimum(bk.X[e,q],len(T)-1)]-T[q])/D
                q2=trades(idx,e,p,1); q3=trades(idx,e,p,24)
                print(f'   {l}: {line(r)} | 같은 장세 무작위 {bw*100:.0f}%/{bm*100:+.2f}% p={pv:.3f} | 최대평가손 중앙 {np.median(M)*100:.1f}% 최악 {M.min()*100:.0f}% | 보유 중앙 {np.median(hd):.1f}일 | 1h지연 {np.mean(bk.R[e,q2])*100:+.2f}% 24h지연 {np.mean(bk.R[e,q3]>0)*100:.0f}%/{np.mean(bk.R[e,q3])*100:+.2f}%')
        e=eid(side,'tpsl',*xs[0]); q=trades(idx,e); y=pd.DatetimeIndex(pd.to_datetime(T[q],unit='ms')).year; r=bk.R[e,q]
        print(' 연도별(첫 청산안):',' '.join(f'{k}:{int((r[y==k]>0).sum())}/{(y==k).sum()}({r[y==k].sum()*100:+.0f}%)' for k in sorted(set(y))))
    print('\n=== 이웃 값 점검: 일봉 RSI 문턱 × 익절(손절 없음), 200일선 위, 롱')
    for k in (65,70,75,80):
        print(k,*[f'| 익절{a*100:.0f}% '+' / '.join(f'{np.mean(bk.R[eid(1,"tpsl",a),trades(S[("1일",f"RSI14>{k}","200일선 위")],eid(1,"tpsl",a),p)]>0)*100:.0f}%' for p in P) for a in (.02,.03,.05,.08)])
    for k in (10,20,30):
        print(f'고점대비-{k}%',*[f'| 익절{a*100:.0f}% '+' / '.join(f'{np.mean(bk.R[eid(1,"tpsl",a),trades(S[("1일",f"30봉 고점 대비 -{k}%↓","200일선 아래")],eid(1,"tpsl",a),p)]>0)*100:.0f}%({np.mean(bk.R[eid(1,"tpsl",a),trades(S[("1일",f"30봉 고점 대비 -{k}%↓","200일선 아래")],eid(1,"tpsl",a),p)])*100:+.1f})' for p in P) for a in (.02,.03,.05,.08)])
    d=bk.d1; print('\n=== 지금 (일봉 마감',pd.to_datetime(d.index[-1]+D,unit='ms'),'UTC, 종가',d.c.iloc[-1],')'); print('RSI14 1일',round(rsi(d.c,14).iloc[-1],1),'전날',round(rsi(d.c,14).iloc[-2],1),'4시간',round(rsi(bk.h4.c,14).iloc[-1],1),'1시간',round(rsi(bk.h1.c,14).iloc[-1],1),'50일선',round(d.c.rolling(50).mean().iloc[-1]),'200일선',round(d.c.rolling(200).mean().iloc[-1]),'30일 고점',d.h.tail(30).max(),'대비',round((d.c.iloc[-1]/d.h.tail(30).max()-1)*100,1),'일간',round(d.c.pct_change().iloc[-1]*100,2))
    on=[k for k in S if len(S[k]) and k[2]=='전체' and k[0]=='1일' and T[S[k][-1]]==d.index[-1]+D]; print('오늘 켜진 일봉 조건:',[k[1] for k in on])
