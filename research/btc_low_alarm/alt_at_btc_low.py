# -*- coding: utf-8 -*-
"""비트코인이 예상 최저가까지 내려갈 때 알트(특히 솔라나)와 SOLT(솔라나 2배 ETF)는 얼마가 되는지 잰다.

  1) 알트가 비트코인을 따라 빠지는 비율(비트코인 1% 빠질 때 알트 몇 %) — 세 가지로 잰다
     · 비트코인 10% 이상 하락 구간(일봉 종가 지그재그)마다의 비율
     · 올해(2026) 구간만
     · 이번 급락(12월 3일)처럼 '비트코인만 빠진 날' 뒤, 비트코인이 다음 저점을 찍을 때까지의 비율
  2) 그 비율로 비트코인 목표가마다 알트 값을 낸다
  3) SOLT가 솔라나 하루 등락의 2배를 실제로 따라가는지 확인하고, 솔라나 목표가를 SOLT 값으로 옮긴다
쓰는 법: python3 alt_at_btc_low.py   (먼저 fetch_alts.py · alt_vs_btc.py 를 돌려 둔 상태여야 한다)
"""
import json, os, sys, time, urllib.request
import numpy as np, pandas as pd
import fetch_alts as fa, fetch_tv as ft

S = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(S, "data"); O = os.path.join(S, "output")
ASOF = "2026-12-03"                                     # 마감된 마지막 일봉 (한국 시간 12월 4일 09:00 마감)
TARGETS = [50000, 48700, 48000, 46000, 44000, 41400, 36700]
MAJORS = ["SOL", "ETH", "XRP", "BNB", "DOGE", "ADA", "TRX", "LINK", "AVAX", "SUI", "LTC", "BCH", "DOT", "HBAR", "XLM"]
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)

# ---------- 자료
d1 = pd.read_csv(os.path.join(D, "alts_1d.csv.gz"), parse_dates=["date"]); d1 = d1[d1.date <= ASOF]
C = d1.pivot(index="date", columns="sym", values="close")
btc = C["BTC"].dropna()

now = {}                                                 # 지금 값 (가장 최근 시간봉 종가)
for s in ["BTC"] + MAJORS:
    k = fa.klines(s, "1h", pd.Timestamp.now("UTC").tz_localize(None) - pd.Timedelta(hours=6))
    now[s] = float(k.close.iloc[-1]); tnow = k.date.iloc[-1] + pd.Timedelta(hours=1)
P(f"지금 (한국 시간 {tnow + pd.Timedelta(hours=9):%m-%d %H:%M} 무렵): 비트코인 {now['BTC']:,.0f} · 솔라나 {now['SOL']:.2f}")

# ---------- 1. 비트코인 10% 이상 하락 구간 (일봉 종가 지그재그)
def legs(s, th=0.10):
    """종가가 고점에서 th 이상 빠졌다가 저점에서 th 이상 되오르면 한 구간으로 끊는다. (고점일, 저점일) 목록."""
    res = []; hi_d = s.index[0]; hi = s.iloc[0]; lo_d = hi_d; lo = hi; down = False
    for d, v in s.items():
        if not down:
            if v > hi: hi, hi_d = v, d
            elif v <= hi * (1 - th): down = True; lo, lo_d = v, d
        else:
            if v < lo: lo, lo_d = v, d
            elif v >= lo * (1 + th): res.append((hi_d, lo_d)); down = False; hi, hi_d = v, d
    if down: res.append((hi_d, lo_d))
    return res

LALL = legs(btc); L = [(a, b) for a, b in LALL if (b - a).days <= 60]
def elast(sym, a, b):
    if sym not in C or pd.isna(C.at[a, sym]) or pd.isna(C.at[b, sym]): return np.nan
    return np.log(C.at[b, sym] / C.at[a, sym]) / np.log(btc[b] / btc[a])

P("\n== 1. 비트코인이 10% 이상 빠진 구간에서 알트는 몇 배로 빠졌나 (종가 기준, 구간 길이 60일 이하)")
P(f"  구간 수: 2017-08 이후 {len(L)} · 2021년 이후 {sum(a >= pd.Timestamp('2021-01-01') for a, b in L)} · 2026년 {sum(a >= pd.Timestamp('2026-01-01') for a, b in L)}")
E = {}
for s in MAJORS:
    e = pd.Series({a: elast(s, a, b) for a, b in L}).dropna()
    E[s] = e
    e26 = e[e.index >= "2026-01-01"]; e21 = e[e.index >= "2021-01-01"]
    P(f"  {s:5s} 구간 {len(e):3d} · 중앙 {e.median():.2f} · 아래 1/4 {e.quantile(.25):.2f} · 위 1/4 {e.quantile(.75):.2f} · 비트코인보다 덜 빠진 구간 {(e < 1).sum()}/{len(e)}"
      f" | 2021년 이후 중앙 {e21.median():.2f} ({len(e21)}) | 2026년 중앙 {e26.median():.2f} ({len(e26)})")
P("\n  2026년 구간 낱낱 (비트코인 하락률 · 솔라나 · 이더리움 · 알트 중앙값)")
for a, b in LALL:
    if b < pd.Timestamp("2026-01-01"): continue
    rr = {s: C.at[b, s] / C.at[a, s] - 1 for s in MAJORS if s in C and pd.notna(C.at[a, s]) and pd.notna(C.at[b, s])}
    P(f"    {a:%m-%d} ~ {b:%m-%d} ({(b - a).days:2d}일) 비트코인 {btc[b] / btc[a] - 1:+.1%} · 솔라나 {rr['SOL']:+.1%} · 이더리움 {rr['ETH']:+.1%} · 알트 중앙 {np.median(list(rr.values())):+.1%}"
      f" · 솔라나 비율 {elast('SOL', a, b):.2f}" + (" ← 이번 하락(진행 중)" if b == btc.index[-1] else ""))

# ---------- 1-2. 하루 단위 민감도 (최근 1년)
R = np.log(C / C.shift(1)); rb = R["BTC"]
P("\n== 1-2. 하루 등락으로 본 민감도 (최근 365일)")
for s in ["SOL", "ETH", "XRP", "BNB", "DOGE", "ADA"]:
    x = pd.concat([rb, R[s]], axis=1).dropna().iloc[-365:]; x.columns = ["b", "a"]
    beta = np.polyfit(x.b, x.a, 1)[0]; dn = x[x.b <= -0.03]; bdn = dn.a.sum() / dn.b.sum()
    P(f"  {s:5s} 전체 {beta:.2f} · 비트코인 −3% 이하인 날({len(dn)}일) {bdn:.2f} · 하루 변동폭(최근 30일) {x.a.iloc[-30:].std():.1%}")

# ---------- 1-3. '비트코인만 빠진 날' 뒤, 비트코인의 다음 저점에서 알트는
P("\n== 1-3. 비트코인만 크게 빠진 날(비트코인 −5% 이하, 알트 중앙값이 5%p 이상 덜 빠짐) 뒤 — 비트코인이 90일 안 종가 최저를 찍은 날 알트는")
alts = [c for c in C.columns if c != "BTC"]
RA = C[alts].pct_change(); med = RA.median(axis=1); cnt = RA.notna().sum(axis=1); rbp = btc.pct_change()
sim = [d for d in C.index if rbp.get(d, 0) <= -0.05 and cnt[d] >= 3 and med[d] - rbp[d] >= 0.05 and d < pd.Timestamp(ASOF)]
rows = []
for d in sim:
    w = btc[d:d + pd.Timedelta(days=90)]; t = w.idxmin(); bdrop = w[t] / btc[d] - 1
    ar = (C.loc[t, alts] / C.loc[d, alts] - 1).dropna()
    rows.append((d, t, bdrop, ar.median(), (ar < bdrop).mean(), len(ar)))
    P(f"    {d:%Y-%m-%d} → 비트코인 최저 {t:%m-%d} ({(t - d).days:2d}일 뒤) {bdrop:+.1%} · 알트 중앙 {ar.median():+.1%} ({len(ar)}종) · 비트코인보다 더 빠진 알트 {(ar < bdrop).mean():.0%}")
rr = pd.DataFrame(rows, columns=["d", "t", "b", "a", "worse", "n"]); deep = rr[rr.b <= -0.05]
P(f"  바이낸스 자료(2017-08 이후) {len(rr)}번 · 그중 비트코인이 5% 넘게 더 빠진 {len(deep)}번: 알트 중앙값이 비트코인보다 덜 빠진 {int((deep.a > deep.b).sum())}번 (2017~18년은 알트 3~4종뿐)")

# ---------- 1-4. 올해 비트코인이 새 저점을 찍을 때마다 솔라나는
P("\n== 1-4. 올해 비트코인 저점 물결마다 — 그때 솔라나 저가 (같은 날 앞뒤 하루 안)")
W = pd.read_csv(os.path.join(O, "anatomy_waves.csv"), parse_dates=["t"]); W = W[W.cy == 2026]
LO = d1.pivot(index="date", columns="sym", values="low"); prev = None
for _, w in W.iterrows():
    d = w.t.normalize(); sl = LO["SOL"][d - pd.Timedelta(days=1):d + pd.Timedelta(days=1)].min()
    s = f"    {d:%m-%d} 비트코인 {w.low:,.0f} · 솔라나 {sl:.2f}"
    if prev: s += f" | 앞 물결보다 비트코인 {w.low / prev[0] - 1:+.1%} · 솔라나 {sl / prev[1] - 1:+.1%}"
    P(s); prev = (w.low, sl)

# ---------- 2. 목표가 표
base = {s: E[s][E[s].index >= "2021-01-01"].median() for s in MAJORS}
P("\n== 2. 비트코인 목표가마다 알트 값 — 지금 값에서 출발")
P("  세 갈래: (가) 12월 3일처럼 덜 빠짐 = 비율 0.35 · (나) 평소 = 종목마다 2021년 이후 구간 중앙 · (다) 알트도 투매 = 평소 비율의 위 1/4")
sol_hi = E["SOL"][E["SOL"].index >= "2021-01-01"].quantile(.75)
P(f"  솔라나 비율: (가) 0.35 · (나) {base['SOL']:.2f} · (다) {sol_hi:.2f}")
TAB = {}
for T in TARGETS:
    f = T / now["BTC"]
    a, b, c = (now["SOL"] * f ** e for e in (0.35, base["SOL"], sol_hi)); TAB[T] = (a, b, c)
    P(f"  비트코인 {T:,} ({f - 1:+.1%}) → 솔라나 (가) {a:.1f} ({a / now['SOL'] - 1:+.0%}) · (나) {b:.1f} ({b / now['SOL'] - 1:+.0%}) · (다) {c:.1f} ({c / now['SOL'] - 1:+.0%})")
P(f"  (교차 확인) 12월 3일 저가끼리 맞춰서 재면 — 비트코인 50,855 ↔ 솔라나 62.35 에서 출발, 평소 비율: " + " · ".join(f"{T:,} → {62.35 * (T / 50855) ** base['SOL']:.1f}" for T in TARGETS))
P("\n  다른 알트 — 비트코인 46,000일 때 (나) 평소 비율, 괄호는 (가)~(다)")
f = 46000 / now["BTC"]
for s in MAJORS:
    e = E[s][E[s].index >= "2021-01-01"]
    if len(e) < 5: e = E[s]
    b = now[s] * f ** e.median(); a = now[s] * f ** 0.35; c = now[s] * f ** e.quantile(.75)
    P(f"    {s:5s} 지금 {now[s]:.4g} → {b:.4g} ({b / now[s] - 1:+.0%}) · 범위 {c:.4g} ~ {a:.4g} · 비율 {e.median():.2f}")

# ---------- 3. SOLT
P("\n== 3. SOLT (솔라나 하루 등락의 2배를 따라가는 미국 ETF)")
fn = os.path.join(D, "sol_1h.csv.gz")
h = fa.klines("SOL", "1h", "2025-03-01"); h.to_csv(fn, index=False, compression="gzip")
h = h.set_index("date").close                                    # 봉 시작 시각(UTC) → 그 봉 종가
t = pd.read_csv(os.path.join(D, "tv", "SOLT_1D.csv"), parse_dates=["date"])
t["day"] = t.date.dt.normalize()
ny = pd.DatetimeIndex(t.day).tz_localize("America/New_York") + pd.Timedelta(hours=16)   # 미국 장 마감 16:00
t["close_utc"] = ny.tz_convert("UTC").tz_localize(None)
t["sol"] = [h.get(u - pd.Timedelta(hours=1), np.nan) for u in t.close_utc]              # 마감 직전 시간봉의 종가 = 마감 시각 값
t = t.dropna(subset=["sol"]).reset_index(drop=True)
t["rs"] = t.sol.pct_change(); t["rt"] = t.close.pct_change(); x = t.dropna()
big = x[(x.rt - 2 * x.rs).abs() > 0.05]
P(f"  자료 {len(t)}일 ({t.day.iloc[0]:%Y-%m-%d} ~ {t.day.iloc[-1]:%Y-%m-%d}) · 2배에서 5%p 넘게 어긋난 날 {len(big)}일: " + ", ".join(f"{r.day:%Y-%m-%d}({r.rt - 2 * r.rs:+.0%})" for r in big.itertuples()))
x = x.drop(big.index)
sl = np.polyfit(x.rs, x.rt, 1); cor = np.corrcoef(x.rs, x.rt)[0, 1]
P(f"  하루 등락: SOLT = {sl[0]:.2f} × 솔라나 {sl[1]:+.2%} · 상관 {cor:.3f} · 어긋남(하루) 중앙 {(x.rt - 2 * x.rs).abs().median():.2%}")
# 여러 날에 걸친 하락에서 실제로 얼마였나: 솔라나가 n일 동안 10~30% 빠진 구간 (분배금 낀 구간 제외)
P("  여러 날 하락에서: 솔라나 하락률 → SOLT 실제 하락률 ÷ 단순 제곱 계산")
bad = set(big.index); DEC = {}
for n in (3, 5, 10, 20, 30):
    q = []
    for i in range(n, len(t)):
        if any(j in bad for j in range(i - n + 1, i + 1)): continue
        rs = t.sol[i] / t.sol[i - n] - 1
        if -0.30 <= rs <= -0.10: q.append((rs, t.close[i] / t.close[i - n], (1 + rs) ** 2))
    q = pd.DataFrame(q, columns=["rs", "act", "sq"]); DEC[n] = (q.act / q.sq).median()
    P(f"    {n:2d}일 구간 {len(q):3d}개 · 솔라나 중앙 {q.rs.median():+.1%} · SOLT 중앙 {q.act.median() - 1:+.1%} · 실제÷제곱 중앙 {(q.act / q.sq).median():.3f} (아래 1/4 {(q.act / q.sq).quantile(.25):.3f})")
sig = t.rs.iloc[-30:].std(); sig90 = t.rs.iloc[-90:].std()
last = t.iloc[-1]
fair = last.close * (1 + 2 * (now["SOL"] / last.sol - 1))
P(f"  마지막 종가 {last.close:.2f} ({last.day:%m-%d} 미국 마감, 그때 솔라나 {last.sol:.2f}) · 지금 솔라나 {now['SOL']:.2f} → 지금 SOLT 환산 {fair:.2f}")
P(f"  솔라나 하루 변동폭: 최근 30일 {sig:.1%} · 90일 {sig90:.1%}")
def solt(sol_t, days):                                    # 2배 상품: (솔라나 비율)² × 날수에 따른 깎임(위에서 잰 실제 값)
    return fair * (sol_t / now["SOL"]) ** 2 * DEC[days]
P("\n  비트코인 목표가 → 솔라나 → SOLT (빠르게 = 3일, 느리게 = 30일)")
for T in TARGETS:
    a, b, c = TAB[T]
    P(f"  비트코인 {T:,} → 솔라나 (가) {a:.1f} (나) {b:.1f} (다) {c:.1f} → SOLT (가) {solt(a, 3):.1f}~{solt(a, 30):.1f} · (나) {solt(b, 3):.1f}~{solt(b, 30):.1f} · (다) {solt(c, 3):.1f}~{solt(c, 30):.1f}"
      f" | (나) 10일 {solt(b, 10):.1f} (마지막 종가보다 {solt(b, 10) / last.close - 1:+.0%})")
P(f"\n  SOLT 올해 최저 종가 {t[t.day >= '2026-01-01'].close.min():.2f} ({t.loc[t[t.day >= '2026-01-01'].close.idxmin(), 'day']:%m-%d}) · 상장 뒤 최저 종가 {t.close.min():.2f} ({t.loc[t.close.idxmin(), 'day']:%Y-%m-%d})")
P(f"  솔라나 올해 최저가 {LO['SOL']['2026'].min():.2f} ({LO['SOL']['2026'].idxmin():%m-%d}) · 2022년 최저 {LO['SOL']['2022'].min():.2f} · 2023년 최저 {LO['SOL']['2023'].min():.2f}")

open(os.path.join(O, "alt_at_btc_low.txt"), "w").write("\n".join(out) + "\n")
