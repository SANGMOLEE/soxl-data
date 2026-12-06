# AA. BTC 사이클 바닥 → 고점: 공통 움직임, 사이클별 특징, 중간 조정(20% 이상 되밀림)의 시기·깊이 → 2026-12-04 바닥에 대입
import sys, os, numpy as np, pandas as pd
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.join(HERE,'..')
sys.path.insert(0,os.path.join(HERE,'../../solt_strategy_after_btc_bottom'))
from lib import btc, sol, cm
pd.set_option('display.width',250); pd.set_option('display.max_rows',300)
OUT=[]
def p_(*a):
    s=' '.join(str(x) for x in a); print(s); OUT.append(s)
B26=pd.Timestamp('2026-12-04')
# 바닥 = 종가 최저일 (Bitstamp·Yahoo 일봉), 고점 = 종가 최고일, 반감기
CYC=[('2011','2011-10-20','2013-11-30','2012-11-28'),
     ('2015','2015-01-14','2017-12-16','2016-07-09'),
     ('2018','2018-12-15','2021-11-08','2020-05-11'),
     ('2022','2022-11-21','2025-10-06','2024-04-20')]
px=btc.dropna(); px=px[~px.index.duplicated()]
def zigzag(s, th):
    """s: 바닥일부터의 종가. th 이상 되밀림/반등으로 꺾임 확정. 반환 [(날짜, 가격, 'T'/'P')]"""
    pts=[(s.index[0],s.iloc[0],'T')]; up=True; ext_t=s.index[0]; ext=s.iloc[0]
    for t,v in s.iloc[1:].items():
        if up:
            if v>ext: ext,ext_t=v,t
            elif v<=ext*(1-th): pts.append((ext_t,ext,'P')); up=False; ext,ext_t=v,t
        else:
            if v<ext: ext,ext_t=v,t
            elif v>=ext*(1+th): pts.append((ext_t,ext,'T')); up=True; ext,ext_t=v,t
    pts.append((ext_t,ext,'P' if up else 'T'))
    return pts
ROWS=[]; LEGS=[]; PATH={}
p_("== 1. 바닥 뒤 구간 수익 (BTC 종가)")
for nm,b,t,h in CYC:
    b,t,h=map(pd.Timestamp,(b,t,h)); s=px[b:t]; PATH[nm]=s
    r=lambda d: s.asof(b+pd.Timedelta(days=d))/s.iloc[0]
    w120=s[:b+pd.Timedelta(days=120)]
    row=dict(사이클=nm,바닥=b.date(),바닥가=round(s.iloc[0],2),고점=t.date(),고점배수=round(s.iloc[-1]/s.iloc[0],1),바닥후_고점일=(t-b).days,반감기일=(h-b).days,
             d30=r(30),d60=r(60),d90=r(90),d120=r(120),d180=r(180),d270=r(270),d365=r(365),d540=r(540),d730=r(730),
             첫120일_최고=w120.max()/s.iloc[0],첫120일_최고일=(w120.idxmax()-b).days,첫120일_바닥아래=w120.min()/s.iloc[0],
             첫120일_고점대비최대되밀림=(w120/w120.cummax()-1).min())
    ROWS.append(row)
R=pd.DataFrame(ROWS); p_(R.round(2).to_string(index=False))

p_("\n== 2. 20% 이상 꺾임으로 나눈 상승·조정 구간 (바닥 → 사이클 고점)")
for nm,b,t,h in CYC:
    b,h=pd.Timestamp(b),pd.Timestamp(h); s=PATH[nm]; z=zigzag(s,0.20)
    p_(f"  [{nm}] 바닥 {b.date()} ${s.iloc[0]:,.2f}, 반감기 {(h-b).days}일째")
    for (t0,v0,k0),(t1,v1,k1) in zip(z[:-1],z[1:]):
        kind='상승' if k0=='T' else '조정'
        LEGS.append(dict(사이클=nm,구분=kind,시작=t0.date(),끝=t1.date(),시작일=(t0-b).days,끝일=(t1-b).days,기간=(t1-t0).days,변화=v1/v0-1,
                         시작_바닥배수=v0/s.iloc[0],끝_바닥배수=v1/s.iloc[0],반감기기준=('전' if t1<h else '후')))
        p_(f"    {kind} {t0.date()}({(t0-b).days:4d}일) ${v0:>10,.2f} → {t1.date()}({(t1-b).days:4d}일) ${v1:>10,.2f}  {v1/v0-1:+6.0%}  {(t1-t0).days:4d}일  (바닥 대비 ×{v1/s.iloc[0]:.2f})")
L=pd.DataFrame(LEGS); L.to_csv(os.path.join(ROOT,'output/aa_btc_legs.csv'),index=False)

p_("\n== 3. 첫 중간 조정 (첫 상승 뒤 처음 온 20% 이상 조정)")
F=L[L.구분=='조정'].groupby('사이클').head(1)
U=L[L.구분=='상승'].groupby('사이클').head(1)
for (_,u),(_,c) in zip(U.iterrows(),F.iterrows()):
    p_(f"  {u.사이클}: 첫 상승 {u.시작일}~{u.끝일}일 {u.변화:+.0%} (×{u.끝_바닥배수:.2f}) → 첫 조정 {c.시작일}~{c.끝일}일 {c.변화:+.0%}, {c.기간}일 (조정 저점 = 바닥 ×{c.끝_바닥배수:.2f})")
p_("  2026 바닥에 대입: 첫 상승 고점 "+', '.join(f"{u.사이클} {(B26+pd.Timedelta(days=int(u.끝일))).date()}" for _,u in U.iterrows())
   +" / 첫 조정 저점 "+', '.join(f"{c.사이클} {(B26+pd.Timedelta(days=int(c.끝일))).date()}" for _,c in F.iterrows()))

p_("\n== 4. 반감기 전후 큰 조정 (25% 이상)")
for _,r in L[(L.구분=='조정')&(L.변화<=-0.25)].iterrows():
    p_(f"  {r.사이클}: {r.시작}({r.시작일}일)→{r.끝}({r.끝일}일) {r.변화:+.0%}, {r.기간}일, 반감기 {r.반감기기준}, 2026 대입 {(B26+pd.Timedelta(days=int(r.시작일))).date()} → {(B26+pd.Timedelta(days=int(r.끝일))).date()}")

# 5. SOL 2022 (BTC 바닥부터, 30% 꺾임)
p_("\n== 5. SOL 2022 사이클 (BTC 바닥 2022-11-21부터, 30% 이상 꺾임)")
s=sol.dropna()['2022-11-21':'2025-01-19']; z=zigzag(s,0.30); b=s.index[0]
for (t0,v0,k0),(t1,v1,k1) in zip(z[:-1],z[1:]):
    p_(f"    {'상승' if k0=='T' else '조정'} {t0.date()}({(t0-b).days:4d}일) ${v0:7.2f} → {t1.date()}({(t1-b).days:4d}일) ${v1:7.2f}  {v1/v0-1:+6.0%}  {(t1-t0).days}일 | 2026 대입 {(B26+pd.Timedelta(days=(t0-b).days)).date()} → {(B26+pd.Timedelta(days=(t1-b).days)).date()}")
open(os.path.join(ROOT,'output/aa_btc_cycles.txt'),'w').write('\n'.join(OUT)+'\n'); R.to_csv(os.path.join(ROOT,'output/aa_btc_cycles.csv'),index=False)
