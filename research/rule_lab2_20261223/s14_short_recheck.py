"""반등 뒤 숏 재점검: 합성 인버스의 고가·저가가 맞는지, 종가 매수 대 다음 날 시가 매수, 기간별."""
from s6_rebound import *
o=synth(); print("합성 인버스 고가<시가·종가, 저가>시가·종가인 날:",int((o.highS<o[["openS","closeS"]].max(axis=1)-1e-9).sum()),int((o.lowS>o[["openS","closeS"]].min(axis=1)+1e-9).sum()),"/",len(o))
def nxt(o,up=.10,tp=.10,sl=.15,hold=5):
    c,ma,v=o.closeL.values,o.ma.values,o.v.values; so,sh,sll,sc=(o[k+"S"].values for k in("open","high","low","close")); out=[];busy=-1;n=len(o)
    for i in np.flatnonzero(o.D.values):
        if i+1<n and c[i+1]/c[i]-1>=up: continue
        for j in range(i+2,min(i+8,n-1)):
            if c[j]>=c[i]*(1+up):
                if j<=busy or not c[j]<ma[j] or not v[j]<30 or np.isnan(so[j+1]): break
                e=so[j+1]; r=None
                for k in range(j+1,min(n,j+hold+1)):
                    if k>j+1 and (so[k]<=e*(1-sl) or so[k]>=e*(1+tp)): r=so[k]/e-1;break
                    if sll[k]<=e*(1-sl): r=-sl;break
                    if sh[k]>=e*(1+tp): r=tp;break
                if r is None: k=min(n-1,j+hold); r=sc[k]/e-1
                busy=k; out.append((o.index[j],r-C)); break
    return pd.Series([a for _,a in out],index=pd.DatetimeIndex([d for d,_ in out]),dtype=float)
for nm,o in (("합성 1994~2010",A),("SOXL",B)):
    for l,s in (("종가 매수",shorts(o)),("다음 시가 매수",nxt(o)),("종가 매수 익절+20%",shorts(o,tp=.20)),("다음 시가 매수 익절+20%",nxt(o,tp=.20))):
        P(f"{nm} {l}",s)
        for a,b in ((("1994","1999"),("2000","2010-03-10")) if nm!="SOXL" else (("2010","2019"),("2020","2026"))): P(f"     {a}~{b}",s[a:b])
