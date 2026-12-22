"""R6~R9, R14, R15: 단면(꼴찌·모멘텀)과 시장 전체 신호."""
from lab2 import *
import lab2
CL=pd.DataFrame({t:px(t).close for t in BIG}).loc["2004-01-01":]; spy=px("SPY"); idx=spy.loc["2005-01-01":].index; CL=CL.reindex(spy.index).loc["2004-01-01":]
VIX=raw("^VIX").close.reindex(spy.index).ffill()
# R6 주간 꼴찌 10종
wk=pd.Series(idx,index=idx).groupby([idx.isocalendar().year.values,idx.isocalendar().week.values]).max().values; wk=pd.DatetimeIndex(wk)
W=CL.reindex(wk); f=W.shift(-1)/W-1; b=W.pct_change(fill_method=None)
rows=[(d,f.loc[d][b.loc[d].nsmallest(10).index].mean()-C,f.loc[d].mean()) for d in wk[1:-1]]; w=pd.DataFrame(rows,columns=["d","net","ew"]).set_index("d"); w["ex"]=w.net+C-w.ew; w["n"]=10
judge("R6","주간 꼴찌 10종 매수, 다음 주까지",w); judge("R6","주간 꼴찌 10종 매수, VIX≥25인 주만",w[VIX.reindex(w.index)>=25])
# R7 모멘텀
me=pd.DatetimeIndex(pd.Series(idx,index=idx).groupby([idx.year,idx.month]).max().values); M=CL.reindex(me); f=M.shift(-1)/M-1; mo=M.shift(1)/M.shift(12)-1; rows=[]; prev=set()
for d in me[12:-1]:
    top=mo.loc[d].nlargest(10).index; to=len(set(top)-prev)/10; prev=set(top); rows.append((d,f.loc[d][top].mean()-C*to,f.loc[d].mean()))
w=pd.DataFrame(rows,columns=["d","net","ew"]).set_index("d"); w["ex"]=w.net-w.ew; w["n"]=10
judge("R7","12-1개월 상위 10종 월 교체",w); up=(spy.close>spy.ma200).reindex(w.index); v=w.copy(); v.loc[~up,["net"]]=0; v["ex"]=v.net-v.ew; judge("R7","12-1개월 상위 10종, SPY 200일선 위에서만",v)
for nm,z in (("상위10",w.net),("상위10+200일선",v.net),("BIG 동일비중",w.ew)):
    for l,q in (("~2019",z[z.index<CUT]),("2020~",z[z.index>=CUT])): e=(1+q).cumprod(); print(f"     {nm} {l}: 연 {(e.iloc[-1]**(12/len(e))-1)*100:+.1f}% 낙폭 {(e/e.cummax()-1).min()*100:.0f}% 샤프 {q.mean()/q.std()*12**.5:.2f}")
# R8 VIX
vr=VIX.pct_change(); X1=["SPY","QQQ","SOXX"]; X3=["UPRO","TQQQ","SOXL"]
for h in (1,5,10): d,a=panel(X1,lambda x:(vr>=.25).reindex(x.index,fill_value=False),lambda x:fwd(x,h)); judge("R8",f"VIX 하루 +25%↑ → 지수 {h}일",d,a,15)
for h in (5,10): d,a=panel(X1,lambda x:((vr<=-.15)&(VIX.shift(1)>=25)).reindex(x.index,fill_value=False),lambda x:fwd(x,h)); judge("R8",f"VIX 25↑에서 하루 -15%↓ → 지수 {h}일",d,a,15)
# R14 시장 폭
br=(CL>CL.rolling(20).mean()).sum(axis=1)/CL.notna().sum(axis=1); low=br<=.15; first=low&~low.shift(1,fill_value=False).rolling(5).max().astype(bool)
for h in (5,10,20): d,a=panel(X1,lambda x:first.reindex(x.index,fill_value=False),lambda x:fwd(x,h)); judge("R14",f"20일선 위 종목 15%↓ 첫날 → 지수 {h}일",d,a,15)
th=(br>=.65)&(br.rolling(10).min()<=.25); th=th&~th.shift(1,fill_value=False).rolling(20).max().astype(bool)
for h in (20,60): d,a=panel(X1,lambda x:th.reindex(x.index,fill_value=False),lambda x:fwd(x,h)); judge("R14",f"10일 안에 25%↓→65%↑ 급반전 → 지수 {h}일",d,a,15)
# R15 신용
hy=load("HYG"); hu=(hy.close>hy.close.rolling(20).mean()).reindex(spy.index); cr=hu&~hu.shift(1,fill_value=True).astype(bool)&(VIX>=25)
for h in (10,20): d,a=panel(X1,lambda x:cr.reindex(x.index,fill_value=False).astype(bool),lambda x:fwd(x,h)); judge("R15",f"VIX 25↑에서 HYG 20일선 복귀 → 지수 {h}일",d,a,15)
# R9 달력 (긴 역사)
lab2.BEG=pd.Timestamp("1950-01-01")
def events(ix):
    """이름 → [(매수 종가일, 매도 종가일)]"""
    ix=pd.DatetimeIndex(ix); E={k:[] for k in("만기 주","만기 다음 주","산타(연말 5일+연초 2일)","휴장 전날","분기 말 3일","11~4월")}; P=lambda d:ix.searchsorted(d,side="right")-1
    for y in range(ix[0].year,ix[-1].year+1):
        for m in range(1,13):
            f1=pd.Timestamp(y,m,1); fr=f1+pd.Timedelta(days=(4-f1.weekday())%7+14)
            if fr-pd.Timedelta(days=8)<ix[0] or fr+pd.Timedelta(days=8)>ix[-1]: continue
            E["만기 주"].append((P(fr-pd.Timedelta(days=7)),P(fr))); E["만기 다음 주"].append((P(fr),P(fr+pd.Timedelta(days=7))))
            if m in(3,6,9,12): e=P(f1+pd.offsets.MonthEnd(0)); E["분기 말 3일"].append((e-3,e))
        e=P(pd.Timestamp(y,12,31)); 
        if e+2<len(ix) and ix[e].year==y and e>10: E["산타(연말 5일+연초 2일)"].append((e-5,e+2))
        a,b=P(pd.Timestamp(y,10,31)),P(pd.Timestamp(y+1,4,30))
        if a>0 and pd.Timestamp(y+1,4,30)<ix[-1]: E["11~4월"].append((a,b))
    g=np.diff(ix.values).astype("timedelta64[D]").astype(int); wd=ix.weekday.values
    for i in range(1,len(ix)-1):
        exp=3 if wd[i]==4 else 1
        if exp<g[i]<=5 and ix[i].year>=1953: E["휴장 전날"].append((i-1,i))
    return E
R={}
for t in ("^GSPC","^SOX","SOXL"):
    x=load(t); c=x.close; c=c[c.index>=("1950" if t=="^GSPC" else "1994")]; ev=events(c.index); v=c.values
    for k,L in ev.items():
        h=int(np.median([b-a for a,b in L])); base=pd.Series(v[h:]/v[:-h]-1,index=c.index[:-h]); p=base.index>=CUT; mu={False:base[~p].mean(),True:base[p].mean()}
        d=pd.DataFrame([(c.index[a],v[b]/v[a]-1-C) for a,b in L],columns=["d","net"]).set_index("d"); d["ex"]=d.net+C-np.where(d.index>=CUT,mu[True],mu[False]); d["n"]=1
        if t=="^GSPC": judge("R9",f"{k} (S&P500)",d,None,15)
        R[(t,k)]=d
final()
print("\n달력 규칙 전체 성적(참고)")
for (t,k),d in R.items():
    for l,z in (("~2019",d[d.index<CUT]),("2020~",d[d.index>=CUT])): print(line(f"{t} {k} {l}",summ(z.net.values),44),f"초과 {z.ex.mean()*100:+.2f}%")
