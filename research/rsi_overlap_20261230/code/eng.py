from lib import *
COST=.0025
class T:
    def __init__(s,o):
        o=o.copy();o['sn']=pd.factorize(o.s)[0];s.o=o;s.ix=o.index;s.n=len(o)
        s.O,s.H,s.L,s.C=[o[k].values for k in('open','high','low','close')];s.R1=o.R1.values;s.sn=o.sn.values;s.w=((o.index.hour+4)%24).values
        s.first=np.searchsorted(s.sn,np.arange(s.sn[-1]+2))
    def end(s,i,H):
        g=s.sn[i]+H
        if g>s.sn[-1]: return -1
        lo,hi=s.first[g],s.first[g+1];j=lo+max(np.searchsorted(s.w[lo:hi],s.w[i],side='right')-1,0);return int(j)
    def one(s,i):
        """신호 봉 i의 모든 잣대"""
        a=i+1;q={'t':s.ix[i],'i':i}
        if a>=s.n: return None
        e=s.O[a];q['e']=e
        for H in(5,10,20):
            j=s.end(i,H);q[f'f{H}']=s.C[j]/e-1-COST if j>=0 else np.nan
        j5=s.end(i,5);k=np.flatnonzero(s.R1[a:(j5 if j5>=0 else s.n-1)+1]>=50)
        q['x']=np.nan;q['xj']=s.n
        if len(k): q['xj']=a+k[0];q['x']=s.C[a+k[0]]/e-1-COST
        elif j5>=0: q['xj']=j5;q['x']=s.C[j5]/e-1-COST
        j=s.end(i,20)
        if j>=0:
            L=s.L[a:j+1];Hh=s.H[a:j+1];q['mae']=L.min()/e-1;q['mfe']=Hh.max()/e-1;q['hold10']=float(q['mae']>=-.10)
            u=np.flatnonzero(Hh>=e*1.1);d=np.flatnonzero(L<=e*.9);u=u[0] if len(u) else 1e9;d=d[0] if len(d) else 1e9;q['up1st']=1. if u<d else 0.  # 같은 봉이면 진 것으로
            q['lowlag']=(s.sn[a+int(L.argmin())]-s.sn[i])
        return q
    def trades(s,z,ex='f10'):
        """조합 z의 첫 시각들. 앞 거래가 끝나고 z가 한 번 풀린 뒤에만 다시"""
        o=[];free=-1;arm=True;H={'f5':5,'f10':10,'f20':20}.get(ex)
        for i in range(s.n-1):
            if not z[i]:
                if i>free: arm=True
                continue
            if arm and i>free:
                q=s.one(i)
                if q is None: continue
                o.append(q);arm=False
                if ex=='x': free=q['xj']
                else: e=s.end(i,H);free=e if e>=0 else s.n
        return pd.DataFrame(o)
def zones(o,a,b,c): return (o.R1<=a).values,(o.R4<=b).values,(o.RD<=c).values
def levels(s,o,Z,rec=50):
    """묶음: k≥1에서 시작, 모두 구간을 벗어나고 1h RSI≥rec이면 끝. 묶음마다 k가 처음 1,2,3 된 시각"""
    k=sum(z.astype(int) for z in Z);E=[];cur=None
    for i in range(s.n-1):
        if cur is None:
            if k[i]>=1: cur={'st':i,1:i};E.append(cur)
            else: continue
        for q in(2,3):
            if k[i]>=q and q not in cur: cur[q]=i
        if s.R1[i]>=rec and k[i]==0: cur['en']=i;cur=None
    return E,k
def bull(sym):
    """강세 1, 약세 0 (어제 종가까지)"""
    y=daily(sym).close;st=1;hi=lo=y.iloc[0];o=[]
    for v in y:
        if st:
            hi=max(hi,v)
            if v<=hi*.75: st=0;lo=v
        else:
            lo=min(lo,v)
            if v>=lo*1.5: st=1;hi=v
        o.append(st)
    return pd.Series(o,y.index)
def load(t,off=0):
    y=daily(t);o=build(hourly(t),y,off);o['ret']=np.nan
    b=bull({'SOXL':'SOX','KORU':'EWY'}[t]);k=np.searchsorted(b.index.values,o.s.values)-1;o['bull']=b.values[k]
    v=y.close.pct_change().rolling(20).std();k=np.searchsorted(v.index.values,o.s.values)-1;o['vol']=v.values[k]
    return o[o.index>='2022-01-01']
def stat(q,c='f10'):
    v=q[c].dropna()
    if len(v)==0: return dict(n=0)
    b=np.sort(v.values)[:-3];return dict(n=len(v),win=(v>0).mean(),avg=v.mean(),med=v.median(),worst=v.min(),ex3=b.mean() if len(b) else np.nan)
