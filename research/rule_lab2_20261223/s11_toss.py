"""C5(데이장), M(15분봉 RSI), R17 데이장 새 규칙. 자료: 토스 차트에서 받은 SOXL·SOXS 5분봉, SOXL 15분봉(시각은 봉 시작). 분할 어긋난 구간은 배수로 맞춤."""
from lab2 import *
import glob,sys
T=os.environ.get("TOSS","/tmp/w/toss/")
def rd(f):
    d=pd.read_csv(T+f).drop_duplicates("time").sort_values("time").reset_index(drop=True); r=(d.close/d.close.shift())
    for i in d.index[(r>3)|(r<1/3)]:                              # 분할 어긋난 곳: 앞쪽 전체를 뒤쪽 배수로 맞춤
        k=round(r[i]) if r[i]>1 else 1/round(1/r[i]); d.loc[:i-1,["open","high","low","close"]]*=k; print(f,"분할 맞춤",pd.to_datetime(d.time[i],unit="s",utc=True).tz_convert("Asia/Seoul"),k)
    d["k"]=pd.to_datetime(d.time,unit="s",utc=True).dt.tz_convert("Asia/Seoul"); d["et"]=d.k.dt.tz_convert("America/New_York"); d["day"]=d.k.dt.normalize().dt.tz_localize(None); d["hm"]=d.k.dt.hour*100+d.k.dt.minute; return d
def adx(d,n=14):
    h,l,c=d.high,d.low,d.close; up=h.diff();dn=-l.diff(); pdm=up.where((up>dn)&(up>0),0.);ndm=dn.where((dn>up)&(dn>0),0.); tr=pd.concat([h-l,(h-c.shift()).abs(),(l-c.shift()).abs()],axis=1).max(axis=1); a=lambda s:s.ewm(alpha=1/n,adjust=False).mean(); at=a(tr); p=100*a(pdm)/at;q=100*a(ndm)/at; return a(100*(p-q).abs()/(p+q))
def rsi(c,n=14): z=c.diff(); a=lambda s:s.ewm(alpha=1/n,adjust=False).mean(); return 100-100/(1+a(z.clip(lower=0))/a(-z.clip(upper=0)))
def show(nm,L,w=40):
    s=pd.Series([v for _,v in L],index=pd.DatetimeIndex([d for d,_ in L]),dtype=float) if L else pd.Series(dtype=float,index=pd.DatetimeIndex([]))
    print(line(nm,summ(s.values,s.index) if len(s) else dict(n=0),w)); return s
def c5(L,S,once=False,mode="prev",cost=C):
    A=adx(L).values; L=L.assign(adx=A); m=(L.et.dt.hour>=20)|(L.et.dt.hour<4); ses=(L.et+pd.Timedelta(hours=4)).dt.normalize().dt.tz_localize(None); G=L[m].groupby(ses[m]); s=S.set_index("time"); rg=G.apply(lambda g:g.high.max()/g.low.min()-1); rng=rg.rolling(10).mean().shift(1); lo=[];sh=[]
    for d,g in G:
        if len(g)<60: continue
        o0=g.open.iloc[0]; T_=g.time.values; c=g.close.values;o=g.open.values;h=g.high.values;l=g.low.values;a=g.adx.values; pc=np.r_[np.nan,c[:-1]]; r=c/(pc if mode=="prev" else o)-1; end=np.flatnonzero((g.et.dt.hour==3)&(g.et.dt.minute>=55)); end=end[0] if len(end) else len(g)-1
        i=1
        while i<end-1:                                              # 롱
            if r[i]<=-.015 and c[i]<=o0*.98:
                e=o[i+1]; tp=e*(1.05 if a[i]>25 else 1.03); x=None
                for j in range(i+1,end):
                    if h[j]>=tp: x=(max(o[j],tp) if j>i+1 else tp,j);break
                if x is None: x=(o[end],end)
                lo.append((g.et.iloc[i].tz_localize(None),x[0]/e-1-cost)); i=x[1]+1
                if once: break
            else: i+=1
        if not rng.get(d,0)>=.05: continue
        q=s.reindex(T_); so,sH,sL=q.open.values,q.high.values,q.low.values; i=1
        while i<end-1:                                              # 숏
            if r[i]>=.01 and c[i]>=o0*1.02 and so[i+1]==so[i+1]:
                e=so[i+1]; x=None
                for j in range(i+1,end):
                    if sL[j]<=e*.96: x=(min(so[j],e*.96),j);break
                    if sH[j]>=e*1.04: x=(max(so[j],e*1.04) if j>i+1 else e*1.04,j);break
                if x is None: x=(so[end],end)
                if x[0]==x[0]: sh.append((g.et.iloc[i].tz_localize(None),x[0]/e-1-cost))
                i=x[1]+1
                if once: break
            else: i+=1
    return lo,sh
SPL=(("2026-03 이전(안 쓴 구간)","2000","2026-03-01"),("2026-03~11/19(만들 때 본 구간)","2026-03-01","2026-11-19"),("11/20~(처음 보는 구간)","2026-11-19 20:00","2027"))
if __name__=="__main__":
    L=rd("SOXL_5m.csv"); S=rd("SOXS_5m.csv"); print("SOXL",L.k.iloc[0],L.k.iloc[-1],len(L),"| SOXS",S.k.iloc[0],S.k.iloc[-1],len(S))
    for nm,kw in (("기본",{}),("하루 1회만",dict(once=True)),("봉 시가 대비",dict(mode="bar")),("비용 0.6%",dict(cost=.006))):
        lo,sh=c5(L,S,**kw); print(f"\n=== C5 {nm}")
        for t,z in (("롱",lo),("숏",sh)):
            for l,a,b in SPL: show(f"  {t} {l}",[(d,v) for d,v in z if pd.Timestamp(a)<=d<pd.Timestamp(b)])
        if nm=="기본": print("   11/20~ 사례 롱",[(str(d)[5:16],round(v*100,1)) for d,v in lo if d>=pd.Timestamp("2026-11-19 20:00")],"숏",[(str(d)[5:16],round(v*100,1)) for d,v in sh if d>=pd.Timestamp("2026-11-19 20:00")])
    print("\n=== C5 대조: 데이장 아무 5분봉에서나 사서 같은 청산(무작위 평균)"); 
    rng_=np.random.default_rng(0); m=((L.et.dt.hour>=20)|(L.et.dt.hour<3)); I=rng_.choice(np.flatnonzero(m.values[:-200]),4000); O=L.open.values;H=L.high.values;hr=(L.et.dt.hour*100+L.et.dt.minute).values; v=[]
    for i in I:
        e=O[i+1];x=None
        for j in range(i+1,min(i+110,len(L))):
            if hr[j]==355: x=O[j]/e-1;break
            if H[j]>=e*1.03: x=.03;break
        if x is not None: v.append(x-C)
    print(line("  무작위 롱 +3%",summ(v),24))
    print("\n=== M: 10일 평균 일중폭 10%↑ & 15분봉 RSI14 25 하향 돌파 첫 마감 → +1.3%/-5%/장마감")
    m15=rd("SOXL_15m.csv"); R=raw("SOXL"); rg=((R.high-R.low)/R.close.shift(1)).rolling(10).mean().shift(1); m15["ed"]=m15.et.dt.normalize().dt.tz_localize(None); m15["eh"]=m15.et.dt.hour*100+m15.et.dt.minute; f5=L.assign(ed=L.et.dt.normalize().dt.tz_localize(None),eh=L.et.dt.hour*100+L.et.dt.minute)
    for nm,b in (("RSI 24시간 봉",m15),("RSI 정규장 봉만",m15[(m15.eh>=930)&(m15.eh<1600)])):
        q=rsi(b.close); sig=(q<25)&(q.shift(1)>=25)&(b.eh>=930)&(b.eh<1545); out={k:[] for k in((.013,.05),(.013,.99),(.03,.05),(.05,.05),(.10,.05))}; nt=[]
        for d,z in b[sig].groupby("ed"):
            if not rg.get(d,0)>=.10: continue
            t=z.time.iloc[0]+900; f=f5[(f5.time>=t)&(f5.ed==d)&(f5.eh<1600)]
            if not len(f): f=m15[(m15.time>=t)&(m15.ed==d)&(m15.eh<1600)]
            if not len(f): continue
            e=f.open.iloc[0]
            for (tp,sl),o in out.items():
                r=None
                for a_,h_,l_ in f[["open","high","low"]].values:
                    if l_<=e*(1-sl): r=min(a_,e*(1-sl))/e-1;break
                    if h_>=e*(1+tp): r=tp;break
                o.append((d,(f.close.iloc[-1]/e-1 if r is None else r)-C))
        for (tp,sl),o in out.items(): s=show(f"  {nm} +{tp*100:.1f}%/-{sl*100:.0f}%",o); 
        s=pd.Series(dict(out[(.013,.05)])); print("     해별(원 규칙)",{y:(len(g),f"{(g>0).mean()*100:.0f}%",round(g.mean()*100,2)) for y,g in s.groupby(s.index.year)}," 11/20~",[round(x*100,1) for x in s["2026-11-20":]])
    print("\n=== R17 데이장 되돌림: 뉴욕 03:55 값이 전일 정규장 종가 대비 ±5%↑ → 정규장 시가(09:30)까지")
    f5=f5.set_index("time"); P=f5[f5.eh==355].set_index("ed").open; OP=f5[f5.eh==930].set_index("ed").open; PM=f5[f5.eh==400].set_index("ed").open; ix=P.index.intersection(OP.index); pc=R.close.shift(1).reindex(ix); g=P[ix]/pc-1; z=OP[ix]/P[ix]-1
    adj=(g.abs()<.6)
    for nm,m,sg in (("≤-5% → 롱",g<=-.05,1),("≥+5% → 숏(-1배로 셈)",g>=.05,-1),("≤-3% → 롱",g<=-.03,1),("≥+3% → 숏",g>=.03,-1)):
        q=(sg*z-C)[m&adj]
        for l,a,b in (("~2026-08","2000","2026-08-31"),("2026-09~","2026-09-01","2027")): show(f"  {nm} {l}",list(q[a:b].items()))
