import pandas as pd,numpy as np,pickle
NY='America/New_York';TH='/mnt/project-files/soxl_compass/toss_hourly/toss_%s_60m.csv.gz'
def rd(p):
    d=pd.read_csv(p,index_col=0);d.index=pd.to_datetime(d.index,utc=True).tz_convert(NY);return d[['open','high','low','close']]
def daily(t):
    y=pd.read_pickle(f'd/{t}_1d.pkl');y.index=y.index.normalize().tz_localize(None);y=y[['open','high','low','close']].dropna();return y[~y.index.duplicated(keep='last')]
def yh(t):
    y=pd.read_pickle(f'd/{t}_60m.pkl')[['open','high','low','close']].dropna();y.index=y.index.floor('h');y=y.groupby(level=0).agg({'open':'first','high':'max','low':'min','close':'last'});return y
def hourly(t):
    return rd(TH%t).iloc[:-1]
def wilder(c,n=14):
    """닫힌 봉 RSI와 평균 상승·하락(다음 봉 잠정값 셈에 씀)"""
    c=np.asarray(c,float);N=len(c);U=np.full(N,np.nan);D=np.full(N,np.nan);d=np.diff(c,prepend=np.nan)
    u=np.where(d>0,d,0.);w=np.where(d<0,-d,0.)
    U[n]=u[1:n+1].mean();D[n]=w[1:n+1].mean()
    for i in range(n+1,N): U[i]=(U[i-1]*(n-1)+u[i])/n;D[i]=(D[i-1]*(n-1)+w[i])/n
    return 100*U/(U+D),U,D
def prov(U,D,last,p,n=14):
    """닫힌 값 U,D와 마지막 닫힌 종가 last 위에 지금 값 p를 한 봉으로 얹은 RSI"""
    x=p-last;u=(U*(n-1)+np.maximum(x,0))/n;d=(D*(n-1)+np.maximum(-x,0))/n;return 100*u/(u+d)
def sess(ix):
    """그 시각이 속한 거래일: 20시부터는 다음 날"""
    s=(ix+pd.Timedelta(hours=4)).normalize().tz_localize(None);return s
def build(h,y,off=0,n=14):
    """h: 시간봉, y: 일봉. 돌려줌: 시간마다 R1,R4,RD(화면 값), C4,CD(닫힌 봉 값)"""
    o=h.copy();c=h.close.values;o['R1']=wilder(c,n)[0]
    # 4시간봉: 뉴욕 20·0·4·8·12·16시 시작(off시간 밀기). 벽시계 기준
    loc=h.index.tz_localize(None);b=(loc-pd.Timedelta(hours=off)).floor('4h');o['b4']=b
    g=h.close.groupby(b.values).last();r,U,D=wilder(g.values,n);k=np.searchsorted(g.index.values,b.values)
    last=np.r_[True,b.values[1:]!=b.values[:-1]];last=np.r_[last[1:],True]
    q=np.full(len(h),np.nan);m=k>0;q[m]=prov(U[k[m]-1],D[k[m]-1],g.values[k[m]-1],c[m],n);o['R4']=q
    o['C4']=np.where(last,r[k],np.where(m,r[np.maximum(k-1,0)],np.nan))
    # 일봉
    s=sess(h.index);yc=y.close;r,U,D=wilder(yc.values,n);k=np.searchsorted(yc.index.values,s.values)  # 그날 자리(그날이 일봉에 없으면 다음 자리)
    k=np.minimum(k,len(yc)-1+1);m=k>0;q=np.full(len(h),np.nan);q[m]=prov(U[k[m]-1],D[k[m]-1],yc.values[k[m]-1],c[m],n)
    done=(h.index.hour>=15)&(h.index.hour<20);kk=np.minimum(k,len(yc)-1);same=yc.index.values[kk]==s.values
    q=np.where(done&same,r[kk],q);o['RD']=q;o['CD']=np.where(done&same,r[kk],np.where(m,r[np.maximum(k-1,0)],np.nan));o['s']=s
    return o
