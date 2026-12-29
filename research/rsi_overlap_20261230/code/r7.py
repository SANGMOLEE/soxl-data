"""3개 겹침 날짜 대조, 긴 일봉 확률, 3배 ETF 17종 긴 일봉"""
from r6 import *;from tab import full
import io,contextlib
rng=np.random.default_rng(5)
def dayk(y,fa,fb,na=2,nb=3,ref=None):
    a=rs(y.close,na);d=rs(y.close,nb);D=rs(y.close,14);j=ref if ref is not None else y.index
    ta,tb=a[j].quantile(fa),d[j].quantile(fb);k=(a<=ta).astype(int)+(d<=tb).astype(int)+(D<=30).astype(int);return a,d,D,k
def eps(k,a):
    E=[];cur=None;kv,av=k.values,a.values
    for i in range(20,len(k)-1):
        if cur is None:
            if kv[i]>=1: cur={1:i};E.append(cur)
            else: continue
        for q in(2,3):
            if kv[i]>=q and q not in cur: cur[q]=i
        if kv[i]==0 and av[i]>=50: cur=None
    return E
def fw(y,a):
    O,L,C=[y[c].values for c in('open','low','close')];n=len(y);B=pd.DataFrame(index=y.index)
    for h in(5,10,20,60): v=np.full(n,np.nan);v[:n-h]=C[h:]/np.r_[O[1:],np.nan][:n-h]-1-COST;B[f'f{h}']=v
    m=np.full(n,np.nan)
    for i in range(n-21): m[i]=L[i+1:i+21].min()/O[i+1]-1
    B['mae']=m;B['hold10']=np.where(np.isnan(m),np.nan,m>=-.10);v=np.full(n,np.nan)
    for i in range(n-6):
        w=np.flatnonzero(a.values[i+1:i+6]>=50);e=i+1+(w[0] if len(w) else 4);v[i]=C[e]/O[i+1]-1-COST
    B['x']=v;return B
if __name__=='__main__':
    FR={'SOXL':(.123,.041),'KORU':(.094,.051)}
    for t,b in(('SOXL','SOX'),('KORU','EWY')):
        y,s0=synth(b,t);o=load(t);ref=pd.DatetimeIndex(sorted(set(o.s))).intersection(y.index);a,d,D,k=dayk(y,*FR[t],ref=ref);B=fw(y,a);E=eps(k,a)
        i3=[e[3] for e in E if 3 in e];i2=[e[2] for e in E if 2 in e];i1=[e[1] for e in E]
        g=B.iloc[i3];print('\n',t,'긴 일봉 3개',len(i3));print(pd.DataFrame({'날':[str(x.date()) for x in g.index],'f5':(100*g.f5).round(1).values,'f10':(100*g.f10).round(1).values,'f20':(100*g.f20).round(1).values,'f60':(100*g.f60).round(1).values,'추가하락':(100*g.mae).round(1).values,'RSI14':D.values[i3].round(1)}).to_string(index=False))
        # 1,2,3 차이: 묶음 부트스트랩
        for c in('f5','f10','f20','x','hold10'):
            v1,v2,v3=[B[c].values[np.array(i)] for i in(i1,i2,i3)];v1,v2,v3=[v[~np.isnan(v)] for v in(v1,v2,v3)];al=B[c].dropna().values
            bs=lambda u,w:np.array([rng.choice(u,len(u)).mean()-rng.choice(w,len(w)).mean() for _ in range(4000)])
            q=lambda z:[round(100*float(np.mean(z)),1),f"P(>0) {np.mean(z>0):.3f}"]
            S=np.array([rng.choice(al,len(v3)).mean() for _ in range(5000)]);S2=np.array([rng.choice(al,len(v2)).mean() for _ in range(5000)])
            print(c,'2-1',q(bs(v2,v1)),'3-2',q(bs(v3,v2)),'3이 아무 날보다 나쁠 우연',round(float((S<=v3.mean()).mean()),3),'2가 나을 우연',round(float((S2>=v2.mean()).mean()),3))
        # 시간봉으로 본 3개 겹침
        s,F=full(t);H,_=levels(s,s.o,zones(s.o,22,25,30))
        g=F.iloc[[e[3] for e in H if 3 in e]];print(t,'시간봉 3개');print(pd.DataFrame({'때':[str(x)[:16] for x in g.t],'값':g.e.round(2),'RSI50':(100*g.x).round(1),'f5':(100*g.f5).round(1),'f10':(100*g.f10).round(1),'f20':(100*g.f20).round(1),'추가하락':(100*g.mae).round(1),'최대상승':(100*g.mfe).round(1),'저점까지 거래일':g.lowlag}).to_string(index=False))
    # 17종 긴 일봉
    P=[]
    for t in 'TQQQ TNA SPXL TECL FAS YINN LABU UDOW CURE NAIL DPST WEBL ERX EDC DFEN RETL DRN'.split():
        y=daily(t);y=y[(y>0).all(axis=1)];a,d,D,k=dayk(y,.12,.045);B=fw(y,a);E=eps(k,a);B['tk']=t;B['k']=-1
        for q in(1,2,3): g=B.iloc[[e[q] for e in E if q in e]].copy();g['k']=q;P.append(g)
        g=B.iloc[20:].copy();g['k']=0;P.append(g)
    P=pd.concat(P);P['ym']=P.index
    r=[]
    for lab,m in(('전체',P.index>'1900'),('~2021',P.index<'2022'),('2022~',P.index>='2022')):
        for q in(0,1,2,3):
            g=P[m&(P.k==q)];h=g.groupby(level=0)[['f5','f10','f20','f60','x','hold10','mae']].mean();r.append({'기간':lab,'때':q,'n':len(g),'날':len(h),'달':h.index.to_period('M').nunique(),**{c:round(100*h[c].mean(),1) for c in('f5','f10','f20','f60','x','hold10')},'f10승':round(100*(g.f10>0).groupby(level=0).mean().mean()),'추가하락중앙':round(100*h.mae.median(),1)})
    print('\n17종 긴 일봉(하루 1표)');print(pd.DataFrame(r).to_string(index=False))
    A=P[P.k>0].copy();A['m']=A.index.to_period('M').astype(str);g=A.groupby([A.index,'k','m'])[['f5','f10','x','hold10']].mean().reset_index();D_={w:x for w,x in g.groupby('m')};W=list(D_)
    S=[]
    for _ in range(600): z=pd.concat([D_[w] for w in rng.choice(W,len(W))]).groupby('k')[['f5','f10','x','hold10']].mean();S.append([*(z.loc[2]-z.loc[1]),*(z.loc[3]-z.loc[2])])
    print('달 뭉침 90% 범위 2-1(f5,f10,x,hold10), 3-2',np.round(100*np.percentile(S,[5,50,95],axis=0),1).tolist())
