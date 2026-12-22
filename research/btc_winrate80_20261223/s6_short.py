"""보충(사후): 엄격 기준을 통과한 숏 후보와 A의 이웃 값(손절 15% 유지) 점검."""
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): import s3_final as z
from engine import *
bk=z.bk;S=z.S; PP=(('old','12~17'),('find','17~21'),('check','22~26'))
def show(k,s,a,b,full=False):
    e=z.eid(s,'tpsl',a,b); o=[]
    for p,l in PP:
        q=z.trades(S[k],e,p); r=bk.R[e,q]
        if not len(q): o.append('-'); continue
        t=f'{l} {len(q)}건 {np.mean(r>0)*100:.0f}% {r.mean()*100:+.2f}%'
        if full: pv,bw,bm=z.rand_p(len(q),e,p,k[2],r.mean()); q2=z.trades(S[k],e,p,1); q3=z.trades(S[k],e,p,4); t+=f' [무작위 {bw*100:.0f}% {bm*100:+.2f}% p={pv:.3f}; 1h지연 {np.nanmean(bk.R[e,q2])*100:+.2f}%, 4h지연 {np.nanmean(bk.R[e,q3])*100:+.2f}%]'
        o.append(t)
    print(k,'숏' if s<0 else '롱',a,b,' | '.join(o))
if __name__=='__main__':
    print('== 숏 후보'); g='200일선 아래'
    show(('4시간','볼린저 z<-2.5',g),-1,.03,.10,True); show(('4시간','RSI14<25',g),-1,.03,.15,True); show(('1일','30봉 고점 대비 -10%↓',g),-1,.02,.08,True); show(('1시간','RSI14<20',g),-1,.01,.08,True)
    print('== 볼린저 숏 이웃 값')
    for c in ('볼린저 z<-2','볼린저 z<-2.5','볼린저 z<-3'):
        for a,b in ((.02,.10),(.03,.08),(.03,.10),(.03,.15),(.05,.10)): show(('4시간',c,g),-1,a,b)
    for tf in ('1시간','1일'): show((tf,'볼린저 z<-2.5',g),-1,.03,.10)
    k=('4시간','볼린저 z<-2.5',g); e=z.eid(-1,'tpsl',.03,.10); q=z.trades(S[k],e); r=bk.R[e,q]; y=pd.DatetimeIndex(pd.to_datetime(bk.T[q],unit='ms')).year
    print('연도별',' '.join(f'{v}:{int((r[y==v]>0).sum())}/{(y==v).sum()}({r[y==v].sum()*100:+.0f}%)' for v in sorted(set(y)))); ev=np.concatenate([[0],np.cumsum(np.diff(bk.T[q])>30*D)]); w,l=r[r>0].mean(),-r[r<=0].mean(); eq=np.cumprod(1+r)
    print('전체',len(r),np.mean(r>0),r.mean(),'손익분기',l/(w+l),'사건',ev[-1]+1,'최대낙폭',(eq/np.maximum.accumulate(np.r_[1,eq])[1:]-1).min(),'마지막',pd.to_datetime(bk.T[q[-4:]],unit='ms'),r[-4:])
    print('== A 이웃 값(손절 유지)')
    for c in (65,70,75,80):
        for a,b in ((.05,.15),(.05,.10),(.08,.15)): show(('1일',f'RSI14>{c}','200일선 위'),1,a,b)
    eb=Book('ETH'); ES=signals(eb); r=[];fr=-1
    for i in ES[k]:
        if i<fr or np.isnan(eb.R[e,i]): continue
        r.append(eb.R[e,i]); fr=eb.X[e,i]
    r=np.array(r); print('ETH 볼린저 숏',len(r),np.mean(r>0),r.mean())
