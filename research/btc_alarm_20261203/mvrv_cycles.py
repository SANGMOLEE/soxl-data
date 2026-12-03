# BTC 사이클별 MVRV(가격 ÷ 실현가격): 고점·바닥·지금 (코인메트릭스 일별 종가 기준)
import sys, pandas as pd, numpy as np
D=sys.argv[1]; now=float(sys.argv[2])
a=pd.read_csv(D+'/onchain.csv',parse_dates=['date']).set_index('date')[['price','realized_price']]
b=pd.read_csv(D+'/cm.csv',parse_dates=['date']).set_index('date')[['price','realized_price']]
x=pd.concat([a[a.index<b.index[0]],b]).sort_index(); x['mvrv']=x.price/x.realized_price
CYC=[('2011',('2011-01-01','2011-06-30'),('2011-07-01','2012-06-30')),
     ('2013~15',('2013-01-01','2014-01-31'),('2014-02-01','2015-12-31')),
     ('2017~18',('2017-01-01','2018-01-31'),('2018-02-01','2019-03-31')),
     ('2020 코로나',('2019-04-01','2020-02-29'),('2020-03-01','2020-04-30')),
     ('2021~22',('2020-10-01','2022-01-31'),('2022-02-01','2023-01-31')),
     ('이번',('2023-01-01','2026-12-31'),None)]
out=["사이클 | 최고 MVRV (날짜, 가격) | 가격 고점 날 MVRV | 바닥 (날짜, 가격, 실현가격, MVRV)"]
for nm,(p0,p1),bw in CYC:
    s=x[p0:p1]; tmax=s.mvrv.idxmax(); tp=s.price.idxmax()
    line=f"{nm:9s} | {s.mvrv.max():.2f} ({tmax.date()}, ${s.price[tmax]:,.0f}) | {s.mvrv[tp]:.2f} ({tp.date()}, ${s.price[tp]:,.0f})"
    if bw:
        t=x[bw[0]:bw[1]]; tb=t.price.idxmin(); line+=f" | {tb.date()} ${t.price[tb]:,.0f}, 실현 ${t.realized_price[tb]:,.0f}, MVRV {t.mvrv[tb]:.2f} (구간 최저 MVRV {t.mvrv.min():.2f})"
    out.append(line)
y=x['2025-06-01':]; out.append(f"\n이번 사이클 고점 뒤 주요 저점 (종가): "+", ".join(f"{t.date()} ${y.price[t]:,.0f} → {y.mvrv[t]:.2f}" for t in (y.price['2026-01-15':'2026-03-01'].idxmin(),y.price['2026-06-01':'2026-07-31'].idxmin(),y.price['2026-11-15':].idxmin())))
out.append(f"마지막 자료 {x.index[-1].date()}: 가격 ${x.price.iloc[-1]:,.0f}, 실현가격 ${x.realized_price.iloc[-1]:,.0f}, MVRV {x.mvrv.iloc[-1]:.2f}")
for rp in (52600,53000):
    out.append(f"지금 ${now:,.0f} ÷ 실현가격 ${rp:,} = {now/rp:.3f}")
rp=52800
out.append("\n역대 바닥 MVRV를 지금 실현가격(약 $52,800)에 대면: "+", ".join(f"{v:.2f}배 ${rp*v:,.0f}" for v in (1.0,0.90,0.76,0.68,0.67,0.49)))
open('mvrv_cycles.txt','w').write('\n'.join(out)+'\n'); print('\n'.join(out))
