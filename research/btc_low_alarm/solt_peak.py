# -*- coding: utf-8 -*-
"""SOLT 가 가장 높을 때의 값과 때 (비트코인 42,000달러가 사이클 저점이라고 놓고).

  1) 지난 두 사이클: 알트의 하루 2배 상품이 비트코인 저점 뒤 며칠째에 가장 높았나
  2) 하루 변동폭: 사이클이 바뀔 때 얼마나 줄었나 → 이번 사이클의 깎임 가정
  3) 이번: 때 × 솔라나÷비트코인 비율 → 솔라나 → SOLT
  4) SOLT 100달러 · 본전에 필요한 솔라나, cycle_top.py 4번 표를 같은 가정으로 다시 계산
쓰는 법: python3 solt_peak.py   (cycle_top.py 의 결과 값을 이어 씀)
"""
import os
import numpy as np, pandas as pd
import fetch_alts as fa

S = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(S, "data"); O = os.path.join(S, "output")
LOW, LOW_D, SOL_LOW = 42000.0, pd.Timestamp("2026-12-05"), 52.0
SOL0, BUY, COST = 59.0, 17.0, 0.00073                      # 매수: 솔라나 59.0 ↔ SOLT 17.00 · 실제 SOLT 의 하루 비용
TOP = 174842.0                                             # cycle_top.py: 비트코인 다음 고점(세 계산의 가운데)
RAT = (("같은 비율", 1.27), ("가운데 비율", 1.47), ("지난 고점 비율", 1.86), ("솔라나 고점 비율", 2.49)); EL = 0.755   # cycle_top.py 2번
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)

a = pd.read_csv(os.path.join(D, "alts_1d.csv.gz"), parse_dates=["date"]); C = a.pivot(index="date", columns="sym", values="close")
C["SOL"] = fa.klines("SOL", "1d", "2020-08-01").set_index("date").close.reindex(C.index).fillna(C["SOL"])
d = pd.read_csv(os.path.join(D, "daily.csv"), parse_dates=["date"]).set_index("date")
def wk(c, lo):                                             # 저점일 종가 + 그 뒤 평일 종가 (SOLT 는 평일만 거래)
    c = c[lo:].dropna(); return pd.concat([c.iloc[:1], c.iloc[1:][c.iloc[1:].index.dayofweek < 5]])
def two(w): return (1 + 2 * w.pct_change().dropna() - COST).clip(lower=0).cumprod()
BIG = ["ETH", "BNB", "XRP", "SOL", "DOGE", "ADA", "TRX", "LINK", "AVAX", "LTC", "BCH", "DOT", "XLM", "ATOM", "ETC", "NEO", "EOS", "XMR", "ZEC", "UNI", "NEAR", "FIL", "AAVE", "HBAR", "VET", "ALGO"]
CYC = (("2018→2021", "2018-12-15", "2021-11-10", "2022-11-21"), ("2022→2025", "2022-11-21", "2025-10-06", "2026-12-04"))

# ---------- 1. 2배 상품이 가장 높았던 날
P("== 1. 지난 두 사이클: 알트의 2배 상품(평일 종가에 하루 2배 − 비용)이 가장 높았던 날, 비트코인 저점일부터")
for nm, lo, top, nxt in CYC:
    lo_, top_ = pd.Timestamp(lo), pd.Timestamp(top); q = []
    for s in BIG:
        if pd.isna(C[s].get(lo_)): continue
        w = wk(C[s][:nxt], lo_); L = two(w); pk, sp = L.idxmax(), w.idxmax()
        q.append((s, (pk - lo_).days, (top_ - pk).days, L.max(), w[pk] / w.iloc[0], w.max() / w.iloc[0], (sp - pk).days, L[:top_].iloc[-1]))
    q = pd.DataFrame(q, columns=["s", "d", "lead", "L", "spot", "smax", "gap", "Ltop"]); big = q[q.L >= 5]
    P(f"  {nm} (알트 {len(q)}개): 2배 상품 고점은 저점 뒤 가운데 {q.d.median():.0f}일 (1/4 {q.d.quantile(.25):.0f} · 3/4 {q.d.quantile(.75):.0f})"
      f" | 5배 넘게 오른 {len(big)}개만: 가운데 {big.d.median():.0f}일 ({big.d.min()}~{big.d.max()}) · 비트코인 고점보다 {big.lead.median():.0f}일 먼저"
      f" · 그날 현물은 자기 사이클 최고 종가의 {(big.spot / big.smax).median():.0%} · 비트코인 고점일까지 들면 고점 값의 {(big.Ltop / big.L).median():.0%}")
    P("      " + " · ".join(f"{r.s} {r.d}일 {r.L:.1f}배" for r in q.sort_values("d").itertuples()))
lo_ = pd.Timestamp("2022-11-21"); w = wk(C["SOL"][:"2026-12-04"], lo_); L = two(w)
P("  솔라나 2022→2025, 2배 상품의 봉우리: " + " | ".join(f"{L[m].idxmax():%Y-%m-%d} (저점 뒤 {(L[m].idxmax() - lo_).days}일) 2배 상품 {L[m].max():.1f}배 · 솔라나 {w[L[m].idxmax()]:.0f}"
      for m in (slice("2024-03", "2024-04"), slice("2024-11", "2024-11"), slice("2025-01", "2025-01"), slice("2025-09", "2025-10"))))

# ---------- 2. 하루 변동폭
P("\n== 2. 하루 변동폭 (평일 종가). 2배 상품은 변동폭의 제곱만큼 깎인다")
v = []
for s in ["BTC"] + BIG:
    if pd.isna(C[s].get(pd.Timestamp("2018-12-15"))): continue
    x = [wk(C[s][:top], pd.Timestamp(lo)).pct_change().dropna().std() for _, lo, top, _ in CYC]; v.append((s, x[0], x[1]))
v = pd.DataFrame(v, columns=["s", "a", "b"]); v["r"] = v.b / v.a
P("  비트코인 저점 → 고점 구간, 2018→2021 과 2022→2025: " + " · ".join(f"{r.s} {r.a:.1%}→{r.b:.1%}" for r in v.itertuples()))
P(f"  → {len(v)}개 모두 줄었다: 비율 가운데 {v.r.median():.2f} ({v.r.min():.2f}~{v.r.max():.2f})")
sw = C["SOL"].dropna(); sw = sw[sw.index.dayofweek < 5]; sr = sw.pct_change().dropna()
s_cyc = float(wk(C["SOL"][:"2025-10-06"], lo_).pct_change().dropna().std()); SIG = float(sr["2026-01-01":].std()); SIG_T = s_cyc * float(v.r.median())
P("  솔라나 연도별: " + " · ".join(f"{y} {x.std():.1%}" for y, x in sr.groupby(sr.index.year) if y >= 2021) + f" | 2022→2025 구간 {s_cyc:.1%}")
P(f"  → 이번 사이클 가정: 올해 실제 {SIG:.1%} (가운데) · 사이클 사이 비율을 곱한 값 {SIG_T:.1%} · 지난 상승장 수준 5.0% (깎임이 큰 쪽)")
P("  솔라나 2배 상품이 한 해 동안 단순 제곱에서 깎인 비율: " + " · ".join(f"{y} {two(sw[str(y - 1) + '-12-25':str(y)]).iloc[-1] / (sw[:str(y)].iloc[-1] / sw[str(y - 1) + '-12-25':].iloc[0]) ** 2:.2f}" for y in range(2023, 2027)))
dec = lambda sig, yrs: float(np.exp(-(sig ** 2 * 252 + COST * 252) * yrs))
P("  깎임(단순 제곱 대비): " + " | ".join(f"변동폭 {x:.1%}: 1.3년 {dec(x, 1.32):.2f} · 2년 {dec(x, 2.04):.2f} · 2.4년 {dec(x, 2.39):.2f} · 2.9년 {dec(x, 2.9):.2f}" for x in (SIG_T, SIG, 0.05)))

# ---------- 3. 이번 사이클
P(f"\n== 3. 이번: 때 × 솔라나÷비트코인 비율 → 솔라나 → SOLT (= {BUY:.0f} × (솔라나÷{SOL0:.0f})² × 깎임)")
def btc_at(day, lo, top):                                  # 지난 사이클에서 그날 비트코인이 로그로 몇 % 와 있었나 → 이번 배수에 대입
    lp, tp = float(d.low[lo]), float(d.loc[lo:top].high.max()); return LOW * (TOP / LOW) ** (np.log(d.close[day] / lp) / np.log(tp / lp))
def solt(sol, yrs, sig): return BUY * (sol / SOL0) ** 2 * dec(sig, yrs)
WHEN = (("이른 때 — 솔라나 2024-03 급등 끝", "2024-03-18", "2022-11-21", "2025-10-06"), ("가운데 — 여러 알트 2024-12", "2024-12-05", "2022-11-21", "2025-10-06"),
        ("늦은 때 — 2021-05 알트 고점", "2021-05-06", "2018-12-15", "2021-11-10"), ("비트코인 고점일까지 들면", None, None, None))
MID = {}
for lab, day, lo, top in WHEN:
    n = (pd.Timestamp(day) - pd.Timestamp(lo)).days if day else 1059; B = btc_at(day, lo, top) if day else TOP; y = n / 365
    sols = [("약함", SOL_LOW * (B / LOW) ** EL)] + [(k, B * r / 1000) for k, r in RAT]; MID[lab] = (n, B, sols)
    P(f"  {lab}: 저점 뒤 {n}일 = {LOW_D + pd.Timedelta(days=n):%Y-%m} · 비트코인 {B:,.0f}")
    P("      솔라나 → SOLT(올해 변동폭 · 지난 상승장 변동폭): " + " | ".join(f"{k} {x:.0f} → {solt(x, y, SIG):.0f} · {solt(x, y, 0.05):.0f}" for k, x in sols))
n, B, sols = MID[WHEN[1][0]]; y = n / 365
P(f"  → 가운데(저점 뒤 {n}일 · 가운데 비율): 솔라나 {sols[2][1]:.0f} → SOLT {solt(sols[2][1], y, SIG):.0f}"
  f" | 범위(같은 비율 ~ 지난 고점 비율): 솔라나 {sols[1][1]:.0f} ~ {sols[3][1]:.0f} → SOLT {solt(sols[1][1], y, SIG):.0f} ~ {solt(sols[3][1], y, SIG):.0f}"
  f" | 변동폭이 5%로 돌아가면 {solt(sols[1][1], y, 0.05):.0f} ~ {solt(sols[3][1], y, 0.05):.0f} (가운데 {solt(sols[2][1], y, 0.05):.0f})")

# ---------- 4. 필요한 솔라나 · 앞 표 다시 계산
P("\n== 4. 필요한 솔라나 값 (올해 변동폭 · 괄호는 5%)")
need = lambda tgt, yrs, sig: SOL0 * np.sqrt(tgt / (BUY * dec(sig, yrs)))
for tgt, lab in ((100, "SOLT 100달러"), (BUY, "본전 17달러")):
    P(f"  {lab}: " + " · ".join(f"{k} {need(tgt, yy, SIG):.0f} ({need(tgt, yy, 0.05):.0f})" for k, yy in (("1년 뒤", 1), ("1.3년 뒤", 1.32), ("2년 뒤", 2.04), ("2.4년 뒤", 2.39), ("2.9년 뒤", 2.9))))
P("  cycle_top.py 4번 표의 SOLT 를 올해 변동폭으로 다시 계산 (같은 비율 · 지난 고점 비율, 괄호는 앞서 쓴 5%):")
for lab, yy, s1, s2 in (("1년 뒤(줄인 값)", 1, 94, 138), ("1년 뒤(과거 그대로)", 1, 122, 180), ("2년 뒤", 2, 182, 268), ("비트코인 고점", 2.9, 221, 326)):
    P(f"      {lab}: 솔라나 {s1} · {s2} → SOLT {solt(s1, yy, SIG):.0f} · {solt(s2, yy, SIG):.0f} ({solt(s1, yy, 0.05):.0f} · {solt(s2, yy, 0.05):.0f})")

# ---------- 5. 너무 낮게 잡았나: 올해 상승 · 지난 상승장의 2배 상품 배수와 대조
P("\n== 5. 대조: 올해 6~9월 상승 · 지난 두 상승장에서 알트의 2배 상품이 오른 배수")
H = a.pivot(index="date", columns="sym", values="high")
t = pd.read_csv(os.path.join(D, "tv", "SOLT_1D.csv"), parse_dates=["date"]); t["day"] = t.date.dt.normalize(); t = t.set_index("day").close
x = t["2026-01-01":]; l0, h0 = x["2026-04-01":"2026-08-31"].idxmin(), x["2026-06-01":].idxmax(); SC = 62.32      # SC: SOLT 12-04 종가 때 솔라나
P(f"  올해 상승: SOLT {l0:%m-%d} {x[l0]:.2f} → {h0:%m-%d} {x[h0]:.2f} ({x[h0] / x[l0]:.2f}배 · {(h0 - l0).days}일) · 솔라나 {C.SOL[l0]:.1f} → {C.SOL[h0]:.1f} ({C.SOL[h0] / C.SOL[l0]:.2f}배)"
  f" · 비트코인 {C.BTC[l0]:,.0f} → {C.BTC[h0]:,.0f} ({C.BTC[h0] / C.BTC[l0]:.2f}배) | 8월 한 달 SOLT {x['2026-08'].iloc[-1] / x[:'2026-07-31'].iloc[-1]:.2f}배")
P(f"  그 뒤: SOLT {x[h0]:.2f} → {x.iloc[-1]:.2f} ({x.iloc[-1] / x[h0] - 1:+.0%}) | 같은 솔라나 값에서 SOLT: 솔라나 {C.SOL[l0]:.1f} 일 때 {l0:%m-%d} {x[l0]:.2f} ↔ 지금 {x.iloc[-1] * (C.SOL[l0] / SC) ** 2:.2f}"
  f" · 솔라나 {C.SOL[h0]:.1f} 일 때 {h0:%m-%d} {x[h0]:.2f} ↔ 지금 {x.iloc[-1] * (C.SOL[h0] / SC) ** 2:.2f}")
for nm, lo, top, nxt in CYC:
    lo_ = pd.Timestamp(lo); q = []
    for s in BIG:
        if pd.isna(C[s].get(lo_)): continue
        w = wk(C[s][:nxt], lo_); L = two(w); pk = L.idxmax(); q.append((s, L.max(), (w[pk] / w.iloc[0]) / (C.BTC[pk] / C.BTC[lo_])))
    q = pd.DataFrame(q, columns=["s", "L", "rel"]).sort_values("L", ascending=False)
    P(f"  {nm} (알트 {len(q)}개) 저점일 → 2배 상품 고점: 가운데 {q.L.median():.1f}배 · 위 1/4 {q.L.quantile(.75):.1f}배 · 최고 {q.L.iloc[0]:.1f}배({q.s.iloc[0]})"
      f" | 그날 알트÷비트코인 비율은 저점일의 가운데 {q.rel.median():.2f}배 · 위 1/4 {q.rel.quantile(.75):.2f}배" + (f" · 솔라나 {float(q[q.s == 'SOL'].rel.iloc[0]):.2f}배" if "SOL" in q.s.values else ""))
c = [solt(sols[i][1], y, SIG) for i in (2, 1, 3, 4)]
P(f"  이번 추정(매수가 대비): 가운데 {c[0] / BUY:.1f}배 ({c[0]:.0f}) · 범위 {c[1] / BUY:.1f}~{c[2] / BUY:.1f}배 ({c[1]:.0f}~{c[2]:.0f}) · 솔라나 고점 비율 {c[3] / BUY:.1f}배 ({c[3]:.0f})"
  f" | 비율 가정은 지금의 {RAT[1][1] / RAT[0][1]:.2f}배 (범위 1.00~{RAT[2][1] / RAT[0][1]:.2f}배 · 최상 {RAT[3][1] / RAT[0][1]:.2f}배)")
for nm, a_, b_ in (("2018→2021", "2018-12-15", "2022-11-21"), ("2022→2025", "2022-11-21", "2026-12-04")):
    r = {s: H[s][a_:b_].max() / H[s][:a_].max() for s in BIG + ["BTC"] if H[s][:a_].count() >= 200}; ok = {k: z for k, z in r.items() if z > 1}
    P(f"  {nm} 전 사이클 최고가를 다시 넘은 것: {len(ok)}/{len(r)} (" + " · ".join(f"{k} {z:.2f}배" for k, z in sorted(ok.items(), key=lambda z: -z[1])) + f") · 못 넘은 것은 가운데 {np.median([z for z in r.values() if z <= 1]):.0%} 까지")
ratio = (C.SOL / C.BTC * 1000).dropna()
P("  솔라나÷비트코인(×1000) 봉우리: " + " → ".join(f"{k[:7]} {ratio[k]:.2f}" for k in ("2021-11-06", "2024-03-18", "2024-11-22", "2025-01-18", "2025-09-18")) + f" → {h0:%Y-%m} {ratio[h0]:.2f}")
P(f"  솔라나 값 × 걸린 시간 → SOLT (올해 변동폭 {SIG:.1%}):")
for sol in (150, 215, 250, 296, 364):
    P(f"      솔라나 {sol}: " + " · ".join(f"{k} {solt(sol, yy, SIG):.0f}" for k, yy in (("6개월", 0.5), ("1년", 1), ("1.3년", 1.32), ("2년", 2.04), ("2.4년", 2.39))) + f" | 깎임이 없다면 {BUY * (sol / SOL0) ** 2:.0f}")

# ---------- 6. 계산식 검증: SOLT 의 실제 상승 두 번 · 같은 솔라나 값일 때 SOLT
P("\n== 6. 계산식 검증 (SOLT 배수 = 솔라나 배수² × 깎임) · 솔라나는 미국 장 마감 때 값")
h1 = pd.read_csv(os.path.join(D, "sol_1h_full.csv.gz"), parse_dates=["date"]).set_index("date").close
def sol_at(day):                                           # 미국 장 마감(여름 20시 · 겨울 21시 UTC)에 끝나는 1시간봉의 종가
    return float(h1[:pd.Timestamp(day) + pd.Timedelta(hours=19 if 3 < pd.Timestamp(day).month < 11 else 20)].iloc[-1])
hi25 = t[:"2025-12-31"].idxmax(); lo25 = t[:hi25].idxmin(); last = t.index[-1]
for lab, a_, b_ in (("2025 상승", lo25, hi25), ("2026 상승", l0, h0), ("2025 고점 → 지금", hi25, last), ("2025 저점 → 지금", lo25, last), ("상장 첫날 → 지금", t.index[0], last)):
    s0, s1 = sol_at(a_), sol_at(b_)
    P(f"  {lab}: {a_:%Y-%m-%d} → {b_:%Y-%m-%d} ({(b_ - a_).days}일) 솔라나 {s0:.1f} → {s1:.1f} ({s1 / s0:.2f}배) · 제곱 {(s1 / s0) ** 2:.2f}배 · 실제 SOLT {t[a_]:.2f} → {t[b_]:.2f} ({t[b_] / t[a_]:.2f}배) · 실제÷제곱 {t[b_] / t[a_] / (s1 / s0) ** 2:.2f}")
SA = pd.Series({k: sol_at(k) for k in t.index}); SC = SA.iloc[-1]
P("  같은 솔라나 값일 때 SOLT 종가 (분기마다 첫 날):")
for lv in (105, 122, 147, 180, 248):
    m = SA[(SA / lv - 1).abs() < 0.025]; g = m.groupby([m.index.year, m.index.quarter]).head(1)
    P(f"      솔라나 ≈{lv}: " + " · ".join(f"{k:%y-%m-%d} {t[k]:.0f}" for k in g.index) + f" | 오늘 한 번에 그 값이 되면 {t.iloc[-1] * (lv / SC) ** 2:.0f}")
P("  SOLT 값에 필요한 솔라나: " + " | ".join(f"SOLT {g}: 당장 {SOL0 * np.sqrt(g / BUY):.0f} · 1년 뒤 {need(g, 1, SIG):.0f} · 2년 뒤 {need(g, 2.04, SIG):.0f}" for g in (100, 167, 300, 678)))
P(f"  전 최고가까지: 비트코인 {LOW:,.0f} → 126,200 = {126200 / LOW:.1f}배 · 솔라나 {SOL_LOW:.0f} → {H['SOL'].max():.0f} = {H['SOL'].max() / SOL_LOW:.1f}배 | 비트코인 고점 {TOP:,.0f} 은 저점의 {TOP / LOW:.1f}배")

# ---------- 7. 저점이 높아지면 고점도 갱신하나 · 솔라나 고점을 내는 여러 방법
P("\n== 7. 저점이 높아지면 고점도 갱신하나 (저점이 전 저점의 몇 배 ↔ 그 뒤 고점이 전 고점의 몇 배)")
Lw = a.pivot(index="date", columns="sym", values="low"); bl = [152.0, 3156.0, 15476.0, LOW]; bt = [19799.0, 69000.0, 126200.0]
ex = [float(np.log(bt[i + 1] / bt[i]) / np.log(bl[i + 1] / bl[i])) for i in range(2)]
P("  비트코인: " + " | ".join(f"저점 {bl[i + 1] / bl[i]:.1f}배 ↔ 고점 {bt[i + 1] / bt[i]:.2f}배" for i in range(2))
  + f" | 이번 저점 {LOW / bl[2]:.2f}배 ↔ 고점 {TOP / bt[2]:.2f}배({TOP:,.0f}) · 과거 비율 그대로면 {bt[2] * (LOW / bl[2]) ** min(ex):,.0f}~{bt[2] * (LOW / bl[2]) ** max(ex):,.0f}")
q = []
for s in BIG:
    pl = Lw[s][:"2020-12-31"].dropna()
    if len(pl) >= 120: q.append((s, Lw[s]["2022-05-01":"2023-12-31"].min() / pl.min(), H[s]["2022-11-21":"2026-12-04"].max() / H[s][:"2022-11-21"].max()))
q = pd.DataFrame(q, columns=["s", "lr", "tr"]).sort_values("tr", ascending=False); hi = q[q.lr > 1]
P(f"  알트 2022→2025 ({len(q)}개): 저점이 더 높았던 것 {len(hi)}개 · 그중 전 최고가를 넘은 것 {int((hi.tr > 1).sum())}개 ({', '.join(hi[hi.tr > 1].s)}) · 고점 비율 가운데 {hi.tr.median():.2f}배"
  f" · 비트코인만큼(지수 {min(ex):.2f} 이상) 고점이 높아진 것 {int((np.log(hi.tr) / np.log(hi.lr) >= min(ex)).sum())}개")
P("      " + " · ".join(f"{r.s} 저점 {r.lr:.1f}배↔고점 {r.tr:.2f}배" for r in q.itertuples() if r.lr < 1000))
sl0, sl1 = float(Lw.SOL[:"2020-12-31"].min()), float(Lw.SOL["2022-05-01":"2023-12-31"].min()); st0, st1 = float(H.SOL[:"2022-11-21"].max()), float(H.SOL.max()); bx = TOP / bt[2]
es = float(np.log(st1 / st0) / np.log(sl1 / sl0))
P(f"  솔라나: 저점 {sl0:.2f} → {sl1:.2f} ({sl1 / sl0:.1f}배) ↔ 고점 {st0:.0f} → {st1:.0f} ({st1 / st0:.2f}배) | 이번 저점 {sl1:.0f} → {SOL_LOW:.0f} ({SOL_LOW / sl1:.1f}배)"
  f" | 전 최고가에서 저점까지: 이번 비트코인 {LOW / bt[2] - 1:+.0%} · 솔라나 {SOL_LOW / st1 - 1:+.0%} · 지난번 비트코인 {bl[2] / bt[1] - 1:+.0%} · 솔라나 {sl1 / st0 - 1:+.0%}")
M = sorted((("보통 알트의 저점→고점 배수", SOL_LOW * (TOP / LOW) ** EL), ("저점이 높았던 알트들의 고점 비율 가운데", st1 * float(hi.tr.median())), ("비트코인 고점 × 지금 비율", TOP * RAT[0][1] / 1000),
            ("고점→고점, 비트코인에 비례", st1 * bx * (st1 / st0) / (bt[2] / bt[1])), ("비트코인 고점 × 2023년 뒤 가운데 비율", TOP * RAT[1][1] / 1000), ("고점→고점, 로그 비례", st1 * float(np.exp(np.log(bx) * np.log(st1 / st0) / np.log(bt[2] / bt[1])))),
            ("비트코인 고점 × 지난 비트코인 고점 때 비율", TOP * RAT[2][1] / 1000), ("솔라나 자기 저점→고점 기록", st1 * (SOL_LOW / sl1) ** es)), key=lambda z: z[1])
P("  솔라나 사이클 고점을 내는 방법 8가지 → SOLT (2.0년 · 2.4년에 닿을 때):")
for k, x in M: P(f"      {k}: 솔라나 {x:.0f} → SOLT {solt(x, 2.04, SIG):.0f} · {solt(x, 2.39, SIG):.0f}")
med = float(np.median([x for _, x in M])); own = float(np.median([x for _, x in M[2:]]))
P(f"  → 8가지의 가운데 {med:.0f} → SOLT {solt(med, 2.04, SIG):.0f} · {solt(med, 2.39, SIG):.0f} | 보통 알트 방법 2가지를 빼면 {own:.0f} → SOLT {solt(own, 2.04, SIG):.0f} · {solt(own, 2.39, SIG):.0f} | 전 최고가 {st1:.0f} → SOLT {solt(st1, 2.04, SIG):.0f} · {solt(st1, 2.39, SIG):.0f}")
P(f"  비트코인의 지수({min(ex):.2f}~{max(ex):.2f})를 솔라나에 대입하면 {st1 * (SOL_LOW / sl1) ** min(ex):.0f}~{st1 * (SOL_LOW / sl1) ** max(ex):.0f} → SOLT(2.0년) {solt(st1 * (SOL_LOW / sl1) ** min(ex), 2.04, SIG):.0f}")
open(os.path.join(O, "solt_peak.txt"), "w").write("\n".join(out) + "\n")
