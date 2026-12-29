from eng import *
from fetch import get
for t in('SOXL','KORU'):
    d,_=get(t,'60m',rng='1mo',pp=True);d=d[['open','high','low','close']].dropna();d.index=d.index.floor('h');d=d.groupby(level=0).agg({'open':'first','high':'max','low':'min','close':'last'})
    y,_=get(t,'1d',rng='2y');y.index=y.index.normalize().tz_localize(None);y=y[['open','high','low','close']].dropna();y=y[~y.index.duplicated(keep='last')]
    h=hourly(t);x=pd.concat([h,d[d.index>h.index[-1]]]);o=build(x,y);l=o.iloc[-1];print(t,o.index[-1],'값',l.close,'1h',round(l.R1,1),'4h',round(l.R4,1),'D',round(l.RD,1),'| 야후 화면만',build(d,y).iloc[-1][['R1','R4','RD']].round(1).tolist())
    yc=y.close.iloc[:-1] if y.index[-1]==o.s.iloc[-1] else y.close;r,U,D=wilder(yc.values);print('  어제까지 일봉',yc.index[-1].date(),round(yc.iloc[-1],2),round(r[-1],1))
    P=np.linspace(yc.iloc[-1]*.3,yc.iloc[-1]*1.2,4000);q=prov(U[-1],D[-1],yc.values[-1],P);print('  오늘 종가가 얼마면 일봉 RSI',{th:round(float(P[np.searchsorted(q,th)]),2) for th in(30,25,22,20)})
    b=pd.Series(o.close.values,o.b4.values).groupby(level=0).last();r,U,D=wilder(b.values[:-1]);q=prov(U[-1],D[-1],b.values[-2],P);print('  지금 4시간봉 안에서',{th:round(float(P[np.searchsorted(q,th)]),2) for th in(25,22,20)})
    r,U,D=wilder(x.close.values);q=prov(U[-1],D[-1],x.close.values[-1],P);print('  다음 1시간봉에서',{th:round(float(P[np.searchsorted(q,th)]),2) for th in(22,20)});z=o[o.index>='2026-12-01'];print('  12월 최저 RSI',z[['R1','R4','RD']].min().round(1).to_dict())
    # 마지막 겹침
    for nm,th in(('본',(22,25,30)),):
        k=sum(q.astype(int) for q in zones(o,*th));kk=pd.Series(k,o.index);print('  마지막 k≥2',kk[kk>=2].index[-1],'k=3',kk[kk>=3].index[-1])
