# -*- coding: utf-8 -*-
"""BTC 이번 사이클 예상 최저가 — 앞선 연구의 잣대를 오늘 자료로 다시 계산해 하나로 겹친다.
입력: data/daily.csv, data/onchain.csv (build_data.py 가 만든다)
출력: output/est_low.txt, output/est_low.json
"""
import os, json, math
import numpy as np, pandas as pd

S = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(S, "output"); os.makedirs(OUT, exist_ok=True)
d = pd.read_csv(os.path.join(S, "data", "daily.csv"), parse_dates=["date"]).set_index("date")
oc = pd.read_csv(os.path.join(S, "data", "onchain.csv"), parse_dates=["date"]).set_index("date")
rp = oc["realized_price"]
L = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); L.append(s)

# ───────── 1. 지금
now = d.index[-1]; last = d.close.iloc[-1]; today_low = d.low.iloc[-1]
RP = float(rp.iloc[-1]); RP_date = rp.index[-1]
ath_close = d.close.max(); ath_close_d = d.close.idxmax(); ath_hi = d.high.max(); ath_hi_d = d.high.idxmax()
cyc_low = d.low[ath_hi_d:].min(); cyc_low_d = d.low[ath_hi_d:].idxmin()
ma200 = d.close.rolling(200).mean().iloc[-1]; ma200w = d.close.rolling(1400).mean().iloc[-1]
ret = d.close.pct_change(); sig60 = ret.rolling(60).std().shift(1)
P("== 1. 지금 (", now.date(), "봉은 진행 중)")
P(f"  현재가 {last:,.0f} · 오늘 저가 {today_low:,.0f} · 고점 이후 최저 {cyc_low:,.0f} ({cyc_low_d.date()})")
P(f"  사상 최고가: 종가 {ath_close:,.0f} ({ath_close_d.date()}), 장중 {ath_hi:,.0f} ({ath_hi_d.date()}) → 고점 후 {(now-ath_hi_d).days}일, 장중 낙폭 {cyc_low/ath_hi-1:+.1%}")
P(f"  실현가격 {RP:,.0f} ({RP_date.date()}) → 현재가/실현가 {last/RP:.3f}, 오늘 저가/실현가 {today_low/RP:.3f}")
P(f"  실현가격 변화: 14일 {RP/rp.iloc[-15]-1:+.2%}, 30일 {RP/rp.iloc[-31]-1:+.2%}")
P(f"  200일선 {ma200:,.0f} ({last/ma200-1:+.1%}) · 200주선(1400일) {ma200w:,.0f} ({last/ma200w-1:+.1%})")
P(f"  직전 60일 하루 변동성 {sig60.iloc[-1]:.2%} → 오늘 {ret.iloc[-1]:+.1%} = {ret.iloc[-1]/sig60.iloc[-1]:.1f}σ · 5σ 음봉이 되는 종가 ≤ {d.close.iloc[-2]*(1-5*sig60.iloc[-1]):,.0f}")

# ───────── 2. 역대 사이클 바닥
CYC = {"2015": "2015-01-14", "2018": "2018-12-15", "2020": "2020-03-13", "2022": "2022-11-21"}
P("\n== 2. 역대 사이클 바닥 (장중 저점, 이 자료로 재계산)")
rows = []
for k, t in CYC.items():
    t = pd.Timestamp(t); w = d[t - pd.Timedelta(days=3): t + pd.Timedelta(days=3)]
    lo = w.low.min(); lod = w.low.idxmin(); r_ = rp.asof(lod)
    pk = d.high[:lod].max(); pkd = d.high[:lod].idxmax()
    m2 = d.close.rolling(200).mean().asof(lod); mw = d.close.rolling(1400).mean().asof(lod)
    rows.append(dict(cy=k, date=lod.date(), low=lo, rp=r_, ratio=lo / r_, dd=lo / pk - 1, days=(lod - pkd).days,
                     vs200=lo / m2 - 1 if m2 == m2 else np.nan, vs200w=lo / mw - 1 if mw == mw else np.nan))
T = pd.DataFrame(rows)
for r in T.itertuples():
    P(f"  {r.cy}: {r.date} 저점 {r.low:,.0f} · 실현가 {r.rp:,.0f} · 비율 {r.ratio:.3f} · 고점대비 {r.dd:+.1%} · 고점 후 {r.days}일 · 200일선 {r.vs200:+.0%} · 200주선 {r.vs200w:+.0%}")
P("  2011: 2011-11-18 저점 2.01 · 실현가 4.97 · 비율 0.404 (마운트곡스, 앞선 연구 값 인용)")

# ───────── 3. 잣대 A: 실현가격 비율 추세
P("\n== 3. 잣대 A — 바닥의 실현가격 비율(장중 저점 ÷ 실현가격) 추세")
ser = [(0, 2011.88, 0.404)] + [(i + 1, pd.Timestamp(r.date).year + pd.Timestamp(r.date).dayofyear / 365, r.ratio) for i, r in enumerate(T[T.cy != "2020"].itertuples())]
n_ = np.array([s[0] for s in ser], float); yr = np.array([s[1] for s in ser]); ra = np.array([s[2] for s in ser]); disc = 1 - ra
yr_next = 2026.95
A = {}
b, a = np.polyfit(n_, ra, 1); A["① 직선(사이클 순번)"] = a + b * 4
b, a = np.polyfit(yr, ra, 1); A["② 직선(연도)"] = a + b * yr_next
b, a = np.polyfit(n_, np.log(disc), 1); A["③ 할인폭 일정 배수 축소(순번)"] = 1 - math.exp(a + b * 4)
b, a = np.polyfit(yr, np.log(disc), 1); A["④ 할인폭 일정 배수 축소(연도)"] = 1 - math.exp(a + b * yr_next)
A["⑤ 직전 증가폭 반복"] = ra[-1] + (ra[-1] - ra[-2])
A["⑥ 평균 증가폭 반복"] = ra[-1] + np.diff(ra).mean()
A["⑦ 직전 할인폭 축소 배수 반복"] = 1 - disc[-1] * (disc[-1] / disc[-2])
A["⑧ 직전 비율 그대로(추세 없음)"] = ra[-1]
for k, v in A.items():
    P(f"  {k}: 비율 {v:.3f} → {v*RP:,.0f}")
# 추세가 과거에 얼마나 빗나갔나: 앞의 바닥들만으로 다음 바닥을 맞혀 본 오차
errs = []
for k_ in (2, 3):
    b, a = np.polyfit(n_[:k_], ra[:k_], 1); p1 = a + b * k_
    b2, a2 = np.polyfit(n_[:k_], np.log(disc[:k_]), 1); p2 = 1 - math.exp(a2 + b2 * k_)
    errs += [ra[k_] - p1, ra[k_] - p2]
    P(f"  사전 예측 시험: 앞 {k_}개로 {['2011','2015','2018','2022'][k_]} 바닥 예측 → 직선 {p1:.3f} / 할인폭 {p2:.3f}, 실제 {ra[k_]:.3f}")
P(f"  예측 오차 크기(절대 평균) {np.mean(np.abs(errs)):.3f} → 가격으로 ±{np.mean(np.abs(errs))*RP:,.0f}")
P(f"  참고: 2018 비율 {ra[-2]:.3f} → {ra[-2]*RP:,.0f} · 비율 1.00(실현가격) → {RP:,.0f}")
lensA = [v * RP for v in A.values()]

# ───────── 4. 잣대 B: 같은 모양(급반등 뒤 재시험) 뒤 재이탈 깊이 — 독립 재계산
P("\n== 4. 잣대 B — 약세장 신저가 → 5일 안 +12% 반등 → 10일 안 +6% 안 재시험, 그 뒤 저점이 깨졌을 때 깊이")
dd_ = d["2013-01-01":]; idx = dd_.index; ath = d.high.cummax().reindex(idx)
def events(BOUNCE=0.12, RET=0.06, DD=0.60):
    ev = []; lastt = None
    for i, t in enumerate(idx):
        if i < 60 or i > len(idx) - 2: continue
        lo = dd_.low.iloc[i]
        if lo > dd_.low.iloc[i - 60:i].min(): continue
        if lo > ath.iloc[i] * DD: continue
        if lastt is not None and (t - lastt).days < 30: continue
        w = dd_.iloc[i:i + 6]
        if w.high.max() < lo * (1 + BOUNCE): continue
        hb = w.high.idxmax(); H = w.high.max(); j = idx.get_loc(hb)
        r = dd_.iloc[j + 1:j + 11]
        if len(r) == 0: continue
        brk = r[r.low < lo]; ok = r[(r.low >= lo) & (r.low <= lo * (1 + RET))]
        if len(ok) == 0: continue
        rt = ok.index[0]
        if len(brk) and brk.index[0] <= rt: continue
        k = idx.get_loc(rt); f = dd_.iloc[k + 1:k + 121]
        br = f[f.low < lo]; up = f[f.close > H]
        fb = br.index[0] if len(br) else None; fu = up.index[0] if len(up) else None
        win = (fu is not None) and (fb is None or fu < fb)
        d30 = dd_.low[fb:fb + pd.Timedelta(days=30)].min() / lo - 1 if fb is not None else np.nan
        d60 = dd_.low[fb:fb + pd.Timedelta(days=60)].min() / lo - 1 if fb is not None else np.nan
        ev.append(dict(t=t, low=lo, dd=lo / ath.iloc[i] - 1, mvrv=lo / rp.asof(t), bounce=H / lo - 1, retest=rt, win=win,
                       brk_days=(fb - rt).days if fb is not None else None, d30=d30, d60=d60, d120=f.low.min() / lo - 1))
        lastt = t
    return pd.DataFrame(ev)
E = events()
for r in E.itertuples():
    P(f"  {r.t.date()} 저점 {r.low:>9,.0f} 고점대비 {r.dd:+.0%} 비율 {r.mvrv:.2f} 첫반등 {r.bounce:+.0%} 재시험 {r.retest.date()} "
      + ("넥라인 먼저 돌파" if r.win else f"저점 이탈({r.brk_days}일 뒤) 30일 {r.d30:+.1%} / 60일 {r.d60:+.1%} / 120일 {r.d120:+.1%}" if r.brk_days is not None else "진행 중"))
H_ = E[E.t < "2026-01-01"]; lost = H_[~H_.win & H_.brk_days.notna()]
cur_depth = cyc_low / 55130 - 1
P(f"  과거 {len(H_)}건 중 저점이 먼저 깨짐 {len(lost)}건. 이탈 뒤 30일 안 최저(원래 저점 대비) 중앙 {lost.d30.median():+.1%}, 60일 {lost.d60.median():+.1%}, 120일 {lost.d120.median():+.1%}")
P(f"  이번(2026-11-21 저점 55,130): 12/3 이탈, 지금까지 깊이 {cur_depth:+.1%}")
cond = lost[lost.d30 <= cur_depth]; cond19 = cond[cond.t >= "2019-01-01"]
P(f"  이미 {cur_depth:+.1%}까지 온 것을 조건으로: {len(cond)}건, 30일 깊이 중앙 {cond.d30.median():+.1%} → {55130*(1+cond.d30.median()):,.0f} | 2019년 이후 {len(cond19)}건 중앙 {cond19.d30.median():+.1%} → {55130*(1+cond19.d30.median()):,.0f}")
P("   사례: " + ", ".join(f"{r.t.date()} {r.d30:+.0%}" for r in cond.sort_values('d30', ascending=False).itertuples()))
lensB = [55130 * (1 + x) for x in cond.d30]

# ───────── 5. 잣대 C: 첫 큰 저점 → 최종 저점 깊이
P("\n== 5. 잣대 C — 약세장의 첫 큰 저점 → 최종 저점 (장중)")
pairs = [("2014-04-11", "2015-01-14"), ("2018-02-06", "2018-12-15"), ("2022-06-18", "2022-11-21")]
depC = []
for a_, b_ in pairs:
    la = d.low[pd.Timestamp(a_) - pd.Timedelta(days=3): pd.Timestamp(a_) + pd.Timedelta(days=3)].min()
    lb = d.low[pd.Timestamp(b_) - pd.Timedelta(days=3): pd.Timestamp(b_) + pd.Timedelta(days=3)].min()
    ca = d.close[pd.Timestamp(a_) - pd.Timedelta(days=3): pd.Timestamp(a_) + pd.Timedelta(days=3)].min()
    cb = d.close[pd.Timestamp(b_) - pd.Timedelta(days=3): pd.Timestamp(b_) + pd.Timedelta(days=3)].min()
    depC.append((lb / la - 1, cb / ca - 1))
    P(f"  {a_} {la:,.0f} → {b_} {lb:,.0f}: 장중 {lb/la-1:+.1%}, 종가 {cb/ca-1:+.1%}, {(pd.Timestamp(b_)-pd.Timestamp(a_)).days}일")
first_lo = d.low["2026-06-25":"2026-07-05"].min(); first_cl = d.close["2026-06-25":"2026-07-05"].min(); first_d = d.low["2026-06-25":"2026-07-05"].idxmin()
P(f"  이번 첫 저점: {first_d.date()} 장중 {first_lo:,.0f} / 종가 {first_cl:,.0f} → 오늘까지 {(now-first_d).days}일, 지금까지 {cyc_low/first_lo-1:+.1%}")
P(f"  2022형 깊이 적용: 장중 {first_lo*(1+depC[-1][0]):,.0f} · 종가 기준 {first_cl*(1+depC[-1][1]):,.0f}")
lensC = [first_lo * (1 + depC[-1][0]), first_cl * (1 + depC[-1][1])]

# ───────── 6. 잣대 D: 고점 대비 낙폭 축소 추세
P("\n== 6. 잣대 D — 사이클 고점 → 바닥 낙폭(장중)의 축소 추세")
ddh = [0.937] + [-x for x in T[T.cy != "2020"].dd]   # 2011: 32 → 2.01
rem = 1 - np.array(ddh)
P("  낙폭: " + ", ".join(f"{x:.1%}" for x in ddh) + "  → 남은 비율 " + ", ".join(f"{x:.3f}" for x in rem))
Dm = {}
b, a = np.polyfit(n_, ddh, 1); Dm["낙폭 직선"] = 1 - (a + b * 4)
b, a = np.polyfit(n_, np.log(rem), 1); Dm["남은 비율 일정 배수 증가"] = math.exp(a + b * 4)
Dm["직전 배수 반복"] = rem[-1] * rem[-1] / rem[-2]
Dm["직전 낙폭 축소폭 반복"] = 1 - (ddh[-1] - (ddh[-2] - ddh[-1]))
for k, v in Dm.items(): P(f"  {k}: 고점 대비 {v-1:+.1%} → {ath_hi*v:,.0f}")
P(f"  지금까지 {cyc_low/ath_hi-1:+.1%}")
lensD = [ath_hi * v for v in Dm.values()]

# ───────── 7. 잣대 E: 가치 눈금 (앞선 연구의 고정 눈금을 오늘 값으로)
P("\n== 7. 잣대 E — 가치 눈금 (bv1 느슨 앵커·장기보유자 단가·BCPS)")
E_ = {"MVRV 0.88 (bv1 앵커, 종가)": 0.88 * RP, "사상 최고 종가 −61% (bv1 앵커)": ath_close * 0.39, "200일선 −29% (bv1 앵커)": ma200 * 0.71,
      "장기보유자 평균단가 (11/26)": 48152.0, "BCPS 15 미만 (앞선 연구 추정)": 48000.0}
for k, v in E_.items(): P(f"  {k}: {v:,.0f}")
lensE = list(E_.values())

# ───────── 8. 참고: 충격 크기 (72시간 낙폭)
P("\n== 8. 참고 — 시끄러운 저점의 72시간 낙폭(앞선 연구): 2018-11-25 −23%, 2022-11-09 −26%, 2026-02-06 −24%, 2026-06-05 −13% / 조용한 최종 저점 −5~−11%")
h72 = d.high.iloc[-4:].max()
P(f"  지금 72시간 고점 {h72:,.0f} → 오늘 저가까지 {today_low/h72-1:+.1%}. −23~−26%면 {h72*0.77:,.0f}~{h72*0.74:,.0f}")

# ───────── 9. 실현가격을 처음 깬 뒤 바닥까지 (시간·깊이)
P("\n== 9. 참고 — 약세장에서 종가가 실현가격 아래로 처음 내려간 날 → 사이클 바닥")
c_ = d.close; below = (c_ < rp.reindex(c_.index).ffill())
START9 = {"2015": "2013-12-01", "2018": "2017-12-17", "2020": "2020-02-13", "2022": "2021-11-10"}
for k, t in CYC.items():
    t = pd.Timestamp(t); lod = d.low[t - pd.Timedelta(days=3): t + pd.Timedelta(days=3)].idxmin(); pkd = pd.Timestamp(START9[k])
    seg = below[pkd:lod]; first = seg[seg].index[0] if seg.any() else None
    if first is None: P(f"  {k}: 종가 기준 이탈 없음"); continue
    P(f"  {k}: 첫 이탈 {first.date()} 종가 {c_[first]:,.0f} → 바닥 {lod.date()} {d.low[lod]:,.0f} ({(lod-first).days}일 뒤, 첫 이탈 종가 대비 {d.low[lod]/c_[first]-1:+.0%}), 그 사이 실현가 아래 마감 {int(seg[first:].sum())}일")
P(f"  이번: 아직 종가 기준 이탈 없음 (실현가 {RP:,.0f}, 오늘 저가 {today_low:,.0f})")

# ───────── 10. 겹치기
P("\n== 10. 겹치기 — 세 갈래에 같은 무게, 점마다 ±5% 폭, 이미 찍은 저가보다 위는 버림")
fam = {"가) 진폭 축소 추세 (A 실현가 비율 + D 고점 대비 낙폭)": lensA + lensD,
       "나) 같은 모양 뒤 재이탈 깊이 (B, 30일)": lensB,
       "다) 고정 눈금 (E 가치 눈금 + C 2022형 되밟기)": lensE + lensC}
five = {"A": lensA, "B": lensB, "C": lensC, "D": lensD, "E": lensE}
grid = np.arange(25000, cyc_low + 1, 50.0)
def mix(groups, sd=0.05):
    dens = np.zeros_like(grid)
    for pts in groups:
        for p in pts:
            dens += np.exp(-0.5 * ((np.log(grid) - math.log(p)) / sd) ** 2) / grid / len(pts) / len(groups)
    cdf = np.cumsum(dens); return cdf / cdf[-1]
def q(cdf, p): return float(grid[np.searchsorted(cdf, p)])
for k, v in fam.items():
    P(f"  {k}: " + ", ".join(f"{x:,.0f}" for x in sorted(v, reverse=True)) + f"  (중앙 {np.median(v):,.0f})")
cdf = mix(list(fam.values()))
Q = {p: q(cdf, p) for p in (0.1, 0.25, 0.5, 0.75, 0.9)}
P(f"  ▶ 최종 저점 분포: 중앙 {Q[0.5]:,.0f} · 50% 구간 {Q[0.25]:,.0f}~{Q[0.75]:,.0f} · 80% 구간 {Q[0.1]:,.0f}~{Q[0.9]:,.0f}")
edges = [(52000, 1e9, "52,000 이상"), (50000, 52000, "50,000~52,000"), (48000, 50000, "48,000~50,000"), (46000, 48000, "46,000~48,000"), (44000, 46000, "44,000~46,000"), (42000, 44000, "42,000~44,000"), (40000, 42000, "40,000~42,000"), (0, 40000, "40,000 미만")]
bk = {}
def prob(c, lo_, hi_): return float(np.interp(min(hi_, grid[-1]), grid, c) - (np.interp(lo_, grid, c) if lo_ > grid[0] else 0))
for lo_, hi_, nm in edges:
    bk[nm] = prob(cdf, lo_, hi_); P(f"    {nm}: {bk[nm]:.0%}")
P(f"    (묶음) 50,000 이상 {prob(cdf,50000,1e9):.0%} · 46,000~50,000 {prob(cdf,46000,50000):.0%} · 42,000~46,000 {prob(cdf,42000,46000):.0%} · 42,000 미만 {prob(cdf,0,42000):.0%}")
P("  다른 방식으로 겹쳐도 같은가:")
c5 = mix(list(five.values())); P(f"    다섯 잣대 따로 같은 무게: 중앙 {q(c5,0.5):,.0f} (50% {q(c5,0.25):,.0f}~{q(c5,0.75):,.0f})")
c4 = mix([five[k] for k in 'ABCE']); P(f"    D(고점 대비 낙폭) 제외: 중앙 {q(c4,0.5):,.0f} (50% {q(c4,0.25):,.0f}~{q(c4,0.75):,.0f})")
allp = sum(five.values(), []); ca = mix([allp]); P(f"    모든 점 같은 무게({len(allp)}점): 중앙 {q(ca,0.5):,.0f} (50% {q(ca,0.25):,.0f}~{q(ca,0.75):,.0f})")
for nm, sd in (("점 폭 ±3%", 0.03), ("점 폭 ±8%", 0.08)):
    cc = mix(list(fam.values()), sd); P(f"    {nm}: 중앙 {q(cc,0.5):,.0f}")
for k in fam:
    cc = mix([v for kk, v in fam.items() if kk != k]); P(f"    '{k[:2]}' 갈래 제외: 중앙 {q(cc,0.5):,.0f}")
for f_ in (0.985, 0.96, 0.92):     # 과거 첫 투매 → 바닥 사이 실현가격 변화: 2018 −4%, 2015 −7%, 2022 −13%
    RP2 = RP * f_; lensA2 = [v * RP2 for v in A.values()]; E2 = lensE.copy(); E2[0] = 0.88 * RP2
    cc = mix([lensA2 + lensD, lensB, E2 + lensC]); P(f"    실현가격이 바닥까지 {1-f_:.1%} 더 내려간다고 보면: 중앙 {q(cc,0.5):,.0f} (50% {q(cc,0.25):,.0f}~{q(cc,0.75):,.0f})")
lenses = five

# ───────── 11. 잘게 나눈 무게 (1,000달러 단위)
P("\n== 11. 1,000달러 단위 — 무게 · 겹치는 방식을 바꿨을 때 최소~최대 · 구간 위끝까지 내려올 확률")
nearB = [55130 * (1 + r.d30) for r in cond.itertuples() if 0.75 <= r.mvrv <= 1.13]     # 실현가격 근처에서 일어난 사례만
RP4 = RP * 0.96
V = {"기본": cdf, "다섯 잣대 따로": c5, "D 제외": c4, "모든 점 같은 무게": ca,
     "점 폭 3%": mix(list(fam.values()), 0.03), "점 폭 8%": mix(list(fam.values()), 0.08),
     "실현가격 4% 더 하락": mix([[v * RP4 for v in A.values()] + lensD, lensB, [0.88 * RP4] + lensE[1:] + lensC]),
     "B를 실현가격 근처 사례만": mix([lensA + lensD, nearB, lensE + lensC])}
def at(c, x): return float(np.interp(x, grid, c)) if x > grid[0] else 0.0
top = float(grid[-1])
ef = [top] + [float(x) for x in range(int((top - 1) // 1000) * 1000, 29000, -1000)] + [0.0]
fine = []
for hi_, lo_ in zip(ef[:-1], ef[1:]):
    w = {k: at(c, hi_) - at(c, lo_) for k, c in V.items()}
    nm = f"{lo_:,.0f} ~ {hi_:,.0f}" if lo_ > 0 else f"{hi_:,.0f} 미만"
    fine.append(dict(구간=nm, 아래끝=lo_, 위끝=hi_, 무게=w["기본"], 최소=min(w.values()), 최대=max(w.values()), 위끝도달=at(cdf, hi_), **{f"[{k}]": v for k, v in w.items()}))
    P(f"  {nm:>17s}: {w['기본']:5.1%}  ({min(w.values()):4.1%}~{max(w.values()):4.1%})  도달 {at(cdf, hi_):5.1%}")
pd.DataFrame(fine).round(4).to_csv(os.path.join(OUT, "prob_fine.csv"), index=False)
P("  방식별 한가운데: " + " · ".join(f"{k} {q(c, 0.5):,.0f}" for k, c in V.items()))

P("\n== 12. 가격선별 — 닿을 확률 · 닿았을 때 거기서 3% 안에 바닥이 찍힐 확률 · 5% 넘게 더 내릴 확률 · 10% 넘게 더 내릴 확률  (괄호는 방식별 최소~최대)")
levels = []
for X in range(int((top - 1) // 1000) * 1000, 33000, -1000):
    r_ = {}
    for k, c in V.items():
        t_ = at(c, X); r_[k] = (t_, (t_ - at(c, X * 0.97)) / t_, at(c, X * 0.95) / t_, at(c, X * 0.90) / t_)
    b_ = r_["기본"]; mn = [min(v[i] for v in r_.values()) for i in range(4)]; mx = [max(v[i] for v in r_.values()) for i in range(4)]
    levels.append(dict(가격선=X, 닿을확률=b_[0], 닿을확률_최소=mn[0], 닿을확률_최대=mx[0], 바닥3퍼안=b_[1], 바닥3퍼안_최소=mn[1], 바닥3퍼안_최대=mx[1], 더5퍼=b_[2], 더10퍼=b_[3]))
    P(f"  {X:>7,}: 닿을 확률 {b_[0]:4.0%} ({mn[0]:.0%}~{mx[0]:.0%}) · 3% 안 바닥 {b_[1]:4.0%} ({mn[1]:.0%}~{mx[1]:.0%}) · 5% 넘게 더 {b_[2]:4.0%} · 10% 넘게 더 {b_[3]:4.0%}")
pd.DataFrame(levels).round(4).to_csv(os.path.join(OUT, "prob_levels.csv"), index=False)

json.dump(dict(asof=str(now.date()), price=last, today_low=today_low, cycle_low=cyc_low, realized_price=RP, realized_date=str(RP_date.date()),
               ath_close=ath_close, ath_high=ath_hi, ma200=ma200, ma200w=ma200w, sigma60=float(sig60.iloc[-1]),
               quantiles={str(k): v for k, v in Q.items()}, buckets=bk, lenses={k: [round(x) for x in v] for k, v in lenses.items()}, families={k: [round(x) for x in v] for k, v in fam.items()}),
          open(os.path.join(OUT, "est_low.json"), "w"), ensure_ascii=False, indent=1)
open(os.path.join(OUT, "est_low.txt"), "w").write("\n".join(L) + "\n")
