"""2부: 새 규칙 탐색. 개발 ~2019-12-31 만 출력한다. 확인 구간은 p2_holdout.py."""
from lab import *
import itertools,sys
C=.002; DEV=pd.Timestamp("2019-12-31"); VIX=raw("^VIX").close; V3=raw("^VIX3M").close
def nxt(x,c): return c.shift(-1)
def rules():
    G={}
    def add(fam,name,sig,ret): G[(fam,name)]=(sig,ret)
    for k in (1,1.5,2):
        for pv in ("무관","하락"):
            for h in (1,2,3,5): add("N1",f"당일≤-{k}σ 위치<.2 전일{pv} {h}일",lambda x,k=k,pv=pv:(x.r<=-k*x.s20)&(x.ibs<.2)&((x.r.shift(1)<0)|(pv=="무관")),lambda x,h=h:fwd(x,h))
    for z in (.1,.2):
        for m in ("위","아래","무관"):
            add("N2",f"IBS<{z} 200일선{m} 1일",lambda x,z=z,m=m:(x.ibs<z)&((x.close>x.ma200) if m=="위" else (x.close<x.ma200) if m=="아래" else True),lambda x:fwd(x,1))
    def exit5(x):
        c=x.close.values;a=(x.close>x.ma5).values;n=len(c);o=np.full(n,np.nan)
        for i in range(n-1):
            j=i+1
            while j<min(n-1,i+10) and not a[j]: j+=1
            if j-i==10 or a[j]: o[i]=c[j]/c[i]-1
        return pd.Series(o,x.index)
    for z in (5,10):
        for m in ("위","무관"): add("N3",f"RSI2<{z} 200일선{m} 5일선 청산",lambda x,z=z,m=m:(x.rsi2<z)&(x.rsi2.shift(1)>=z)&((x.close>x.ma200)|(m=="무관")),exit5)
    vx=lambda x:VIX.reindex(x.index).ffill()
    for nm,s in (("무조건",lambda x:x.close>0),("전일(당일)하락",lambda x:x.r<0),("위치<.2",lambda x:x.ibs<.2),("VIX≥25",lambda x:vx(x)>=25)):
        add("N4",f"밤 보유 {nm}",s,overnight); add("N4",f"낮 보유 {nm}",s,next_oc)
    for k in (.5,1,1.5):
        for pv in ("무관","전일≤-1.5σ"):
            P=lambda x,pv=pv:(x.r.shift(1)<=-1.5*x.s20.shift(1))|(pv=="무관")
            add("N5",f"갭≤-{k}σ {pv} 시가→종가",lambda x,k=k,P=P:(x.gap<=-k*x.s20)&P(x),lambda x:x.oc)
            add("N5",f"갭≥+{k}σ {pv} 시가→종가",lambda x,k=k,P=P:(x.gap>=k*x.s20)&P(x),lambda x:x.oc)
    def don(x,a,b):
        c=x.close.values;hi=x.close.shift(1).rolling(a).max().values;lo=x.close.shift(1).rolling(b).min().values;n=len(c);o=np.full(n,np.nan);i=a
        while i<n-1:
            if c[i]>hi[i]:
                j=i+1
                while j<n-1 and c[j]>=lo[j]: j+=1
                o[i]=c[j]/c[i]-1; i=j
            else: i+=1
        return pd.Series(o,x.index)
    for a,b in ((20,10),(55,20)): add("N7",f"{a}일 신고가 매수·{b}일 최저 매도",lambda x:x.close>0,lambda x,a=a,b=b:don(x,a,b))
    for K in (.5,.7):
        def vb(x,K=K):
            tr=x.open+K*(x.high-x.low).shift(1); return (x.close/tr-1).where(x.high>=tr)
        add("N8",f"변동성 돌파 K={K} 당일 종가",lambda x:x.close>0,vb)
        add("N8",f"변동성 돌파 K={K} 200일선 위",lambda x:x.close.shift(1)>x.ma200.shift(1),vb)
    def tom(x):
        m=x.index.to_period("M"); last=pd.Series(m!=np.append(m[1:],[None]),x.index); last.iloc[-1]=False; return last
    add("N9","월말 종가→월초 3일째 종가",tom,lambda x:fwd(x,3)); add("N9","월말 전날 종가→월초 3일",lambda x:tom(x).shift(-1,fill_value=False),lambda x:fwd(x,4))
    for w,n in enumerate("월화수목금"): add("N9",f"{n}요일 하루(전일 종가→종가)",lambda x,w=w:pd.Series(x.index.dayofweek==w,x.index).shift(-1,fill_value=False),lambda x:fwd(x,1))
    q=(VIX/V3).dropna(); sg=(q<1)&(q.shift(1)>=1)
    for h in (5,10,20): add("N10",f"VIX/VIX3M 1 아래로 복귀 {h}일",lambda x:sg.reindex(x.index,fill_value=False),lambda x,h=h:fwd(x,h))
    return G
def run(key,sr,ts,a=None,b=None,c=C):
    v=[];d=[];per={}
    for t in ts:
        x=load(t); r=sr[1](x); s=sr[0](x)&r.notna()&x.ok&x.s20.notna()
        if a is not None: s&=x.index>=a
        if b is not None: s&=x.index<=b
        z=r[s]-c; v+=list(z); d+=list(x.index[s]); per[t]=(int(s.sum()),z.mean())
    return np.array(v),pd.DatetimeIndex(d),per
if __name__=="__main__":
    G=rules(); print("시험 조합 수",len(G)); rows=[]
    for k,sr in G.items():
        v,d,p=run(k,sr,CORE,None,DEV)
        if len(v)==0: continue
        o=summ(v,d); vs,ds,_=run(k,sr,["SOXL"],None,DEV); vk,dk,_=run(k,sr,["KORU"],None,DEV)
        rows.append(dict(fam=k[0],rule=k[1],**{a:o[a] for a in ("n","win","med","mean","worst","t")},pos=sum(1 for n,m in p.values() if n>=3 and m>0),of=sum(1 for n,m in p.values() if n>=3),soxl=vs.mean() if len(vs) else np.nan,koru=vk.mean() if len(vk) else np.nan))
    T=pd.DataFrame(rows); T.to_csv("scan_dev.csv",index=False)
    for c in ("win","med","mean","worst","soxl","koru"): T[c]=(T[c]*100).round(2)
    T["t"]=T.t.round(1); print(T.sort_values("t",ascending=False).to_string(index=False))
