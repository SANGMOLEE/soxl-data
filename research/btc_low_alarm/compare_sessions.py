# -*- coding: utf-8 -*-
"""옆 세션(research/btc_alarm_20261203, 가지 claude/wizardly-mayer-xqgihk)과 이 세션의 비트코인 예상 최저가가 왜 다른지,
과거 사이클의 '같은 순간'에 각 계산법을 그대로 대입하면 누가 실제 바닥에 더 가까웠는지 잰다.

  같은 순간 = 약세장에서 장중 저가가 실현가격에 처음 닿은 날 (이번은 2026-12-03)
  대입할 때는 그날까지 알 수 있던 것만 쓴다 (앞선 사이클의 값 + 그날의 실현가격·변동폭).

  옆 세션 ① 변동폭만(추세 0)으로 본 30일 안 최저의 한가운데      expected_low.py ②
  옆 세션 ② 고점 MVRV가 줄어든 비율만큼 바닥 MVRV도 줄어든다       mvrv_bottom_projection.py 방법 A
  이 세션    실현가격 비율 추세(A) · 고점 대비 낙폭 추세(D)         est_low.py 3·6절  (B·C·E 는 과거에 대입할 수 없어 따로 적는다)
쓰는 법: python3 compare_sessions.py
"""
import math, os
import numpy as np, pandas as pd

S = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(S, "output")
d = pd.read_csv(os.path.join(S, "data", "daily.csv"), parse_dates=["date"]).set_index("date")["2011":"2026-12-03"]
oc = pd.read_csv(os.path.join(S, "data", "onchain.csv"), parse_dates=["date"]).set_index("date")
rp = oc.realized_price; mv = oc.mvrv
rpd = rp.reindex(d.index).ffill().shift(1)                 # 그날 아침에 알 수 있던 실현가격(전날 값)
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)

# ---------- 사이클 값 (자료에서 다시 잰다)
CY = [("2011", "2011-01-01", "2011-12-31", None, "2011-11-18"), ("2015", "2012-01-01", "2015-06-01", "2013-12-04", "2015-01-14"),
      ("2018", "2015-06-01", "2019-03-01", "2017-12-17", "2018-12-15"), ("2022", "2019-03-01", "2023-03-01", "2021-11-10", "2022-11-21"),
      ("2026", "2023-03-01", "2026-12-03", "2025-10-06", None)]
PK = {}; BC = {}; RA = {"2011": 0.404}; DD = {"2011": 0.937}; YR = {"2011": 2011.88}; ATH = {}; LOW = {}; CLO = {}; LOD = {}
P("== 0. 사이클 값 (코인메트릭스 MVRV, 이 세션 자료로 다시 잼)")
for nm, a, b, pk, bot in CY:
    PK[nm] = mv[a:b].max()
    if bot:
        t = pd.Timestamp(bot)
        if nm == "2011": BC[nm] = float(mv.asof(t))
        else:
            w = d[t - pd.Timedelta(days=5):t + pd.Timedelta(days=5)]; LOD[nm] = w.low.idxmin(); LOW[nm] = w.low.min()
            seg = d[pk:LOD[nm] + pd.Timedelta(days=5)]; CLO[nm] = seg.close.min(); BC[nm] = mv[pk:LOD[nm] + pd.Timedelta(days=5)].min()
            ATH[nm] = d.high[a:LOD[nm]].max(); RA[nm] = LOW[nm] / rp.asof(LOD[nm]); DD[nm] = 1 - LOW[nm] / ATH[nm]
            YR[nm] = LOD[nm].year + LOD[nm].dayofyear / 365
    P(f"  {nm}: 최고 MVRV {PK[nm]:.2f}" + (f" · 바닥 MVRV(종가) {BC[nm]:.2f}" if bot else "") + (f" · 장중 저점 {LOW[nm]:,.0f} ÷ 실현가격 = {RA[nm]:.3f} · 고점 대비 −{DD[nm]:.1%}" if nm in LOW else ""))
ATH["2026"] = d.high["2023-03-01":].max()
names = ["2011", "2015", "2018", "2022", "2026"]

# ---------- 계산법들 (앞선 사이클 값만 쓴다)
def other2(i):                                           # 옆 세션 ②: 1−바닥 = (1−앞 바닥) × (이번 고점−1)/(앞 고점−1)
    a, b = names[i - 1], names[i]
    return 1 - (1 - BC[a]) * (PK[b] - 1) / (PK[a] - 1)

def mineA(i, yr_next):                                   # 이 세션 A: est_low.py 3절의 여덟 식 (앞 바닥이 모자라면 되는 식만)
    ra = np.array([RA[n] for n in names[:i]]); n_ = np.arange(i, dtype=float); yr = np.array([YR[n] for n in names[:i]]); disc = 1 - ra
    A = {"⑧ 직전 비율 그대로": ra[-1]}
    if i >= 2:
        b, a = np.polyfit(n_, ra, 1); A["① 직선(순번)"] = a + b * i
        b, a = np.polyfit(yr, ra, 1); A["② 직선(연도)"] = a + b * yr_next
        b, a = np.polyfit(n_, np.log(disc), 1); A["③ 할인폭 배수(순번)"] = 1 - math.exp(a + b * i)
        b, a = np.polyfit(yr, np.log(disc), 1); A["④ 할인폭 배수(연도)"] = 1 - math.exp(a + b * yr_next)
        A["⑤ 직전 증가폭 반복"] = ra[-1] + (ra[-1] - ra[-2]); A["⑥ 평균 증가폭 반복"] = ra[-1] + np.diff(ra).mean()
        A["⑦ 직전 할인폭 배수 반복"] = 1 - disc[-1] * (disc[-1] / disc[-2])
    return A

def mineD(i):                                            # 이 세션 D: est_low.py 6절의 네 식 → 고점에서 남는 비율
    ddh = np.array([DD[n] for n in names[:i]]); rem = 1 - ddh; n_ = np.arange(i, dtype=float)
    if i < 2: return {"직전 낙폭 그대로": rem[-1]}
    D = {}
    b, a = np.polyfit(n_, ddh, 1); D["낙폭 직선"] = 1 - (a + b * i)
    b, a = np.polyfit(n_, np.log(rem), 1); D["남은 비율 배수"] = math.exp(a + b * i)
    D["직전 배수 반복"] = rem[-1] * rem[-1] / rem[-2]; D["직전 축소폭 반복"] = 1 - (ddh[-1] - (ddh[-2] - ddh[-1]))
    return D

def mix_median(groups, cap, sd=0.05):                    # est_low.py 10절과 같은 겹치기: 갈래마다 같은 무게, 점마다 ±5%, 이미 찍은 저가보다 위는 버림
    grid = np.exp(np.linspace(math.log(cap * 0.05), math.log(cap), 4000)); dens = np.zeros_like(grid)
    for pts in groups:
        for p in pts: dens += np.exp(-0.5 * ((np.log(grid) - math.log(p)) / sd) ** 2) / len(pts) / len(groups)
    c = np.cumsum(dens); c /= c[-1]
    return float(grid[np.searchsorted(c, 0.5)])

# ---------- 1. 과거 같은 순간에 대입
P("\n== 1. 과거 같은 순간(실현가격 첫 접촉일)에 그대로 대입 — 그날까지 알 수 있던 것만")
r = np.log(d.close).diff(); res = []
for i in (1, 2, 3):
    nm = names[i]; pk = [c for c in CY if c[0] == nm][0][3]
    seg = d[pk:LOD[nm]]; T0 = seg[seg.low <= rpd[seg.index]].index[0]; R0 = float(rpd[T0])
    L = LOW[nm]; C = CLO[nm]; L30 = d.low[T0:T0 + pd.Timedelta(days=30)].min()
    s20 = r[:T0].iloc[-21:-1].std(); s60 = r[:T0].iloc[-61:-1].std()
    o1 = [R0 * math.exp(-0.6745 * s * math.sqrt(30)) for s in (s20, s60)]            # 30일 안 최저의 한가운데 (추세 0)
    m2 = other2(i); o2 = m2 * R0
    A = mineA(i, T0.year + T0.dayofyear / 365); Dm = mineD(i)
    a_pts = [v * R0 for v in A.values()]; d_pts = [v * ATH[nm] for v in Dm.values()]
    mA = float(np.median(a_pts)); mAD = mix_median([a_pts + d_pts], R0)
    P(f"\n  [{nm}] 접촉일 {T0.date()} · 실현가격 {R0:,.0f} · 직전 하루 변동폭 20일 {s20:.2%} / 60일 {s60:.2%}")
    P(f"    실제: 최종 저점 {L:,.0f} ({LOD[nm].date()}, {(LOD[nm] - T0).days}일 뒤, 접촉가 대비 {L / R0 - 1:+.1%}) · 종가 최저 {C:,.0f} · 30일 안 최저 {L30:,.0f} ({L30 / R0 - 1:+.1%})"
      f" · 바닥 날 실현가격 {rp.asof(LOD[nm]):,.0f} ({rp.asof(LOD[nm]) / R0 - 1:+.1%})")
    P(f"    옆 세션 ① 변동폭만 30일: {o1[0]:,.0f} ~ {o1[1]:,.0f} ({o1[0] / R0 - 1:+.1%} ~ {o1[1] / R0 - 1:+.1%}) → 30일 실제 최저보다 {np.mean(o1) / L30 - 1:+.0%} · 최종 저점보다 {np.mean(o1) / L - 1:+.0%}")
    P(f"    옆 세션 ② 바닥 MVRV 예측 {m2:.3f} (실제 종가 {BC[nm]:.2f}) × 실현가격 = {o2:,.0f} → 종가 최저보다 {o2 / C - 1:+.0%} · 최종 저점보다 {o2 / L - 1:+.0%}")
    P(f"    이 세션 A 실현가격 비율({len(A)}식): {min(a_pts):,.0f} ~ {max(a_pts):,.0f} · 가운데 {mA:,.0f} → 최종 저점보다 {mA / L - 1:+.0%}")
    P(f"    이 세션 D 고점 대비 낙폭({len(Dm)}식): {min(d_pts):,.0f} ~ {max(d_pts):,.0f} · 가운데 {np.median(d_pts):,.0f} → 최종 저점보다 {np.median(d_pts) / L - 1:+.0%}")
    P(f"    이 세션 A+D 겹침(진폭 추세 갈래): {mAD:,.0f} → 최종 저점보다 {mAD / L - 1:+.0%}")
    res.append(dict(cy=nm, o1=np.mean(o1) / L - 1, o1_30=np.mean(o1) / L30 - 1, o2=o2 / L - 1, o2c=o2 / C - 1, mA=mA / L - 1, mD=np.median(d_pts) / L - 1, mAD=mAD / L - 1))
R = pd.DataFrame(res).set_index("cy")
P("\n  ▶ 최종 저점(장중) 대비 빗나간 정도 — (+)는 실제보다 높게(얕게) 잡음")
for c, nm in (("o1", "옆 세션 ① 변동폭만 30일"), ("o2", "옆 세션 ② MVRV 축소 비율"), ("mA", "이 세션 A 실현가격 비율"), ("mD", "이 세션 D 고점 대비 낙폭"), ("mAD", "이 세션 A+D 겹침")):
    P(f"    {nm:22s}: " + " · ".join(f"{k} {v:+.0%}" for k, v in R[c].items()) + f" | 크기 평균 {R[c].abs().mean():.0%} · 2018·2022만 {R[c].iloc[1:].abs().mean():.0%} · 높게 잡은 횟수 {(R[c] > 0).sum()}/3")
P(f"    (참고) 옆 세션 ①을 제 과녁인 '30일 안 최저'에 대면: " + " · ".join(f"{k} {v:+.0%}" for k, v in R.o1_30.items()))
P(f"    (참고) 옆 세션 ②를 종가 최저에 대면: " + " · ".join(f"{k} {v:+.0%}" for k, v in R.o2c.items()))

# ---------- 2. 옆 세션 ② 검증표가 고점을 어떻게 잡느냐에 따라 달라지는가
P("\n== 2. 옆 세션 ②의 '세 번 모두 ±0.03' — 고점 MVRV를 '가격 고점 날 값'으로 바꾸면")
PP = {"2011": 7.39, "2015": 4.72, "2018": 4.43, "2022": 2.85, "2026": 2.29}      # 옆 세션 mvrv_cycles.txt 의 '가격 고점 날 MVRV'
for i in (1, 2, 3):
    a, b = names[i - 1], names[i]; p1 = other2(i); p2 = 1 - (1 - BC[a]) * (PP[b] - 1) / (PP[a] - 1)
    P(f"  {b}: 최고 MVRV 기준 예측 {p1:.3f} (오차 {p1 - BC[b]:+.3f}) · 가격 고점 날 기준 예측 {p2:.3f} (오차 {p2 - BC[b]:+.3f}) · 실제 {BC[b]:.2f}")
P(f"  이번: 최고 MVRV 기준 {other2(4):.3f} · 가격 고점 날 기준 {1 - (1 - BC['2022']) * (PP['2026'] - 1) / (PP['2022'] - 1):.3f}")

# ---------- 3. 지금 값으로 세 답을 같은 조건에 놓기
RPn = float(rp.iloc[-1]); lowsofar = d.low["2026-11-01":].min()
P(f"\n== 3. 지금(실현가격 {RPn:,.0f} · 이미 찍은 저가 {lowsofar:,.0f}) 같은 조건에 놓으면")
hist = np.array([-27, -40, -10, -3, -27, -6, -5, -4, -17, -12, -3, -1, -1]) / 100          # 두 세션이 함께 쓴 13건 (저점 이탈 뒤 30일 안 최저)
for lab, cut in (("옆 세션 계산 때(저가 53,850, −2.3%)", 53850 / 55130 - 1), ("이 세션 계산 때(저가 52,200, −5.3%)", 52200 / 55130 - 1), (f"지금(저가 {lowsofar:,.0f}, {lowsofar / 55130 - 1:+.1%})", lowsofar / 55130 - 1)):
    c = hist[hist <= cut]; P(f"  같은 13건 표 — {lab}: 남는 {len(c)}건 가운데 {np.median(c):+.1%} → {55130 * (1 + np.median(c)):,.0f}")
m_now = other2(4)
P(f"  옆 세션 ②: 바닥 MVRV {m_now:.3f} × 실현가격 → 지금 값 {m_now * RPn:,.0f} · 옆 세션이 쓴 52,000 → {m_now * 52000:,.0f}")
for nm in ("2015", "2018", "2022"):
    f = rp.asof(LOD[nm]) / [x for x in [float(rpd[d[[c for c in CY if c[0] == nm][0][3]:LOD[nm]][lambda s: s.low <= rpd[s.index]].index[0]])]][0]
    P(f"    실현가격이 {nm}년만큼({f - 1:+.1%}) 더 내려가면 → 종가 {m_now * RPn * f:,.0f} · 장중은 종가보다 {LOW[nm] / CLO[nm] - 1:+.1%} 낮았음 → {m_now * RPn * f * LOW[nm] / CLO[nm]:,.0f}")
A = mineA(4, 2026.95); Dm = mineD(4); a_pts = [v * RPn for v in A.values()]; d_pts = [v * ATH["2026"] for v in Dm.values()]
P(f"  이 세션 A: {min(a_pts):,.0f} ~ {max(a_pts):,.0f} · 가운데 {np.median(a_pts):,.0f} | D: {min(d_pts):,.0f} ~ {max(d_pts):,.0f} | A+D 겹침 {mix_median([a_pts + d_pts], lowsofar):,.0f}")
P("  이 세션이 46,000으로 올라간 까닭: C(2022년식 되밟기)·E(가치 눈금) 갈래 한가운데 48,350 — 과거 사이클에 대입할 자료가 없어 위 1절 검증에 못 넣음")

# ---------- 4. 이 세션 값을 46,000으로 끌어올린 갈래(가치 눈금 E · 2022년식 되밟기 C)를 과거에 대 보면
P("\n== 4. 이 세션의 가치 눈금(E) 가운데 과거에 대입할 수 있는 세 개 — 같은 순간(실현가격 첫 접촉일)의 값 ÷ 실제 최종 저점")
ma200 = d.close.rolling(200).mean(); e_res = []
for i in (1, 2, 3):
    nm = names[i]; pk = [c for c in CY if c[0] == nm][0][3]
    seg = d[pk:LOD[nm]]; T0 = seg[seg.low <= rpd[seg.index]].index[0]; R0 = float(rpd[T0]); L = LOW[nm]
    e = {"MVRV 0.88": 0.88 * R0, "최고 종가 −61%": d.close[:T0].max() * 0.39, "200일선 −29%": ma200[T0] * 0.71}
    e_res.append({k: v / L - 1 for k, v in e.items()})
    P(f"  [{nm}] " + " · ".join(f"{k} {v:,.0f} ({v / L - 1:+.0%})" for k, v in e.items()) + f" | 실제 {L:,.0f}")
er = pd.DataFrame(e_res); P(f"  세 눈금 × 세 사이클 = 9번 가운데 실제보다 높았던 횟수 {(er.values > 0).sum()}/9 · 가장 가까웠던 것 {er.values.min():+.0%} · 한가운데 {np.median(er.values):+.0%}")
P("  (장기 보유자 평균 단가 · BCPS 눈금은 과거 자료가 없어 대입 못 함)")
P("  C(되밟기): 첫 큰 저점 → 최종 저점 깊이는 2015년 −55% · 2018년 −47% · 2022년 −12% 였고, 이 세션은 그중 가장 얕은 2022년 값만 썼음")
P("  → 이 갈래를 빼면 이 세션 한가운데: 12월 3일 계산 43,600 · 지금 자료로 43,000 (est_low.py '다) 갈래 제외')")

open(os.path.join(O, "compare_sessions.txt"), "w").write("\n".join(out) + "\n")
