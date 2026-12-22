"""FTLT(200일선·RSI10 전환) 뜯어보기: 해별, 하루 늦게 실행, 부품별, 반도체판."""
from lab2 import *
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): from s3_strategies import *
def run(pk,rr,lag=1,c=.002): hp=pk.shift(lag); return pd.Series([rr.at[d,p] if isinstance(p,str) and p!="CASH" else 0. for d,p in hp.items()],index=pk.index)-c*(hp!=hp.shift(1)).astype(float)
base=run(pk,rr); H=rr.TQQQ
print("해별 FTLT / TQQQ 보유:",{y:(round(((1+g).prod()-1)*100),round(((1+H[g.index]).prod()-1)*100)) for y,g in base.iloc[2:].groupby(base.iloc[2:].index.year)})
show("하루 늦게(다음 날 종가에 갈아탐)",run(pk,rr,2).iloc[3:],H.iloc[3:],S)
leg=pd.Series("상승장 TQQQ",index=ix); up=cl.SPY>ma2
def part(d):
    if up[d]: return "과열 UVXY" if pk[d]=="UVXY" else "상승장 TQQQ"
    return {"TECL":"하락장 RSI<31 TECL","UPRO":"하락장 SPY RSI<30 UPRO","SQQQ":"하락장 20일선 아래 SQQQ","TLT":"하락장 20일선 아래 TLT"}.get(pk[d],"하락장 20일선 위 TQQQ")
leg=pd.Series([part(d) for d in ix],index=ix)
for nm,g in base.groupby(leg.shift(1)):
    for l,z in (("~2022-06",g[:"2022-06"]),("2022-07~",g["2022-07":])): 
        if len(z): print(line(f"  {nm} {l}",summ(z.values,z.index),40))
print("\n과열 구간에서 UVXY 대신 현금/그냥 보유:")
for nm,alt in (("현금","CASH"),("TQQQ","TQQQ")): show(f"  과열 때 {nm}",run(pk.where(pk!="UVXY",alt),rr).iloc[2:],H.iloc[2:],S)
print("\n하락장에서 전부 현금:"); show("  하락장 현금, 과열 UVXY",run(pk.where(up,"CASH"),rr).iloc[2:],H.iloc[2:],S)
Z=load("SOXL"); rr["SOXL"]=Z.close.reindex(ix).pct_change(); rr["SOXS"]=load("SOXS").close.reindex(ix).pct_change(); rs=rsi(Z.close).reindex(ix); so=load("SOXX").close; som=so.rolling(200).mean().reindex(ix); z20=Z.close.rolling(20).mean().reindex(ix); so=so.reindex(ix)
p2=pd.Series(["UVXY" if (u and r>79) else "SOXL" if u else "SOXL" if r<31 else "SOXS" if a else "SOXL" for u,r,a in zip(so>som,rs,Z.close.reindex(ix)<z20)],index=ix)
print("\n반도체판(SOXX 200일선, SOXL RSI10):"); show("  SOXL/SOXS/UVXY",run(p2,rr).iloc[2:],rr.SOXL.iloc[2:],S); show("  SOXL/현금만",run(p2.where(p2=="SOXL","CASH"),rr).iloc[2:],rr.SOXL.iloc[2:],S)
