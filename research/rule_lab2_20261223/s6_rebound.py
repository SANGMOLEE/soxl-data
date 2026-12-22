"""R18 반등 뒤 숏·거울 D 집중연구. (a) 1994~2010 SOX 3배 합성 (b) SOXL 2010~ (c) 필터별 (d) 반도체 개별 종목."""
from lab2 import *
VIX=raw("^VIX").close
def synth():
    d=load("^SOX"); r=d.close.pct_change(); o=pd.DataFrame(index=d.index); p=d.close.shift(1)
    for k,s in ((3,"L"),(-3,"S")):
        c=(1+(k*r).clip(lower=-.95).fillna(0)).cumprod()*100; q=c.shift(1); o["close"+s]=c
        for z in("open","high","low"): o[z+s]=q*(1+k*(d[z]/p-1))
    o["highS"],o["lowS"]=np.maximum(o.highS,o.lowS),np.minimum(o.highS,o.lowS); return o.loc["1994-06-01":"2010-03-10"]
def real(t="SOXL",i="SOXS"):
    x,s=load(t),load(i); o=pd.DataFrame({z+"L":x[z] for z in("open","high","low","close")}); 
    for z in("open","high","low","close"): o[z+"S"]=s[z].reindex(x.index)
    return o
def prep(o):
    o=o.copy(); o["r"]=o.closeL.pct_change(); o["ibs"]=(o.closeL-o.lowL)/(o.highL-o.lowL).replace(0,np.nan); o["ma"]=o.closeL.rolling(200,min_periods=150).mean(); o["v"]=VIX.reindex(o.index).ffill(); o["D"]=(o.r<=-.08)&(o.ibs<.2)&(o.r.shift(1)<0); return o
def shorts(o,bear=True,vix=30,ban=True,win=(2,7),up=.10,tp=.10,sl=.15,hold=5,D=None):
    c,ma,v=o.closeL.values,o.ma.values,o.v.values; so,sh,sll,sc=(o[k+"S"].values for k in("open","high","low","close")); out=[];busy=-1; D=o.D.values if D is None else D; n=len(o)
    for i in np.flatnonzero(D):
        if ban and i+1<n and c[i+1]/c[i]-1>=up: continue
        for j in range(i+win[0],min(i+win[1]+1,n-1)):
            if c[j]>=c[i]*(1+up):
                if j<=busy or (bear and not c[j]<ma[j]) or (vix and not v[j]<vix) or np.isnan(sc[j]): break
                e=sc[j]; r=None
                for k in range(j+1,min(n,j+hold+1)):
                    if so[k]<=e*(1-sl) or so[k]>=e*(1+tp): r=so[k]/e-1;break
                    if sll[k]<=e*(1-sl): r=-sl;break
                    if sh[k]>=e*(1+tp): r=tp;break
                if r is None: k=min(n-1,j+hold); r=sc[k]/e-1
                busy=k; out.append((o.index[j],r-C)); break
    return pd.Series([a for _,a in out],index=pd.DatetimeIndex([d for d,_ in out]),dtype=float)
P=lambda nm,s: print(line(nm,summ(s.values,s.index) if len(s) else dict(n=0),46))
A=prep(synth()); B=prep(real())
if __name__=="__main__":
    print("=== 반등 뒤 숏, 규칙 그대로"); P("1994~2010-03 SOX 3배 합성",shorts(A)); P("2010-03~ SOXL→SOXS",shorts(B)); s=shorts(B); P("   ~2019",s[:"2019"]); P("   2020~",s["2020":]); print("   사례",[(str(d.date()),round(v*100,1)) for d,v in s.items()]); print("   합성 사례",[(str(d.date()),round(v*100,1)) for d,v in shorts(A).items()])
    print("\n=== 필터를 하나씩 빼거나 바꿈")
    for nm,k in (("필터 전부",{}),("200일선 조건 뺌",dict(bear=False)),("VIX<30 뺌",dict(vix=None)),("VIX<25로 좁힘",dict(vix=25)),("첫날 금지 뺌(1~7일)",dict(ban=False,win=(1,7))),("+8% 반등",dict(up=.08)),("+12% 반등",dict(up=.12)),("+15% 반등",dict(up=.15)),("익절·손절 없이 5일",dict(tp=9,sl=.99)),("익절·손절 없이 3일",dict(tp=9,sl=.99,hold=3)),("익절·손절 없이 1일",dict(tp=9,sl=.99,hold=1)),("손절 -10%",dict(sl=.10)),("익절 +15%",dict(tp=.15)),("익절 +20%",dict(tp=.20))):
        P(nm+" | 합성",shorts(A,**k)); P(nm+" | SOXL",shorts(B,**k))
    print("\n=== 대조: D와 무관하게 '하락장·VIX<30·3일에 +10%↑' 이면 숏 (같은 청산)")
    for nm,o in (("합성",A),("SOXL",B)):
        up3=(o.closeL/o.closeL.shift(3)-1>=.10)&(o.closeL<o.ma)&(o.v<30); out=[];busy=-1; so,sh,sl,sc=(o[k+"S"].values for k in("open","high","low","close"))
        for j in np.flatnonzero(up3.values):
            if j<=busy or j+1>=len(o) or np.isnan(sc[j]): continue
            e=sc[j];r=None
            for k in range(j+1,min(len(o),j+6)):
                if so[k]<=e*.85 or so[k]>=e*1.1: r=so[k]/e-1;break
                if sl[k]<=e*.85: r=-.15;break
                if sh[k]>=e*1.1: r=.1;break
            if r is None: k=min(len(o)-1,j+5); r=sc[k]/e-1
            busy=k; out.append((o.index[j],r-C))
        P(f"   {nm}",pd.Series([a for _,a in out],index=pd.DatetimeIndex([d for d,_ in out])))
    print("\n=== 거울 D: 급등·상단마감·200일선 아래 → 다음 날 종가까지 인버스")
    for nm,o in (("합성",A),("SOXL→SOXS",B)):
        f=o.closeS.shift(-1)/o.closeS-1
        for k in (.08,.10,.15): m=(o.r>=k)&(o.ibs>.8)&(o.closeL<o.ma)&f.notna(); P(f"   {nm} +{k*100:.0f}%↑",(f[m]-C)); 
        for l,q in (("VIX<30",o.v<30),("VIX≥30",o.v>=30)): m=(o.r>=.10)&(o.ibs>.8)&(o.closeL<o.ma)&f.notna()&q; P(f"      +10%↑ {l}",f[m]-C)
    print("\n=== 반도체 개별 종목: D 뒤 2~7일째 첫 반등 → 숏 5일(변동성 비례 문턱 D≤-2σ, 반등 +2.5σ, 익절 2.5σ/손절 3.75σ, 비용 0.2%)")
    al=[]
    for t in "NVDA AMD MU AVGO TSM ASML LRCX AMAT KLAC MRVL INTC QCOM TXN MCHP ON NXPI ADI SOXX SMH".split():
        x=load(t); x=x[x.index>="1996"]; c=x.close.values; s=x.s20.values; m=x.ma200.values; v=VIX.reindex(x.index).ffill().values; Dm=((x.r<=-2*x.s20)&(x.ibs<.2)&(x.r.shift(1)<0)).values; busy=-1; h,l,o=x.high.values,x.low.values,x.open.values
        for i in np.flatnonzero(Dm):
            u=2.5*s[i]
            if i+1<len(x) and c[i+1]/c[i]-1>=u: continue
            for j in range(i+2,min(i+8,len(x)-1)):
                if c[j]>=c[i]*(1+u):
                    if j<=busy or not(c[j]<m[j] and v[j]<30): break
                    e=c[j]; r=None
                    for k in range(j+1,min(len(x),j+6)):
                        if h[k]>=e*(1+1.5*u): r=-max(1.5*u,o[k]/e-1);break
                        if l[k]<=e*(1-u): r=max(u,1-o[k]/e);break
                    if r is None: k=min(len(x)-1,j+5); r=1-c[k]/e
                    busy=k; al.append((x.index[j],r-C,t)); break
    z=pd.DataFrame(al,columns=["d","v","t"]).set_index("d").sort_index()
    for l,q in (("~2009",z[:"2009"]),("2010~19",z["2010":"2019"]),("2020~",z["2020":]),("전체",z)): P("   종목 합산 "+l,q.v); g=q.v.groupby(level=0).mean(); P("      하루 1표",g)
