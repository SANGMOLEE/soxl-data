"""사후: 투매 폭 신호. 미국 대형주 283종 중 D(-8%↓·하위20%·전일 하락)가 한꺼번에 난 비율이 3.5% 이상인 날 지수·3배 ETF·대형주 매수."""
from lab2 import *
from s7_newstocks import NEW,sig
A=BIG+HOT+NEW; S=pd.DataFrame({t:(sig(px(t))&px(t).ok) for t in A}).fillna(False).astype(bool); N=pd.DataFrame({t:px(t).close.notna() for t in A}).fillna(False); spy=load("SPY").index; fr=(S.sum(axis=1)/N.sum(axis=1)).reindex(spy)
if __name__=="__main__":
    for th in (.02,.035,.07):
        m=fr>=th; f=m&~m.shift(1,fill_value=False).rolling(5).max().astype(bool); print(f"\n### 비율 {th*100:.1f}%↑: {m['2005':].sum()}일, 5일 안 중복 뺀 첫날 {f['2005':].sum()}일")
        for t in ("SPY","QQQ","SOXX","UPRO","TQQQ","SOXL","KORU"):
            x=px(t); 
            for h in (1,5,20):
                r=fwd(x,h)-C; e=excess(x,fwd(x,h)); q=m.reindex(x.index,fill_value=False)&r.notna()&(x.index>="2005"); 
                if h==5 or th==.035: print(line(f"{t} {h}일",summ(r[q].values,x.index[q]),14),f"| 초과 t {cl_t(e[q].values,x.index[q]):+.1f} | ~2019 {r[q][:'2019'].mean()*100:+.2f}%({len(r[q][:'2019'])}) 2020~ {r[q]['2020':].mean()*100:+.2f}%({len(r[q]['2020':])})")
