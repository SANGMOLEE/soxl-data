"""마무리 수치: 합산 성적, 손익분기, ETH 참고, 다시 켜지는 가격, 최근 성적, 오늘과 닮은 날의 양방향 비교."""
import s3_final as z; from engine import *
def summ(bk,S,nm,c,g,side,a,b,old=True):
    ex=bk.exits; e=[i for i,x in enumerate(ex) if x[0]==side and x[1]=='tpsl' and abs(x[2]-a)<1e-9 and ((b is None and x[3]!=x[3]) or (b is not None and abs((x[3] if x[3]==x[3] else 9)-b)<1e-9))][0]
    q=[];fr=-1
    for i in S[('1일',c,g)]:
        if i<fr or np.isnan(bk.R[e,i]): continue
        q.append(i); fr=bk.X[e,i]
    q=np.array(q); r=bk.R[e,q]; T=bk.T[q]; w,l=r[r>0].mean(),(-r[r<=0].mean() if (r<=0).any() else np.nan)
    rec=T>=ms('2022-01-01'); r25=T>=ms('2025-01-01'); eq=np.cumprod(1+r); dd=(eq/np.maximum.accumulate(np.r_[1,eq])[1:]-1).min()
    run=mx=0
    for x in r: run=run+1 if x<=0 else 0; mx=max(mx,run)
    print(f'{nm}: {len(r)}건 승률 {np.mean(r>0)*100:.1f}% 평균 {r.mean()*100:+.2f}% 이길때 {w*100:+.2f}% 질때 {-l*100:.2f}% 실제 손익분기 {l/(w+l)*100:.0f}% | 2022~ {rec.sum()}건 {np.mean(r[rec]>0)*100:.0f}% {r[rec].mean()*100:+.2f}% | 2025~ {int((r[r25]>0).sum())}/{r25.sum()} | 연속손실 {mx} 매매끼리 최대낙폭 {dd*100:.0f}% | 연 {rec.sum()/4.97:.1f}건')
bk=z.bk; S=z.S
A=('RSI14>75','200일선 위',1); B=('30봉 고점 대비 -30%↓','200일선 아래',1); C=('20봉 신고가','200일선 위',1)
for nm,k,xs in (('A',A,[(.05,.15),(.05,None),(.03,.15),(.03,None)]),('B',B,[(.03,None),(.03,.15),(.03,.10)]),('C',C,[(.03,.15),(.03,None)])):
    for a,b in xs: summ(bk,S,f'{nm} 익절{a*100:.0f}/손절{b and b*100}',*k,a,b)
d=bk.d1; h=d.h; print('현재가',bk.f.c.iloc[-1]); 
for n in range(1,9):
    w=h.iloc[-(30-n):].max(); print('  ',pd.to_datetime(d.index[-1]+(n)*D,unit='ms').date(),'종가가',round(w*.7),'이하면 B 켜짐 (창 안 고점',w,')')
print('200일선',d.c.rolling(200).mean().iloc[-1],'최근 30일 고점일',pd.to_datetime(h.tail(30).idxmax(),unit='ms'))
eb=Book('ETH'); ES=signals(eb); print('--- ETH 참고(2018-03 이후)')
for nm,k,xs in (('A',A,[(.05,.15),(.05,None)]),('B',B,[(.03,None),(.03,.15)]),('C',C,[(.03,.15)])):
    for a,b in xs: summ(eb,ES,f'ETH {nm} 익절{a*100:.0f}/손절{b and b*100}',*k,a,b)
