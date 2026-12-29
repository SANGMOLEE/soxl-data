"""긴 일봉: SOX 3배 합성+SOXL, EWY 3배 합성+KORU"""
from r1 import *
import warnings;warnings.filterwarnings('ignore')
def synth(b,l,fee=.0095/252):
    x=daily(b);y=daily(l);r=x.close.pct_change();a=pd.DataFrame(index=x.index);p=x.close.shift()
    # 하루 안: 시가·고가·저가도 어제 종가 대비 3배
    c=(1+3*r-fee).clip(lower=.02);lv=c.fillna(1).cumprod();pv=lv.shift()
    for k in('open','high','low'): a[k]=pv*(1+3*(x[k]/p-1)).clip(lower=.02)
    a['close']=lv;a=a.dropna();s=y.index[20];f=y.close[s]/a.close[s] if s in a.index else y.close[s]/a.close.asof(s)
    return pd.concat([a[a.index<s]*f,y[y.index>=s]]),s
def rs(c,n): return pd.Series(wilder(c.values,n)[0],c.index)
if __name__=='__main__':
    for t,b in(('SOXL','SOX'),('KORU','EWY')):
        y,s0=synth(b,t);o=load(t);z=o[o.index.hour==15];z=z[~z.index.duplicated()];z.index=z.s
        best={}
        for c in('R1','R4'):
            q={n:round(float(pd.concat([z[c],rs(y.close,n)],axis=1).dropna().corr('spearman').iloc[0,1]),3) for n in(2,3,4,5,6,7)};best[c]=max(q,key=q.get);print(t,c,'마감 때 닮음',q)
        a=rs(y.close,best['R1']);d=rs(y.close,best['R4']);D=rs(y.close,14);j=z.index.intersection(y.index)
        fa=float((z.R1[j]<=22).mean());fb=float((z.R4[j]<=25).mean());ta=a[j].quantile(max(fa,1e-3));tb=d[j].quantile(max(fb,1e-3))
        # 하루 중 닿은 비율로 문턱을 맞춤(시간봉 신호는 하루 중에도 켜짐)
        fa=float((o.R1<=22).groupby(o.s.values).max().mean());fb=float((o.R4<=25).groupby(o.s.values).max().mean());ta=a[j].quantile(fa);tb=d[j].quantile(fb)
        print(t,'문턱 1h≈RSI',best['R1'],round(ta,1),'(하루 비율',round(fa,3),') 4h≈RSI',best['R4'],round(tb,1),'(',round(fb,3),')')
        k=(a<=ta).astype(int)+(d<=tb).astype(int)+(D<=30).astype(int);O,H,L,C=[y[c].values for c in('open','high','low','close')];n=len(y)
        B=pd.DataFrame(index=y.index)
        for h in(5,10,20,60): v=np.full(n,np.nan);v[:n-h]=C[h:]/np.r_[O[1:],np.nan][:n-h]-1-COST;B[f'f{h}']=v
        m=np.full(n,np.nan)
        for i in range(n-21): m[i]=L[i+1:i+21].min()/O[i+1]-1
        B['mae']=m;B['hold10']=np.where(np.isnan(m),np.nan,m>=-.10);B['k']=k;bl=bull(b).reindex(y.index).shift().fillna(1);B['bull']=bl
        rx=a.values;v=np.full(n,np.nan)
        for i in range(n-6):
            w=np.flatnonzero(rx[i+1:i+6]>=50);e=i+1+(w[0] if len(w) else 4);v[i]=C[e]/O[i+1]-1-COST
        B['x']=v
        E=[];cur=None
        for i in range(20,n-1):
            if cur is None:
                if k.values[i]>=1: cur={1:i};E.append(cur)
                else: continue
            for q in(2,3):
                if k.values[i]>=q and q not in cur: cur[q]=i
            if k.values[i]==0 and rx[i]>=50: cur=None
        def show(nm,f):
            r=[]
            for q in(0,1,2,3):
                ii=[i for i in(range(20,n-1) if q==0 else [e[q] for e in E if q in e]) if f(i)];g=B.iloc[ii]
                r.append({'때':'아무 날' if q==0 else f'{q}개','n':len(g),**{c:round(100*g[c].mean(),1) for c in('f5','f10','f20','f60','x','hold10')},'x승':round(100*(g.x>0).mean()),'f10승':round(100*(g.f10>0).mean()),'f20승':round(100*(g.f20>0).mean()),'추가하락중앙':round(100*g.mae.median(),1),'추가하락최대':round(100*g.mae.min(),1)})
            print('--',t,nm);print(pd.DataFrame(r).to_string(index=False))
        ix=y.index;show('전체',lambda i:True);show(f'합성({ix[0].year}~{s0.year})',lambda i:ix[i]<s0);show(f'진짜({s0.year}~2021)',lambda i:s0<=ix[i]<pd.Timestamp('2022'));show('2022~',lambda i:ix[i]>=pd.Timestamp('2022'));show('강세',lambda i:bl.iloc[i]==1);show('약세',lambda i:bl.iloc[i]==0)
        # 일봉 30 이하 첫날, 일봉 22 이하
        for th in(20,22,25,30):
            u=(D<=th).values;free=-1;ii=[]
            for i in range(20,n-1):
                if u[i] and i>free: ii.append(i);free=i+10
            g=B.iloc[ii];print(t,'일봉 RSI≤',th,'(10일 간격)',len(g),{c:round(100*g[c].mean(),1) for c in('f5','f10','f20','f60','hold10')},'10일 승',f"{int((g.f10>0).sum())}/{len(g)}",'20일 승',f"{int((g.f20>0).sum())}/{len(g)}",'추가하락 중앙',round(100*g.mae.median(),1))
