"""다른 3배 ETF 시간봉으로 확인. 하루(거래일) 1표"""
from r1 import *;from r3 import L2,ev
import sys,warnings;warnings.filterwarnings('ignore')
from concurrent.futures import ProcessPoolExecutor
YH='TQQQ TNA SPXL TECL FAS YINN LABU UDOW CURE NAIL DPST WEBL ERX EDC DFEN RETL DRN SOXL KORU'.split()
def mk(a):
    src,t=a;y=daily(t)
    if src=='toss':
        h=pd.read_csv(f'/mnt/project-files/dump_temp_lab/toss60/toss_{t}_60m.csv.gz');h.index=pd.to_datetime(h.t,unit='s',utc=True).dt.tz_convert(NY).dt.floor('h');h=h[['open','high','low','close']].astype(float);h=h.groupby(level=0).agg({'open':'first','high':'max','low':'min','close':'last'})
        st='2022-02-01'
    else: h=yh(t);st='2024-04-01'
    d=sess(h.index);k=np.minimum(np.searchsorted(y.index.values,d.values),len(y)-1);yc=y.close.values[k]
    if src=='toss':
        c=h.close[h.index.hour==15];c.index=sess(c.index);f=(y.close/c).dropna();h=h.mul(float(f.median()),axis=0);bad=int((abs(f/f.median()-1)>.05).sum())
    else: bad=0
    r=h.close.values/yc;ok=(r>.6)&(r<1.6);bad+=int((~ok).sum());h=h[ok];d=d[ok]
    h['high']=np.minimum(h.high,h[['open','close']].max(axis=1)*1.15);h['low']=np.maximum(h.low,h[['open','close']].min(axis=1)*.85)
    o=build(h,y);o=o[o.index>=st];s=T(o);E,_=levels(s,o,zones(o,22,25,30))
    Q=[]
    for q in(1,2,3):
        for i in ev(E,q):
            z=s.one(i)
            if z: z.update(k=q,tk=t,src=src,day=o.s.values[i]);Q.append(z)
    B=pd.DataFrame([s.one(i) for i in range(0,s.n-1,11)]);B['tk']=t;B['src']=src
    return t,src,len(o),bad,pd.DataFrame(Q),B
if __name__=='__main__':
    J=[('toss',t) for t in('TQQQ','TNA','SPXL')]+[('yahoo',t) for t in YH]
    with ProcessPoolExecutor(8) as ex: R=list(ex.map(mk,J))
    print([(r[0],r[1],r[2],r[3]) for r in R]);Q=pd.concat([r[4] for r in R]);B=pd.concat([r[5] for r in R]);Q.to_pickle('d/etfQ.pkl');B.to_pickle('d/etfB.pkl')
    M=~Q.tk.isin(['SOXL','KORU'])
    def tab(Q,B,nm):
        out=[{'때':'아무 때','n':len(B),**{c:round(100*B[c].mean(),2) for c in('f5','f10','f20','x','hold10','up1st')}}]
        for q in(1,2,3):
            a=Q[Q.k==q];g=a.groupby('day')[['f5','f10','f20','x','hold10','up1st','mae']].mean();r={'때':f'{q}개','n':len(a),'날':len(g)}
            for c in('f5','f10','f20','x','hold10','up1st'): r[c]=round(100*g[c].mean(),2)
            r['x승']=round(100*(a.x>0).groupby(a.day).mean().mean());r['f10승']=round(100*(a.f10>0).groupby(a.day).mean().mean());r['추가하락']=round(100*g.mae.median(),1);out.append(r)
        print('--',nm);print(pd.DataFrame(out).to_string(index=False))
    tab(Q[M],B[~B.tk.isin(['SOXL','KORU'])],'다른 17종 전부(토스 22~24초 3종 + 야후 24~26)')
    tab(Q[M&(Q.src=='toss')],B[(B.src=='toss')],'토스 3종 2022-02~2024-02')
    tab(Q[M&(Q.src=='yahoo')],B[(B.src=='yahoo')&~B.tk.isin(['SOXL','KORU'])],'야후 17종 2024-04~')
    tab(Q[(Q.tk=='SOXL')],B[B.tk=='SOXL'],'SOXL 야후 화면(프리·애프터만)');tab(Q[(Q.tk=='KORU')],B[B.tk=='KORU'],'KORU 야후 화면')
    # 부트스트랩(주 단위로 뭉침): 2개-1개, 3개-1개
    rng=np.random.default_rng(3);A=Q[M].copy();A['wk']=pd.to_datetime(A.day).dt.to_period('M').astype(str)
    g=A.groupby(['wk','k','day'])[['f10','x','hold10','f5']].mean().reset_index();W=g.wk.unique();D={w:g[g.wk==w] for w in W}
    S=[]
    for b in range(1000):
        z=pd.concat([D[w] for w in rng.choice(W,len(W))]).groupby('k')[['f5','f10','x','hold10']].mean();S.append([*(z.loc[2]-z.loc[1]),*(z.loc[3]-z.loc[1])])
    S=np.array(S)*100;print('차이 90% 범위 2-1 (f5,f10,x,hold10) 3-1',np.round(np.percentile(S,[5,50,95],axis=0),1).tolist())
