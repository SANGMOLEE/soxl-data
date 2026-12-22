"""R10 변동성 맞춤 비중, R19 커뮤니티 매매법. 전략형: 두 구간 샤프·낙폭을 단순 보유와 비교."""
from lab2 import *
def st(r):
    r=r.dropna(); e=(1+r).cumprod(); return (e.iloc[-1]**(252/len(e))-1)*100,(e/e.cummax()-1).min()*100,r.mean()/r.std()*252**.5
def show(nm,r,hold,splits=(("2010~19",None,"2019-12-31"),("2020~26","2020-01-01",None))):
    o=[];g=[]
    for l,a,b in splits:
        s,h=st(r.loc[a:b]),st(hold.loc[a:b]); o.append(f"{l}: 연 {s[0]:+6.1f}% 낙폭 {s[1]:4.0f}% 샤프 {s[2]:.2f} (보유 {h[0]:+6.1f}% {h[1]:4.0f}% {h[2]:.2f})"); g.append(s[2]>h[2])
    print(f"{nm:34s} "+" | ".join(o)+("  ★두 구간 개선" if all(g) else "")); return all(g)
def volw(x,tg,cost=.001,band=.1):
    s=x.r.rolling(20).std().values*252**.5; w=np.zeros(len(x)); 
    for i in range(1,len(x)):
        t=min(1,tg/s[i]) if s[i]==s[i] and s[i]>0 else 0; w[i]=t if abs(t-w[i-1])>band or t==0 else w[i-1]
    w=pd.Series(w,index=x.index); return w.shift(1)*x.r-cost*w.diff().abs().shift(1).fillna(0)
print("=== R10 변동성 맞춤 비중"); cnt={}
for t in CORE:
    x=px(t); x=x[x.index>=max(x.index[0],pd.Timestamp("2010-01-01"))]
    for tg in (.25,.40): cnt.setdefault(tg,[]).append((t,show(f"{t} 목표 {tg*100:.0f}%",volw(x,tg).iloc[21:],x.r.iloc[21:])))
for tg,L in cnt.items(): print(f"목표 {tg*100:.0f}%: 두 구간 샤프 개선 {sum(g for _,g in L)}/17", [t for t,g in L if g])
def muhan(x,top=.10,n=40,c=.001):
    """무한매수법 V2.2형. 별% = top-(top/20)*T, 앞 절반은 평단·별지점 반씩, 뒤 절반은 별지점만. 1/4 별지점 LOC, 3/4 +top 지정가. 소진되면 1/4 종가 정리."""
    o,h,cl=x.open.values,x.high.values,x.close.values; cash=1.;q=0.;avg=0.;T=0.;A=cash/n; eq=np.ones(len(x))
    for i in range(1,len(x)):
        if q==0: A=cash/n; k=A/cl[i]; q=k; avg=cl[i]; cash-=A*(1+c); T=1
        else:
            star=top-top/20*T; lim=avg*(1+top); qs=0
            if h[i]>=lim: p=max(o[i],lim); s=.75*q; cash+=s*p*(1-c); q-=s; T*=.25; qs=1
            if cl[i]>=avg*(1+star) and q>0:
                s=q if qs else .25*q; cash+=s*cl[i]*(1-c); q-=s; T=0 if q<1e-12 else T*.75; q=0 if q<1e-12 else q
            elif q>0:
                amt=0
                if T<n/2: amt=(A/2 if cl[i]<=avg else 0)+(A/2 if cl[i]<avg*(1+star) else 0)
                elif cl[i]<avg*(1+star): amt=A
                if amt>cash/(1+c): s=.25*q; cash+=s*cl[i]*(1-c); q-=s; T*=.75
                elif amt>0: k=amt/cl[i]; avg=(avg*q+amt)/(q+k); q+=k; cash-=amt*(1+c); T+=amt/A
        eq[i]=cash+q*cl[i]
    return pd.Series(eq,index=x.index).pct_change()
def tteol(x,n=7,up=.02,days=10,c=.001):
    cl=x.close.values; cash=1.;L=[];eq=np.ones(len(x))
    for i in range(1,len(x)):
        K=[]
        for q,b,j in L:
            if cl[i]>=b*(1+up) or i-j>=days: cash+=q*cl[i]*(1-c)
            else: K.append((q,b,j))
        L=K; tot=cash+sum(q for q,_,_ in L)*cl[i]
        if cl[i]<=cl[i-1] and len(L)<n: a=min(tot/n,cash/(1+c)); L.append((a/cl[i],cl[i],i)); cash-=a*(1+c)
        eq[i]=cash+sum(q for q,_,_ in L)*cl[i]
    return pd.Series(eq,index=x.index).pct_change()
def band(x,dn=.03,up=.06,n=10,c=.001):
    cl=x.close.values; cash=1.;q=0.;eq=np.ones(len(x))
    for i in range(1,len(x)):
        r=cl[i]/cl[i-1]-1
        if r>=up and q>0: cash+=q*cl[i]*(1-c); q=0
        elif r<=-dn: a=min((cash+q*cl[i])/n,cash/(1+c)); q+=a/cl[i]; cash-=a*(1+c)
        eq[i]=cash+q*cl[i]
    return pd.Series(eq,index=x.index).pct_change()
print("\n=== R19 커뮤니티 매매법")
for t in ("SOXL","TQQQ","UPRO","TNA","TECL","FAS","KORU","YINN","EDC"):
    x=px(t); x=x[x.index>=pd.Timestamp("2010-03-11")]
    show(f"{t} 무한매수 V2.2(10%)",muhan(x),x.r); show(f"{t} 무한매수(12%)",muhan(x,.12),x.r); show(f"{t} 떨사오팔형",tteol(x),x.r); show(f"{t} LOC 밴드",band(x),x.r)
def rsi(c,n=10): d=c.diff(); u=d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); v=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean(); return 100-100/(1+u/v)
P={t:load(t) for t in ("SPY","TQQQ","UVXY","SPXL","TECL","UPRO","SQQQ","TLT")}; ix=P["UVXY"].index; cl=pd.DataFrame({t:P[t].close.reindex(ix) for t in P}); R=pd.DataFrame({t:rsi(P[t].close).reindex(ix) for t in P}); ma2=P["SPY"].close.rolling(200).mean().reindex(ix); t20=P["TQQQ"].close.rolling(20).mean().reindex(ix)
def pick(d):
    if cl.SPY[d]>ma2[d]: return "UVXY" if R.TQQQ[d]>79 or R.SPXL[d]>80 else "TQQQ"
    if R.TQQQ[d]<31: return "TECL"
    if R.SPY[d]<30: return "UPRO"
    if cl.TQQQ[d]<t20[d]: return "SQQQ" if R.SQQQ[d]>R.TLT[d] else "TLT"
    return "TQQQ"
pk=pd.Series([pick(d) for d in ix],index=ix); rr=cl.pct_change(); hp=pk.shift(1); f=pd.Series([rr.at[d,p] if isinstance(p,str) else np.nan for d,p in hp.items()],index=ix)-.002*(hp!=hp.shift(1))
S=(("2012~19",None,"2019-12-31"),("2020~26","2020-01-01",None),("공개 뒤 2022-07~","2022-07-01",None))
show("레딧 TQQQ For The Long Term",f.iloc[2:],rr.TQQQ.iloc[2:],S); show("   그중 200일선만(TQQQ/현금)",(rr.TQQQ.where((cl.SPY>ma2).shift(1,fill_value=False),0)-.001*((cl.SPY>ma2).astype(int).diff().abs().shift(1).fillna(0))).iloc[2:],rr.TQQQ.iloc[2:],S)
print("   종목별 보유일",pk.value_counts().to_dict())
