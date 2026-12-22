"""공통 엔진: 자료 합치기, 조건 만들기, 익절·손절 셈, 겹치지 않는 매매 집계."""
import numpy as np, pandas as pd, json
from numba import njit, prange
RAW='/tmp/w/raw/'; H=3600_000; D=24*H; COST=0.0015
LV=np.array([.01,.02,.03,.05,.08,.10,.15]); TP=[0,1,2,3,4]; SL=[0,1,2,3,4,5,6,-1]
HOR=[1,4,12,24,72,168,336,720,1440,2160]; LONGH=[180*24,365*24]
ms=lambda s:int(pd.Timestamp(s).value//10**6)
P={'old':(ms('2012-01-01'),ms('2017-08-17')),'find':(ms('2017-08-17'),ms('2022-01-01')),'check':(ms('2022-01-01'),ms('2027-01-01'))}

def fine(sym='BTC'):
    if sym=='BTC':
        b=pd.read_parquet(RAW+'BTCUSDT_5m.parquet'); a=pd.read_parquet(RAW+'BITSTAMP_1h.parquet')
        a=a[a.t+H<=b.t.iloc[0]]; b=b.iloc[:-1]
        return pd.concat([a,b],ignore_index=True)
    return pd.read_parquet(RAW+f'{sym}USDT_5m.parquet').iloc[:-1].reset_index(drop=True)
def agg(f,step):
    k=f.t//step*step
    g=f.groupby(k).agg(o=('o','first'),h=('h','max'),l=('l','min'),c=('c','last'),v=('v','sum'))
    g=g[g.index+step<=f.t.iloc[-1]+300_000]      # 덜 끝난 봉은 뺌
    return g

@njit(parallel=True)
def scan(t,o,h,l,ent,LV,maxms):
    n=len(ent); m=len(LV); up=np.full((n,m),-1,np.int32); dn=np.full((n,m),-1,np.int32); N=len(t); last=np.full(n,-1,np.int32)
    for i in prange(n):
        e=ent[i]
        if e<0: continue
        p=o[e]; te=t[e]+maxms; a=0; b=0; j=e
        while j<N and t[j]<te and (a<m or b<m):
            while a<m and h[j]>=p*(1+LV[a]): up[i,a]=j; a+=1
            while b<m and l[j]<=p*(1-LV[b]): dn[i,b]=j; b+=1
            j+=1
        k=j
        if a<m or b<m:
            last[i]=k if k<N else -1          # 시간 만료 봉(그 봉 시가에 정리), 자료 끝이면 -1
        else: last[i]=2**30
    return up,dn,last

class Book:
    def __init__(s,sym='BTC'):
        f=s.f=fine(sym); s.h1=agg(f,H); s.h4=agg(f,4*H); s.d1=agg(f,D)
        s.T=np.arange(f.t.iloc[0]//H*H+H, f.t.iloc[-1]+1, H)            # 진입 가능한 정각들
        t,o,h,l=[f[x].values for x in 'tohl']
        e=np.searchsorted(t,s.T); ok=(e<len(t)); e2=np.where(ok,e,0)
        s.ent=np.where(ok&(t[e2]-s.T<=H),e2,-1).astype(np.int64)
        s.up,s.dn,s.last=scan(t,o,h,l,s.ent,LV,30*D); s.t,s.o=t,o
        s.exits=[]; R=[];X=[]
        for side in (1,-1):
            for hh in HOR: r,x=s.hold(side,hh); s.exits.append((side,'hold',hh,0)); R.append(r);X.append(x)
            for a in TP:
                for b in SL: r,x=s.barrier(side,a,b); s.exits.append((side,'tpsl',LV[a],LV[b] if b>=0 else np.nan)); R.append(r);X.append(x)
        s.R=np.array(R,np.float32); s.X=np.array(X,np.int32)
    def _fin(s,side,px,ti,bad):
        p=s.o[np.maximum(s.ent,0)]; r=side*(px/p-1)-COST; r=np.where(bad|(s.ent<0),np.nan,r)
        x=np.searchsorted(s.T,ti); return r,np.maximum(x,np.arange(len(s.T))+1)
    def hold(s,side,hh):
        e=np.maximum(s.ent,0); j=np.searchsorted(s.t,s.t[e]+hh*H); bad=j>=len(s.t); j=np.where(bad,0,j)
        return s._fin(side,s.o[j],s.t[j],bad)
    def barrier(s,side,a,b):
        e=np.maximum(s.ent,0); p=s.o[e]; big=2**30
        tp=(s.up if side>0 else s.dn)[:,a].astype(np.int64); tp=np.where(tp<0,big,tp)
        if b>=0: sl=(s.dn if side>0 else s.up)[:,b].astype(np.int64); sl=np.where(sl<0,big,sl)
        else: sl=np.full(len(e),big)
        isl=(sl<=tp)&(sl<big); itp=(tp<sl); tm=~isl&~itp
        bad=tm&((s.last<0)|(s.last>=big)); j=np.where(isl,sl,np.where(itp,tp,s.last)); j=np.where(bad|(j>=big),0,j)
        lvs=p*(1-side*LV[b]) if b>=0 else p
        fill_sl=np.where(side>0,np.minimum(lvs,s.o[j]),np.maximum(lvs,s.o[j])); 
        fill_sl=np.where(j==e,lvs,fill_sl)
        px=np.where(isl,fill_sl,np.where(itp,p*(1+side*LV[a]),s.o[j]))
        return s._fin(side,px,s.t[j]+300_000*(~tm),bad)

def rsi(c,n):
    d=c.diff(); u=d.clip(lower=0).ewm(alpha=1/n,adjust=False,min_periods=n).mean(); w=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False,min_periods=n).mean()
    return 100-100/(1+u/w)
def conds(b,daily):
    c,o,h,l,v=b.c,b.o,b.h,b.l,b.v; r=c.pct_change(); z=(c-c.rolling(20).mean())/c.rolling(20).std(); sd=r.rolling(20).std().shift(1); s=r/sd
    R=rsi(c,14);R2=rsi(c,2); dn=(r<0).astype(int); up=(r>0).astype(int)
    run=lambda x:x.groupby((x==0).cumsum()).cumsum(); rd,ru=run(dn),run(up); C={}
    for k in (20,25,30,35): C[f'RSI14<{k}']=R<k
    for k in (65,70,75,80): C[f'RSI14>{k}']=R>k
    for k in (5,10): C[f'RSI2<{k}']=R2<k; C[f'RSI2>{100-k}']=R2>100-k
    C['RSI14 30 상향돌파']=(R>30)&(R.shift(1)<=30); C['RSI14 70 하향돌파']=(R<70)&(R.shift(1)>=70)
    for k in (3,4,5,6): C[f'{k}연속 하락']=rd>=k; C[f'{k}연속 상승']=ru>=k
    for k in (2,3): C[f'-{k}σ 급락봉']=s<=-k; C[f'+{k}σ 급등봉']=s>=k
    for k in (3,5,7,10): C[f'봉 -{k}%↓']=r<=-k/100; C[f'봉 +{k}%↑']=r>=k/100
    for k in (2,2.5,3): C[f'볼린저 z<-{k}']=z<-k; C[f'볼린저 z>{k}']=z>k
    for n in (20,55): C[f'{n}봉 신고가']=c>h.rolling(n).max().shift(1); C[f'{n}봉 신저가']=c<l.rolling(n).min().shift(1)
    dd=c/h.rolling(30).max()-1; ru30=c/l.rolling(30).min()-1
    for k in (10,20,30): C[f'30봉 고점 대비 -{k}%↓']=dd<=-k/100; C[f'30봉 저점 대비 +{k}%↑']=ru30>=k/100
    vr=v/v.rolling(20).mean().shift(1); rng=(h-l).replace(0,np.nan)
    C['거래량3배 하락봉']=(vr>=3)&(r<0); C['거래량3배 상승봉']=(vr>=3)&(r>0)
    big=rng/c>=rng.div(c).rolling(20).mean().shift(1)*1.5
    C['긴 아래꼬리']=big&((np.minimum(o,c)-l)/rng>=.6); C['긴 위꼬리']=big&((h-np.maximum(o,c))/rng>=.6)
    for n in (2,3):
        for k in (3,5): C[f'{n}일+ 하락 뒤 첫 +{k}%↑']=(rd.shift(1)>=n)&(r>=k/100)
        C[f'{n}일+ 하락 뒤 첫 +2σ↑']=(rd.shift(1)>=n)&(s>=2)
        C[f'{n}일+ 상승 뒤 첫 -2σ↓']=(ru.shift(1)>=n)&(s<=-2)
    ma=lambda n:c.rolling(n).mean()
    C['20>50 골든크로스']=(ma(20)>ma(50))&(ma(20).shift(1)<=ma(50).shift(1)); C['20<50 데드크로스']=(ma(20)<ma(50))&(ma(20).shift(1)>=ma(50).shift(1))
    if daily:
        m=pd.DataFrame(json.load(open(RAW+'mvrv.json'))['data'])
        m=pd.Series(m.CapMVRVCur.astype(float).values,index=[ms(x[:10]) for x in m.time]); mv=m.reindex(b.index-D)   # 하루 늦게 앎
        mv.index=b.index
        for k in (.8,.9,1.0,1.2): C[f'MVRV<{k}']=mv<k
        for k in (2.5,3.0,3.5): C[f'MVRV>{k}']=mv>k
    return C
def regimes(bk):
    c=bk.d1.c; a=c.rolling(50).mean(); b=c.rolling(200).mean(); ok=b.notna()
    G={'전체':ok|True,'200일선 위':ok&(c>b),'200일선 아래':ok&(c<b),'50·200일선 위':ok&(c>b)&(c>a),'50·200일선 아래':ok&(c<b)&(c<a)}
    out={}
    for k,g in G.items():
        i=np.searchsorted(g.index.values+D,bk.T,side='right')-1; out[k]=np.where(i>=0,g.values[np.maximum(i,0)],False)
    return out
def signals(bk):
    """이름 → 정각 격자 위의 위치 목록"""
    G=regimes(bk); S={}
    for tf,b,st in (('1일',bk.d1,D),('4시간',bk.h4,4*H),('1시간',bk.h1,H)):
        for k,x in conds(b,tf=='1일').items():
            t=b.index.values[x.fillna(False).values.astype(bool)]+st; i=np.searchsorted(bk.T,t); i=i[(i<len(bk.T))]; i=i[np.isin(bk.T[i],t)]
            for g,m in G.items(): S[(tf,k,g)]=i[m[i]].astype(np.int64)
    return S
@njit(parallel=True)
def tally(sig,off,R,X,lo,hi,shift):
    """겹치지 않게 매매해 집계. shift>0이면 구간 안에서 신호를 통째로 민다(가짜 신호)."""
    E=R.shape[0]; K=len(off)-1; out=np.zeros((K,E,5)); L=hi-lo
    for k in prange(K):
        a=sig[off[k]:off[k+1]]; a=a[(a>=lo)&(a<hi)]
        if shift>0: a=np.sort((a-lo+shift)%L+lo)
        for e in range(E):
            fr=-1;n=0;w=0;s=0.;q=0.;mn=9.
            for i in a:
                if i<fr: continue
                r=R[e,i]
                if np.isnan(r): continue
                n+=1; s+=r; q+=r*r; w+=r>0; mn=min(mn,r); fr=X[e,i]
            if n:
                out[k,e,0]=n; out[k,e,1]=w/n; out[k,e,2]=s/n; out[k,e,3]=np.sqrt(max(q/n-(s/n)**2,0.)); out[k,e,4]=mn
    return out
def pack(S):
    ks=list(S); off=np.cumsum([0]+[len(S[k]) for k in ks]); return ks,np.concatenate([S[k] for k in ks]),off
def rng_(bk,p): a,b=P[p]; return np.searchsorted(bk.T,a),np.searchsorted(bk.T,b)
