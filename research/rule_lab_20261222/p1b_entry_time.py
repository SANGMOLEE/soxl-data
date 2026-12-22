"""1부-2: 실제 진입 시각. SOXL 60분봉(2024-01-08~2026-12-03)으로 D(15:30 판정·진입), E(10:30 진입)."""
from lab import *
B=os.environ.get("RULELAB_INTRA","/tmp/w/rsi/scripts/rsi_intraday_20261203/data/")
h=pd.read_csv(B+"SOXL_60m_ext.csv",index_col=0); h.index=pd.to_datetime(h.index,utc=True).tz_convert("America/New_York"); h=h[~h.index.duplicated()].sort_index()
R=raw("SOXL"); C=.002
tm=h.index.strftime("%H:%M"); g=h[(tm>="09:30")&(tm<"16:00")]; day=g.index.tz_localize(None).normalize()
rows=[]
for d,x in g.groupby(day):
    if d not in R.index: continue
    t=x.index.strftime("%H:%M"); i=R.index.get_loc(d)
    if i<2: continue
    pc=R.close.iloc[i-1]; ppc=R.close.iloc[i-2]
    b1530=x[t=="15:30"]; b1030=x[t=="10:30"]; pre=x[t<"15:30"]
    f=R.close.iloc[i]/x.Close.iloc[-1]         # 분할 차이 확인
    rows.append(dict(d=d,f=f,prev=pc/ppc-1,p1530=b1530.Open.iloc[0] if len(b1530) else np.nan,hi=pre.High.max(),lo=pre.Low.min(),p1030=b1030.Open.iloc[0] if len(b1030) else np.nan,
        o=R.open.iloc[i],c=R.close.iloc[i],H=R.high.iloc[i],L=R.low.iloc[i],pc=pc,no=R.open.iloc[i+1] if i+1<len(R) else np.nan,nc=R.close.iloc[i+1] if i+1<len(R) else np.nan))
q=pd.DataFrame(rows).set_index("d"); print("일수",len(q),"60분봉 종가/일봉 종가 비율 범위",q.f.min().round(3),q.f.max().round(3))
dD=(q.c/q.pc-1<=-.08)&((q.c-q.L)/(q.H-q.L)<.2)&(q.prev<0)
dR=(q.p1530/q.pc-1<=-.08)&(q.p1530<q.lo+.2*(q.hi-q.lo))&(q.prev<0)
def s(nm,v,ix): print(line(nm,summ(np.array(v),ix),52))
k=q[dD]; s("D 종가 판정·종가 진입 → 다음 종가",k.nc/k.c-1-C,k.index)
k=q[dR]; s("D 15:30 판정·15:30 진입 → 다음 종가 (실전)",k.nc/k.p1530-1-C,k.index)
s("   같은 신호, 종가 진입",k.nc/k.c-1-C,k.index); s("   같은 신호, 15:30→당일 종가 구간만",k.c/k.p1530-1,k.index)
s("   같은 신호, 다음 날 시가 매도",k.no/k.p1530-1-C,k.index); s("   같은 신호, 다음 날 시가에 사서 종가 매도",k.nc/k.no-1-C,k.index)
print("   15:30 신호인데 종가 기준 아님:",(dR&~dD).sum()," 종가 신호인데 15:30 아님:",(dD&~dR).sum())
k=q[dR&~dD]; s("   15:30에만 뜬 신호",k.nc/k.p1530-1-C,k.index)
k=q[dD&~dR]; s("   종가에만 뜬 신호(실전에서는 못 삼)",k.nc/k.c-1-C,k.index)
e=(q.prev<=-.12)&(q.o/q.pc-1<=-.03); k=q[e]
s("E 시가→종가 (근사)",k.c/k.o-1-C,k.index); s("E 10:30→종가 (실전)",k.c/k.p1030-1-C,k.index)
print((pd.DataFrame(dict(prev=k.prev,gap=k.o/k.pc-1,open_close=k.c/k.o-1,e1030=k.c/k.p1030-1))*100).round(1).to_string())
k=q[dR]; print((pd.DataFrame(dict(ret1530=k.p1530/k.pc-1,close=k.c/k.pc-1,next=k.nc/k.p1530-1,isD_close=dD[dR]*1.))*100).round(1).to_string())
