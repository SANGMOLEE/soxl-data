# -*- coding: utf-8 -*-
"""이번 사이클 중간 고점(비트코인 저점 뒤 첫 상승의 끝)에서 솔라나 · SOLT 가 얼마일지 잰다.

솔라나는 2020-08 에 상장했다. 그 전 사이클은 이더리움으로, 이더리움도 없던 2015년 저점은 비트코인으로 환산한다.
중간 고점 = 저점 날 종가에 산 2배 상품의 값이 저점 뒤 20 ~ 250일 사이에 가장 높았던 날 (bull_hold.py 6번과 같은 정의).
1. 환산 비율: 이더리움 · 비트코인이 1% 움직일 때 솔라나는 몇 %
2. 지난 사이클의 중간 고점: 날 · 현물 배수 · 2배 상품 배수
3. 솔라나로 환산한 중간 고점 (2015 비트코인 → 솔라나 · 2018 이더리움 → 솔라나 · 2022 솔라나 실제)
4. 첫 상승에서 알트는 비트코인보다 더 올랐나 · 낙폭이 깊었던 코인이 더 올랐나
5. 이번에 얹은 값: 솔라나 · SOLT · 날짜
6. 사이클만 본 값: 솔라나 2022 실제(FTX 로 혼자 −95%)를 빼고 세 사이클 모두 환산
쓰는 법: python3 mid_peak.py   → output/mid_peak.txt
"""
import os
import numpy as np, pandas as pd
import fetch_alts as fa

S = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(S, "data"); O = os.path.join(S, "output")
COST, BUY, SOL_BUY = 0.00073, 17.0, 59.0                   # 2배 상품 하루 비용 · SOLT 매수가 ↔ 그때 솔라나
LOW_D = pd.Timestamp("2026-12-05")                         # 이번 저점 날 (비트코인 40,833달러, 한국 시간 12-05 22시)
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
def fresh(sym, old):
    n = fa.klines(sym, "1d", "2026-10-01").set_index("date").close; n = n[n.index <= LOW_D]; return pd.concat([old[old.index < n.index[0]], n])
bc = fresh("BTC", pd.read_csv(os.path.join(D, "daily.csv"), parse_dates=["date"]).set_index("date").close)
a = pd.read_csv(os.path.join(D, "alts_1d.csv.gz"), parse_dates=["date"]); C = a.pivot(index="date", columns="sym", values="close").iloc[:-1]
PX = {s: C[s].dropna() for s in C.columns if s != "BTC"}
for s in ("SOL", "ETH"): PX[s] = fresh(s, PX[s])
PX["BTC"] = bc; sol, eth = PX["SOL"], PX["ETH"]
BIG = ["ETH", "BNB", "XRP", "SOL", "DOGE", "ADA", "TRX", "LINK", "AVAX", "LTC", "BCH", "DOT", "XLM", "ATOM", "ETC", "NEO", "EOS", "XMR", "ZEC", "UNI", "NEAR", "FIL", "AAVE", "HBAR", "VET", "ALGO"]
CYC = [("2015", "2013-01-01", "2015-01-14", "2018-12-15"), ("2018", "2015-01-14", "2018-12-15", "2022-11-21"), ("2022", "2018-12-15", "2022-11-21", "2026-12-04")]
BTC0, SOL0, ETH0 = float(bc[LOW_D]), float(sol[LOW_D]), float(eth[LOW_D]); SOLT0 = BUY * (SOL0 / SOL_BUY) ** 2
ATH = {s: float(PX[s]["2022-11-21":LOW_D].max()) for s in ("BTC", "ETH", "SOL")}
day = lambda n: (LOW_D + pd.Timedelta(days=int(n))).strftime("%Y-%m-%d")
P(f"기준(저점 날 {LOW_D.date()} 종가): 비트코인 {BTC0:,.0f} · 솔라나 {SOL0:.2f} · 이더리움 {ETH0:,.0f} · SOLT 환산 {SOLT0:.2f} (매수가 {BUY:.2f} ↔ 솔라나 {SOL_BUY:.1f})")
P(f"이번 고점 대비: 비트코인 {BTC0 / ATH['BTC'] - 1:+.0%} · 이더리움 {ETH0 / ATH['ETH'] - 1:+.0%} · 솔라나 {SOL0 / ATH['SOL'] - 1:+.0%} (종가 고점 {ATH['SOL']:.0f})")

# ---------- 1. 환산 비율
P("\n== 1. 환산 비율 (로그 수익률 기울기): 이더리움 · 비트코인이 1% 움직일 때 솔라나는 몇 %")
def beta(y, x, a_, b_, step=1):
    yy = np.log(y[a_:b_]).iloc[::step].diff().dropna(); xx = np.log(x.reindex(y.index)[a_:b_]).iloc[::step].diff().dropna(); k = yy.index.intersection(xx.index); yy, xx = yy[k], xx[k]
    bt = np.cov(yy, xx)[0, 1] / xx.var(); return bt, float((yy - bt * xx).std())
PER = [("상장 뒤 전체", "2020-08-11", "2026-12-05"), ("2020-08 ~ 2021", "2020-08-11", "2021-12-31"), ("2022", "2022-01-01", "2022-12-31"), ("2023", "2023-01-01", "2023-12-31"), ("2024", "2024-01-01", "2024-12-31"), ("2025", "2025-01-01", "2025-12-31"), ("2026", "2026-01-01", "2026-12-05"), ("이번 사이클(2022-11 ~)", "2022-11-21", "2026-12-05")]
for nm, a_, b_ in PER:
    e, b = [beta(sol, eth, a_, b_, st) for st in (1, 7, 30)], [beta(sol, bc, a_, b_, st) for st in (1, 7, 30)]
    P(f"  {nm:20s} 이더리움 기준: 하루 {e[0][0]:.2f} · 7일 {e[1][0]:.2f} · 30일 {e[2][0]:.2f} (하루 남은 흔들림 {e[0][1]:.1%}) | 비트코인 기준: 하루 {b[0][0]:.2f} · 7일 {b[1][0]:.2f} · 30일 {b[2][0]:.2f}")
def legs(px, g):                                           # 굴곡: 저점에서 g(로그) 넘게 오르면 오름 구간, 고점에서 g 넘게 내리면 내림 구간
    piv = []; hi = lo = px.iloc[0]; hi_i = lo_i = px.index[0]; d = 0
    for t, v in px.items():
        if d >= 0 and v > hi: hi, hi_i = v, t
        if d <= 0 and v < lo: lo, lo_i = v, t
        if d >= 0 and np.log(hi / v) >= g: piv.append((hi_i, hi)); d = -1; lo, lo_i = v, t
        elif d <= 0 and np.log(v / lo) >= g: piv.append((lo_i, lo)); d = 1; hi, hi_i = v, t
    piv.append((hi_i, hi) if d == 1 else (lo_i, lo)); return piv
for base, nm, g in ((eth, "이더리움", np.log(1.5)), (bc, "비트코인", np.log(1.35))):
    pv = legs(base["2020-08-11":], g); up = [(a_, b_, np.log(vb / va), np.log(sol.asof(b_) / sol.asof(a_))) for (a_, va), (b_, vb) in zip(pv[:-1], pv[1:]) if vb > va]
    rt = [u[3] / u[2] for u in up]; cyc = [u[3] / u[2] for u in up if u[0] >= pd.Timestamp("2022-11-01")]
    P(f"  {nm}이 {np.exp(g) - 1:.0%} 넘게 오른 구간 {len(up)}개: 솔라나 오름 ÷ {nm} 오름(로그) 가운데 {np.median(rt):.2f} (1/4 ~ 3/4: {np.percentile(rt, 25):.2f} ~ {np.percentile(rt, 75):.2f}) · 이번 사이클 {len(cyc)}개 가운데 {np.median(cyc):.2f}")
    for u in up: P(f"      {u[0].date()} → {u[1].date()}: {nm} ×{np.exp(u[2]):.2f} · 솔라나 ×{np.exp(u[3]):.2f} · 비 {u[3] / u[2]:.2f}")
B_ETH, B_BTC = 1.1, 1.3                                    # 환산에 쓰는 값: 이더리움 → 솔라나 1.1 (30일 기울기) · 비트코인 → 솔라나 1.3 (after_low.py 4번의 가운데와 같음)
RES = beta(sol, eth, "2022-11-21", "2026-12-05")[1]; RES_B = beta(sol, bc, "2022-11-21", "2026-12-05")[1]
P(f"  → 환산에 쓰는 값: 이더리움 1% ↔ 솔라나 {B_ETH}% · 비트코인 1% ↔ 솔라나 {B_BTC}% · 솔라나만의 하루 흔들림(이번 사이클) {RES:.1%} · {RES_B:.1%} 은 2배 상품 깎임에 더한다")

# ---------- 2. 지난 사이클의 중간 고점
P("\n== 2. 지난 사이클의 중간 고점 (저점 날 종가 대비) — 날 · 현물 배수 · 2배 상품 배수 · 그날 비트코인 배수 · 직전 고점의 몇 %")
def wk(px, lo, hi):                                        # 저점 날 종가 + 그 뒤 평일 종가 (2배 상품은 평일만 거래. 2018 · 이번 저점은 토요일)
    c = px[lo:hi]; return pd.concat([c.iloc[:1], c.iloc[1:][c.iloc[1:].index.dayofweek < 5]])
def two(w, extra=0.0): return (1 + (2 * w.pct_change().dropna() - COST - extra).clip(lower=-0.999999)).cumprod()
def mid(w, H, L):
    hp = H[L + pd.Timedelta(days=20):L + pd.Timedelta(days=250)].idxmax(); seg = w[L + pd.Timedelta(days=20):L + pd.Timedelta(days=250)]
    return dict(day=(hp - L).days, spot=float(w[hp] / w.iloc[0]), x2=float(H[hp]), sp_day=(seg.idxmax() - L).days, sp_max=float(seg.max() / w.iloc[0]), x2sp=float(H.asof(seg.idxmax())), date=hp, vol=float(w[:hp].pct_change().std()))
rows = []
for c, pv_, lo, hi in CYC:
    L = pd.Timestamp(lo)
    for s in ["BTC"] + BIG:
        if s not in PX or PX[s].index[0] > L: continue
        w = wk(PX[s], lo, hi); m = mid(w, two(w), L); prev = PX[s][pv_:lo]; ath = float(prev.max()) if len(prev) > 200 else np.nan
        m.update(c=c, s=s, D=ath / float(w.iloc[0]), of_ath=float(w[m["date"]]) / ath, btc=float(bc.asof(m["date"]) / bc.asof(L))); rows.append(m)
F = pd.DataFrame(rows); F["rb"] = np.log(F.spot) / np.log(F.btc)
for r in F[F.s.isin(["BTC", "ETH", "SOL"])].itertuples():
    P(f"  {r.c} {r.s:4s}: {r.day:3d}일째 현물 ×{r.spot:.2f} · 2배 상품 ×{r.x2:.2f} (하루 변동폭 {r.vol:.1%}) · 그날 비트코인 ×{r.btc:.2f} · 직전 고점의 {r.of_ath:.0%} (저점은 고점 대비 {1 / r.D - 1:+.0%}) | 20 ~ 250일 현물 최고 {r.sp_day}일째 ×{r.sp_max:.2f}")
for c in ("2018", "2022"):
    m = F[(F.c == c) & (F.s != "BTC")]; P(f"  {c} 알트 {len(m)}개 가운데: {m.day.median():.0f}일째 현물 ×{m.spot.median():.2f} · 2배 상품 ×{m.x2.median():.2f} · 그날 비트코인 ×{m.btc.median():.2f} · 저점은 고점 대비 {1 / m.D.median() - 1:+.0%}")

# ---------- 3. 솔라나로 환산
P("\n== 3. 솔라나로 환산한 중간 고점 (환산 수익률 = 기울기 × 로그 수익률, 2배 상품에는 솔라나만의 흔들림만큼 더 깎음)")
def conv(sym, c, b, res):
    _, pv_, lo, hi = [x for x in CYC if x[0] == c][0]; L = pd.Timestamp(lo); w = wk(PX[sym], lo, hi); syn = np.exp(b * np.log(w / w.iloc[0])); return mid(syn, two(syn, res ** 2), L)
AN = []                                                    # (이름, 날, 솔라나 배수, 2배 배수)
m = F[(F.c == "2022") & (F.s == "SOL")].iloc[0]; AN.append(("2022 솔라나 실제", m.day, m.spot, m.x2)); P(f"  2022 솔라나 실제: {m.day}일째 ×{m.spot:.2f} · 2배 ×{m.x2:.2f}")
for nm, sym, c, bs, res in (("2018 이더리움 → 솔라나", "ETH", "2018", (1.0, B_ETH, 1.2), RES), ("2015 비트코인 → 솔라나", "BTC", "2015", (1.0, B_BTC, 1.6), RES_B), ("2018 비트코인 → 솔라나 (견줌)", "BTC", "2018", (B_BTC,), RES_B), ("2022 이더리움 → 솔라나 (견줌: 실제는 위)", "ETH", "2022", (B_ETH,), RES), ("2022 비트코인 → 솔라나 (견줌)", "BTC", "2022", (B_BTC,), RES_B)):
    for b in bs:
        m = conv(sym, c, b, res); m0 = conv(sym, c, b, 0.0); P(f"  {nm} (기울기 {b}): {m['day']}일째 ×{m['spot']:.2f} · 2배 ×{m['x2']:.2f} (솔라나만의 흔들림을 빼지 않으면 ×{m0['x2']:.2f})")
        if "견줌" not in nm and (b in (B_ETH, B_BTC) or (sym == "ETH" and b == 1.0)): AN.append((f"{nm} (기울기 {b})", m["day"], m["spot"], m["x2"]))

# ---------- 4. 알트 ↔ 비트코인 · 낙폭 깊이
P("\n== 4. 첫 상승에서 알트는 비트코인보다 더 올랐나 (중간 고점 날: 알트 오름 ÷ 비트코인 오름, 로그) · 낙폭이 깊었던 코인이 더 올랐나")
KS = []
for c in ("2018", "2022"):
    al = F[(F.c == c) & (F.s != "BTC")]; m = al[al.D.notna()]; x, y = np.log(m.D), np.log(m.spot); k = np.polyfit(x, y, 1); fit = float(np.exp(np.polyval(k, np.log(ATH["SOL"] / SOL0))))
    P(f"  {c}: 알트 오름 ÷ 비트코인 오름 가운데 {al.rb.median():.2f} (1/4 ~ 3/4: {al.rb.quantile(.25):.2f} ~ {al.rb.quantile(.75):.2f}) · 비트코인보다 더 오른 코인 {int((al.spot > al.btc).sum())}/{len(al)}"
      f" | 낙폭 깊이와의 기울기 {k[0]:.2f} (상관 {np.corrcoef(x, y)[0, 1]:.2f}, 직전 고점 자료가 있는 {len(m)}개) → 지금 솔라나만큼 빠진(고점 대비 {SOL0 / ATH['SOL'] - 1:+.0%}) 코인의 맞춘 값 ×{fit:.2f}"); KS.append(round(float(k[0]), 2))
r = F[(F.c == "2022") & (F.s == "SOL")].iloc[0]; e = F[(F.c == "2018") & (F.s == "ETH")].iloc[0]
P(f"  솔라나 2022: 중간 고점 날 비 {r.rb:.2f} (저점은 고점 대비 {1 / r.D - 1:+.0%}) · 이더리움 2018: 비 {e.rb:.2f} (저점은 고점 대비 {1 / e.D - 1:+.0%})")
P("  낙폭 깊이로 고친 솔라나 배수: " + " · ".join(f"{nm} ×{sp:.2f} → ×{sp * (ATH['SOL'] / SOL0 / d0) ** k_:.2f} (기울기 {k_})" for nm, sp, d0 in (("2022 솔라나", r.spot, r.D), ("2018 이더리움", e.spot, e.D)) for k_ in KS))

# ---------- 5. 이번에 얹은 값
P(f"\n== 5. 이번에 얹은 값 (솔라나 {SOL0:.2f} · SOLT 환산 {SOLT0:.2f} 에서)")
for nm, d_, sp, x2 in AN: P(f"  {nm}: {day(d_)} ({d_}일째) · 솔라나 {SOL0 * sp:.0f} · SOLT {SOLT0 * x2:.0f} (매수가 대비 {SOLT0 * x2 / BUY - 1:+.0%})")
for c in ("2018", "2022"):
    m = F[(F.c == c) & (F.s != "BTC")]; P(f"  {c} 알트 가운데 값 그대로: {day(m.day.median())} ({m.day.median():.0f}일째) · 솔라나 {SOL0 * m.spot.median():.0f} · SOLT {SOLT0 * m.x2.median():.0f}")
P("  비트코인 중간 고점을 거쳐서 (솔라나 = 비트코인 배수의 1.0 · 1.3 · 1.6 제곱):")
for r in F[F.s == "BTC"].itertuples():
    P(f"    {r.c}형: 비트코인 ×{r.spot:.2f} → {BTC0 * r.spot:,.0f} ({day(r.day)}) · 직전 고점의 {r.of_ath:.0%} 로 얹으면 {ATH['BTC'] * r.of_ath:,.0f} | 솔라나 " + " · ".join(f"{SOL0 * r.spot ** b:.0f}" for b in (1.0, 1.3, 1.6)))
SIG = float(sol[sol.index.dayofweek < 5]["2026-01-01":"2026-12-05"].pct_change().std())
def solt(x, days, sig): return BUY * (x / SOL_BUY) ** 2 * np.exp(-(sig ** 2 + COST) * days * 5 / 7)
P(f"  솔라나 값 × 걸린 날 → SOLT = {BUY:.0f} × (솔라나 ÷ {SOL_BUY:.0f})² × 깎임 (하루 변동폭: 올해 {SIG:.1%} · 지난 첫 상승 때 {F[(F.c == '2022') & (F.s == 'SOL')].vol.iloc[0]:.1%})")
for x in (90, 100, 110, 120, 135, 150, 230):
    P(f"    솔라나 {x}: " + " | ".join(f"{n}일 {solt(x, n, SIG):.0f} · {solt(x, n, F[(F.c == '2022') & (F.s == 'SOL')].vol.iloc[0]):.0f}" for n in (60, 90, 120, 150, 190)))

# ---------- 6. 사이클만 본 값
P("\n== 6. 사이클만 본 값 — 솔라나 2022 실제를 빼고 세 사이클 모두 환산 (2015 비트코인 → 솔라나 · 2018 · 2022 이더리움 → 솔라나)")
al = F[(F.c == "2022") & (F.s != "BTC")]; r = al[al.s == "SOL"].iloc[0]
P(f"  솔라나 2022 가 그 사이클의 다른 알트와 달랐던 정도: 저점의 고점 대비 {1 / r.D - 1:+.1%} (알트 {len(al)}개 중 {int((al.D > r.D).sum()) + 1}번째로 깊음 · 가운데 {1 / al.D.median() - 1:+.0%})"
  f" · 중간 고점 날 솔라나 오름 ÷ 비트코인 오름 {r.rb:.2f} ({len(al)}개 중 {int((al.rb > r.rb).sum()) + 1}번째 · 가운데 {al.rb.median():.2f}) · 중간 고점 {r.day}일째 (가운데 {al.day.median():.0f}일째 · 비트코인 144 · 이더리움 148일째)")
CY = {}
for nm, sym, c, bs, res in (("2015 비트코인 → 솔라나", "BTC", "2015", (B_BTC,), RES_B), ("2018 이더리움 → 솔라나", "ETH", "2018", (1.0, B_ETH), RES), ("2022 이더리움 → 솔라나", "ETH", "2022", (1.0, B_ETH), RES), ("2022 비트코인 → 솔라나 (견줌)", "BTC", "2022", (B_BTC,), RES_B)):
    for b in bs:
        m = conv(sym, c, b, res); CY[(nm, b)] = m
        P(f"  {nm} (기울기 {b}): 2배 상품 고점 {m['day']}일째 ({day(m['day'])}) 솔라나 ×{m['spot']:.2f} · 2배 ×{m['x2']:.2f} → 솔라나 {SOL0 * m['spot']:.0f} · SOLT {SOLT0 * m['x2']:.0f}"
          f" | 현물 고점 {m['sp_day']}일째 ({day(m['sp_day'])}) ×{m['sp_max']:.2f} · 그날 2배 ×{m['x2sp']:.2f} → 솔라나 {SOL0 * m['sp_max']:.0f} · SOLT {SOLT0 * m['x2sp']:.0f}")
main = [CY[("2015 비트코인 → 솔라나", B_BTC)], CY[("2018 이더리움 → 솔라나", B_ETH)], CY[("2022 이더리움 → 솔라나", B_ETH)]]
P(f"  세 사이클의 가운데: {np.median([m['day'] for m in main]):.0f}일째 ({day(np.median([m['day'] for m in main]))}) · 솔라나 ×{np.median([m['spot'] for m in main]):.2f} → {SOL0 * np.median([m['spot'] for m in main]):.0f} · 2배 ×{np.median([m['x2'] for m in main]):.2f} → SOLT {SOLT0 * np.median([m['x2'] for m in main]):.0f}")
for c in ("2018", "2022"):
    m = F[(F.c == c) & (F.s != "BTC") & (F.s != "SOL")]; P(f"  {c} 알트(솔라나 빼고 {len(m)}개) 가운데: {m.day.median():.0f}일째 ({day(m.day.median())}) 현물 ×{m.spot.median():.2f} · 2배 ×{m.x2.median():.2f} → 솔라나 {SOL0 * m.spot.median():.0f} · SOLT {SOLT0 * m.x2.median():.0f} | 중간 고점 날(일째): " + " ".join(str(int(x)) for x in sorted(m.day)))
open(os.path.join(O, "mid_peak.txt"), "w").write("\n".join(out) + "\n")
