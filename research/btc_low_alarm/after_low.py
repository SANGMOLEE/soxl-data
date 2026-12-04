# -*- coding: utf-8 -*-
"""비트코인 42,000달러(2026-12-05 08시, 한국 시간)가 저점이었다고 놓고, 그 뒤 비트코인 · 솔라나 · SOLT 가 얼마나 오르는지 잰다.

  1) 비트코인: 과거 저점 뒤 며칠 만에 얼마나 올랐나
     · 사이클 최종 저점 (2011 · 2015 · 2018 · 2022) 과 급락 저점 (2020-03)
     · 실현가격에 닿은 직후의 첫 저점 (2014-10 · 2018-11 · 2022-06) — 지금과 같은 자리
     · 시간봉 72시간 낙폭 −25% 이상 급락의 저점 전부
  2) 솔라나: 비트코인이 저점에서 오를 때 몇 배로 올랐나 (2020-08 이후)
  3) SOLT: 솔라나 하루 등락의 2배. 실제 SOLT 로 확인하고, 과거 반등 구간에 2배 상품을 대입
  4) 비트코인 목표가 → 솔라나 → SOLT (매수가 17달러 대비)
쓰는 법: python3 after_low.py
"""
import os, sys
import numpy as np, pandas as pd
import fetch_alts as fa, anatomy_lib as al

S = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(S, "data"); O = os.path.join(S, "output")
LOW, LOW_T = 42000.0, pd.Timestamp("2026-12-04 23:00")          # 저점(UTC 봉 시작) = 한국 시간 12-05 08시
BUY = 17.00                                                      # SOLT 매수가
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
pc = lambda x: f"{x:+.0%}"

# ---------- 자료: 비트코인 일봉(2011~) · 시간봉 · 실현가격 · 솔라나 일봉/시간봉 · SOLT
now_utc = pd.Timestamp.now("UTC").tz_localize(None)
d = pd.read_csv(os.path.join(D, "daily.csv"), parse_dates=["date"]).set_index("date")[["open", "high", "low", "close"]]
k = fa.klines("BTC", "1d", "2026-10-01").set_index("date")[["open", "high", "low", "close"]]
d = pd.concat([d[d.index < k.index[0]], k]).sort_index()
cm = pd.read_csv(os.path.join(D, "cm_daily.csv"), parse_dates=["date"]).set_index("date")
rp = (cm.PriceUSD / cm.CapMVRVCur).dropna()
RP = 52426.0                                                     # 12-03 값 (Coin Metrics)
bh = fa.klines("BTC", "1h", now_utc - pd.Timedelta(days=6)).set_index("date")
sh = fa.klines("SOL", "1h", "2025-03-01"); sh.to_csv(os.path.join(D, "sol_1h.csv.gz"), index=False, compression="gzip"); sh = sh.set_index("date")
sd = fa.klines("SOL", "1d", "2020-08-01").set_index("date")[["open", "high", "low", "close"]]
bd = fa.klines("BTC", "1d", "2020-08-01").set_index("date")[["open", "high", "low", "close"]]
BTC_NOW, SOL_NOW = float(bh.close.iloc[-1]), float(sh.close.iloc[-1])
SOL_LOW = float(sh.low[LOW_T - pd.Timedelta(hours=2):].min())
kst = lambda t: t + pd.Timedelta(hours=9)
P(f"지금: 한국 시간 {kst(now_utc):%m-%d %H:%M} · 비트코인 {BTC_NOW:,.0f} (저점 {LOW:,.0f} 대비 {BTC_NOW / LOW - 1:+.1%}) · 솔라나 {SOL_NOW:.2f} (저점 {SOL_LOW:.2f} 대비 {SOL_NOW / SOL_LOW - 1:+.1%})")
P(f"실현가격 {RP:,.0f} · 저점은 실현가격보다 {LOW / RP - 1:+.1%} · 급락 직전 59,380 대비 {LOW / 59380 - 1:+.1%}")

# ---------- 1. 비트코인: 과거 저점 뒤
P("\n== 1-1. 사이클 최종 저점 뒤 (저가 기준, 그 뒤 n일째 종가 / n일 안 최고가)")
HZ = [3, 7, 14, 30, 60, 90, 180, 365]
def lowday(a, b):
    w = d.loc[a:b]; t = w.low.idxmin(); return t, float(w.low.min())
FINAL = [("2011", "2011-10-01", "2011-12-31"), ("2015", "2015-01-01", "2015-01-31"), ("2018", "2018-12-01", "2018-12-31"), ("2022", "2022-11-01", "2022-11-30"), ("2020 급락", "2020-03-01", "2020-03-31")]
FIRST = [("2014-10", "2014-10-01", "2014-10-20"), ("2018-11", "2018-11-19", "2018-11-30"), ("2022-06", "2022-06-10", "2022-06-30")]
def fwd(t, lo):
    r = {}
    for n in HZ:
        w = d.loc[t:t + pd.Timedelta(days=n)]
        r[n] = (w.close.iloc[-1] / lo - 1, w.high.max() / lo - 1) if (d.index[-1] - t).days >= n else (np.nan, np.nan)
    return r
T1 = {}
P("  " + "저점".ljust(22) + "".join(f"{n}일".rjust(14) for n in HZ))
for nm, a, b in FINAL:
    t, lo = lowday(a, b); r = fwd(t, lo)
    if nm != "2011": T1[nm] = r
    rr = rp.get(t, np.nan)
    P(f"  {nm} {t:%Y-%m-%d} {lo:,.0f}".ljust(24) + "".join(f"{pc(r[n][0])}/{pc(r[n][1])}".rjust(14) for n in HZ) + f"   저점÷실현가격 {lo / rr:.2f}")
    # 실현가격을 종가로 되찾은 날
    after = d.close[t:]; r2 = rp.reindex(after.index, method="ffill"); up = after[after > r2]
    if len(up): P(f"      실현가격을 종가로 되찾은 날 {up.index[0]:%Y-%m-%d} ({(up.index[0] - t).days}일 뒤, 저점 대비 {up.iloc[0] / lo - 1:+.0%})")
P("  ── 가운데 값(2015년 이후 네 번): " + "".join(f"{pc(np.median([T1[k][n][0] for k in T1]))}/{pc(np.median([T1[k][n][1] for k in T1]))}".rjust(14) for n in HZ))
P("  ── 가장 약한 값     : " + "".join(f"{pc(min(T1[k][n][0] for k in T1))}/{pc(min(T1[k][n][1] for k in T1))}".rjust(14) for n in HZ))
P(f"  → 42,000 에 대입 (종가 가운데 값): " + " · ".join(f"{n}일 {LOW * (1 + np.median([T1[k][n][0] for k in T1])):,.0f}" for n in HZ))
P(f"  → 42,000 에 대입 (가장 약한 값) : " + " · ".join(f"{n}일 {LOW * (1 + min(T1[k][n][0] for k in T1)):,.0f}" for n in HZ))

P("\n== 1-2. 실현가격에 닿은 직후의 첫 저점 뒤 — 지금과 같은 자리 (첫 저점 → 되오름 고점 → 다음 저점)")
F2 = []
for nm, a, b in FIRST:
    t, lo = lowday(a, b)
    nxt = d.low[t + pd.Timedelta(days=1):t + pd.Timedelta(days=400)]
    brk = nxt[nxt < lo].index[0]                                   # 첫 저점이 깨진 날
    pk = d.high[t:brk]; pt = pk.idxmax(); ph = float(pk.max())
    fin_t = d.low[brk:brk + pd.Timedelta(days=200)].idxmin(); fin = float(d.low[fin_t])
    rr = float(rp.get(t)); rrp = float(rp.get(pt))
    F2.append((nm, t, lo, pt, ph, brk, fin_t, fin, rr, rrp))
    r = fwd(t, lo)
    P(f"  {nm}: 첫 저점 {t:%Y-%m-%d} {lo:,.0f} (실현가격 대비 {lo / rr - 1:+.0%}) → 고점 {pt:%Y-%m-%d} {ph:,.0f} ({ph / lo - 1:+.0%}, {(pt - t).days}일, 실현가격 대비 {ph / rrp - 1:+.0%})"
      f" → 첫 저점 깨짐 {brk:%Y-%m-%d} ({(brk - t).days}일 뒤) → 최종 저점 {fin_t:%Y-%m-%d} {fin:,.0f} (첫 저점 대비 {fin / lo - 1:+.0%})")
    P("      n일째 종가/n일 안 최고: " + " · ".join(f"{n}일 {pc(r[n][0])}/{pc(r[n][1])}" for n in HZ[:6]))
P(f"  → 42,000 에 대입: 되오름 고점 " + " · ".join(f"{LOW * (x[4] / x[2]):,.0f}({x[0]}식)" for x in F2) + " | 그 뒤 최종 저점 " + " · ".join(f"{LOW * (x[7] / x[2]):,.0f}" for x in F2))

P("\n== 1-3. 72시간 −25% 이상 급락의 저점 뒤 (시간봉, 2011~) — 급락마다 가장 낮은 저가에서")
h = al.load_hourly()
ev = h[h.dd72 <= -0.25]; grp = (ev.index.to_series().diff() > pd.Timedelta(days=21)).cumsum()
rows = []
for g, e in ev.groupby(grp.values):
    a = e.index[0]; w = h.loc[a:e.index[-1] + pd.Timedelta(days=7)]; t = w.low.idxmin(); lo = float(w.low.min())
    if t >= pd.Timestamp("2026-11-01"): continue
    f = {}
    for n in (3, 7, 14, 30, 60, 90):
        ww = h.loc[t:t + pd.Timedelta(days=n)]; f[n] = (ww.close.iloc[-1] / lo - 1, ww.high.max() / lo - 1, ww.low.min() / lo - 1)
    nl = h.low[t + pd.Timedelta(hours=1):t + pd.Timedelta(days=365)]; nb = nl[nl < lo]
    rows.append(dict(t=t, lo=lo, rpx=lo / h.rp.get(t, np.nan), dd=float(e.dd72.min()), brk=(nb.index[0] - t).days if len(nb) else np.nan, **{f"c{n}": f[n][0] for n in f}, **{f"m{n}": f[n][1] for n in f}))
R = pd.DataFrame(rows)
P("  저점(한국 시간)        저가   ÷실현가격  72시간낙폭 |  n일째 종가:  3일   7일  14일  30일  60일  90일 | 30일 안 최고 | 저점이 깨진 날")
for r in R.itertuples():
    P(f"  {kst(r.t):%Y-%m-%d %H시} {r.lo:>9,.0f}   {r.rpx:5.2f}     {r.dd:+.0%}   |            " + " ".join(f"{pc(getattr(r, f'c{n}')):>5}" for n in (3, 7, 14, 30, 60, 90)) + f" |   {pc(r.m30):>5}     | " + (f"{r.brk:.0f}일 뒤" if pd.notna(r.brk) else "안 깨짐(1년)"))
for lab, q in (("2014년 이후", R[R.t >= "2014-01-01"]), ("2017년 이후", R[R.t >= "2017-01-01"]), ("실현가격 1.1배 아래에서 난 급락", R[R.rpx < 1.1])):
    P(f"  [{lab} {len(q)}건] 1년 안에 저점이 깨진 것 {int(q.brk.notna().sum())}건")
    P("      n일째 종가 가운데: " + " · ".join(f"{n}일 {pc(q[f'c{n}'].median())}" for n in (3, 7, 14, 30, 60, 90)) + " | 가장 약한: " + " · ".join(f"{n}일 {pc(q[f'c{n}'].min())}" for n in (3, 7, 14, 30, 60, 90)))
    P("      n일 안 최고 가운데: " + " · ".join(f"{n}일 {pc(q[f'm{n}'].median())}" for n in (3, 7, 14, 30, 60, 90)) + " | 가장 약한: " + " · ".join(f"{n}일 {pc(q[f'm{n}'].min())}" for n in (3, 7, 14, 30, 60, 90)))
CR = R[R.t >= "2014-01-01"]
P("  → 42,000 에 대입 (2014년 이후 종가 가운데): " + " · ".join(f"{n}일 {LOW * (1 + CR[f'c{n}'].median()):,.0f}" for n in (3, 7, 14, 30, 60, 90)))
P("  → 42,000 에 대입 (2014년 이후 n일 안 최고 가운데): " + " · ".join(f"{n}일 {LOW * (1 + CR[f'm{n}'].median()):,.0f}" for n in (3, 7, 14, 30, 60, 90)))
P("  → 42,000 에 대입 (2014년 이후 n일 안 최고, 가장 약한): " + " · ".join(f"{n}일 {LOW * (1 + CR[f'm{n}'].min()):,.0f}" for n in (3, 7, 14, 30, 60, 90)))

# ---------- 2. 솔라나: 비트코인이 저점에서 오를 때
P("\n== 2. 비트코인이 저점에서 오를 때 솔라나는 몇 배로 올랐나 (2020-08 이후, 일봉 종가)")
b = bd.close; s = sd.close.reindex(b.index)
def zz(sr, th):
    """종가 지그재그: (저점일, 고점일) 상승 구간과 그 앞 하락 폭."""
    res = []; hi = lo = sr.iloc[0]; hi_d = lo_d = sr.index[0]; mode = 0; prev_hi = hi
    for t, v in sr.items():
        if mode <= 0:                                   # 저점 찾는 중
            if v < lo: lo, lo_d = v, t
            if v >= lo * (1 + th): mode = 1; up_a = lo_d; up_lo = lo; drop = lo / prev_hi - 1; hi, hi_d = v, t
        else:
            if v > hi: hi, hi_d = v, t
            if v <= hi * (1 - th): res.append((up_a, hi_d, drop)); mode = 0; prev_hi = hi; lo, lo_d = v, t
    if mode == 1: res.append((up_a, hi_d, drop))
    return res
UP = [(a, c, dr) for a, c, dr in zz(b, 0.10) if pd.notna(s.get(a)) and pd.notna(s.get(c))]
E = []
for a, c, dr in UP:
    rb = b[c] / b[a] - 1; rs = s[c] / s[a] - 1
    E.append(dict(a=a, c=c, days=(c - a).days, pre=dr, rb=rb, rs=rs, e=np.log(1 + rs) / np.log(1 + rb)))
E = pd.DataFrame(E)
P("  저점일 → 고점일 (일수) · 앞선 하락 · 비트코인 · 솔라나 · 배율")
for r in E.itertuples():
    P(f"  {r.a:%Y-%m-%d} → {r.c:%Y-%m-%d} ({r.days:3d}일) · 앞선 하락 {r.pre:+.0%} · 비트코인 {r.rb:+.0%} · 솔라나 {r.rs:+.0%} · 배율 {r.e:.2f}")
def st(q, lab):
    P(f"  [{lab} {len(q)}구간] 배율 가운데 {q.e.median():.2f} · 1/4~3/4 {q.e.quantile(.25):.2f}~{q.e.quantile(.75):.2f} · 최저 {q.e.min():.2f} · 최고 {q.e.max():.2f}")
    return q.e.quantile(.25), q.e.median(), q.e.quantile(.75)
st(E, "전부"); st(E[E.a >= "2022-01-01"], "2022년 이후"); st(E[E.a >= "2024-01-01"], "2024년 이후")
q1, q2, q3 = st(E[E.pre <= -0.20], "20% 이상 빠진 뒤의 반등")
# 고정 기간: 20% 이상 빠진 저점에서 n일 뒤
P("  20% 이상 빠진 저점에서 n일 뒤 (비트코인 / 솔라나 / 솔라나 2배 상품 대입):")
wk = b.index[b.index.dayofweek < 5]                                 # 평일 종가로만 2배 굴림 (주말은 금→월 한 번)
s_w = s.reindex(wk).dropna(); lev = (1 + 2 * s_w.pct_change().fillna(0)).clip(lower=0)
FX = {}
for r in E[E.pre <= -0.20].itertuples():
    line = f"    {r.a:%Y-%m-%d}: "
    for n in (7, 14, 30, 60, 90):
        t2 = r.a + pd.Timedelta(days=n)
        if t2 > b.index[-1]: continue
        seg = lev[(lev.index > r.a) & (lev.index <= t2)]; x2 = float(seg.prod()) - 1
        rb = b[:t2].iloc[-1] / b[r.a] - 1; rs = s[:t2].iloc[-1] / s[r.a] - 1
        FX.setdefault(n, []).append((rb, rs, x2)); line += f"{n}일 {pc(rb)}/{pc(rs)}/{pc(x2)}  "
    P(line)
for n in FX:
    a = np.array(FX[n]); P(f"    ── {n}일 가운데 값: 비트코인 {pc(np.median(a[:, 0]))} · 솔라나 {pc(np.median(a[:, 1]))} · 2배 상품 {pc(np.median(a[:, 2]))} (솔라나가 오른 비율 {np.mean(a[:, 1] > 0):.0%})")

# 급락 저점에 맞춘 비교: 비트코인 72시간 −20% 이상 급락의 저점 ↔ 그 앞뒤 12시간 안 솔라나 저가 (시간봉)
P("\n== 2-2. 비트코인 급락(72시간 −20% 이상) 저점 뒤: 비트코인 / 솔라나 (각자의 저가에서, n일째 종가)")
fn = os.path.join(D, "sol_1h_full.csv.gz")
if os.path.exists(fn): sf = pd.read_csv(fn, parse_dates=["date"])
else: sf = fa.klines("SOL", "1h", "2020-08-11"); sf.to_csv(fn, index=False, compression="gzip")
sf = sf.set_index("date"); sf = pd.concat([sf[sf.index < sh.index[0]], sh]).sort_index()
ev2 = h[(h.dd72 <= -0.20) & (h.index >= "2020-09-01")]; g2 = (ev2.index.to_series().diff() > pd.Timedelta(days=21)).cumsum()
M = []
for g, e in ev2.groupby(g2.values):
    w = h.loc[e.index[0]:e.index[-1] + pd.Timedelta(days=7)]; tb = w.low.idxmin(); lb = float(w.low.min())
    if tb >= pd.Timestamp("2026-11-01"): continue
    ws = sf.low[tb - pd.Timedelta(hours=12):tb + pd.Timedelta(hours=12)]
    if ws.empty: continue
    ts = ws.idxmin(); ls = float(ws.min()); row = dict(t=tb, lb=lb, ls=ls, rpx=lb / h.rp.get(tb, np.nan))
    for n in (3, 7, 14, 30, 60, 90):
        cb = h.close[:tb + pd.Timedelta(days=n)].iloc[-1]; cs = sf.close[:ts + pd.Timedelta(days=n)].iloc[-1]
        row[f"b{n}"] = cb / lb - 1; row[f"s{n}"] = cs / ls - 1
        row[f"mb{n}"] = h.high[tb:tb + pd.Timedelta(days=n)].max() / lb - 1; row[f"ms{n}"] = sf.high[ts:ts + pd.Timedelta(days=n)].max() / ls - 1
    M.append(row)
M = pd.DataFrame(M)
P("  저점(한국 시간)     비트코인 저가 · 솔라나 저가 |   3일          7일          14일         30일         60일         90일    | 30일 안 최고")
for r in M.itertuples():
    P(f"  {kst(r.t):%Y-%m-%d %H시} {r.lb:>8,.0f} · {r.ls:>7.2f} | " + " ".join(f"{pc(getattr(r, f'b{n}')):>5}/{pc(getattr(r, f's{n}')):<6}" for n in (3, 7, 14, 30, 60, 90)) + f" | {pc(r.mb30)}/{pc(r.ms30)}")
EL = {}
for n in (3, 7, 14, 30, 60, 90):
    q = M[(M[f"b{n}"] > 0.03)]; el = np.log(1 + q[f"s{n}"]) / np.log(1 + q[f"b{n}"]); EL[n] = el
P(f"  [{len(M)}건] 가운데 값: " + " · ".join(f"{n}일 비트코인 {pc(M[f'b{n}'].median())} 솔라나 {pc(M[f's{n}'].median())}" for n in (3, 7, 14, 30, 60, 90)))
P("  솔라나 배율(비트코인이 3% 넘게 오른 경우만): " + " · ".join(f"{n}일 {EL[n].median():.2f} ({EL[n].quantile(.25):.2f}~{EL[n].quantile(.75):.2f}, {len(EL[n])}건)" for n in EL))
P(f"  30일 안 최고가 기준: 비트코인 가운데 {pc(M.mb30.median())} · 솔라나 가운데 {pc(M.ms30.median())} · 배율 가운데 {(np.log(1 + M.ms30) / np.log(1 + M.mb30)).median():.2f} ({(np.log(1 + M.ms30) / np.log(1 + M.mb30)).quantile(.25):.2f}~{(np.log(1 + M.ms30) / np.log(1 + M.mb30)).quantile(.75):.2f})")
P(f"  솔라나가 비트코인보다 더 오른 비율: " + " · ".join(f"{n}일 {np.mean(M[f's{n}'] > M[f'b{n}']):.0%}" for n in (3, 7, 14, 30, 60, 90)))

# 이번 급락에서의 배율
s0 = float(sh.close.get(pd.Timestamp("2026-12-02 23:00"))); b0 = 58934.83
P(f"  이번: 급락 직전(12-03 09시) 비트코인 {b0:,.0f} · 솔라나 {s0:.2f} → 저점 {LOW:,.0f} · {SOL_LOW:.2f}: 비트코인 {LOW / b0 - 1:+.1%} · 솔라나 {SOL_LOW / s0 - 1:+.1%} · 배율 {np.log(SOL_LOW / s0) / np.log(LOW / b0):.2f}")
P(f"        저점 → 지금: 비트코인 {BTC_NOW / LOW - 1:+.1%} · 솔라나 {SOL_NOW / SOL_LOW - 1:+.1%} · 배율 {np.log(SOL_NOW / SOL_LOW) / np.log(BTC_NOW / LOW):.2f}")

# ---------- 3. SOLT
P("\n== 3. SOLT (솔라나 하루 등락의 2배)")
t = pd.read_csv(os.path.join(D, "tv", "SOLT_1D.csv"), parse_dates=["date"]); t["day"] = t.date.dt.normalize()
ny = pd.DatetimeIndex(t.day).tz_localize("America/New_York") + pd.Timedelta(hours=16)
t["close_utc"] = ny.tz_convert("UTC").tz_localize(None)
t["sol"] = [sh.close.get(u - pd.Timedelta(hours=1), np.nan) for u in t.close_utc]
t = t.dropna(subset=["sol"]).reset_index(drop=True); t["rs"] = t.sol.pct_change(); t["rt"] = t.close.pct_change()
x = t.dropna(); big = x[(x.rt - 2 * x.rs).abs() > 0.05]; x = x.drop(big.index)
drag = float((x.rt - 2 * x.rs).mean())
P(f"  실제 SOLT {len(t)}일: 하루 등락 = 솔라나의 {np.polyfit(x.rs, x.rt, 1)[0]:.2f}배 · 상관 {np.corrcoef(x.rs, x.rt)[0, 1]:.3f} · 하루 평균 비용 {drag:+.3%} (한 해 {drag * 252:+.1%})")
bad = set(big.index)
P("  솔라나가 n일 동안 오른 구간에서: SOLT 실제 값 ÷ (솔라나 비율의 제곱)")
DEC = {}
for n in (3, 5, 10, 20, 30, 60, 90):
    q = []
    for i in range(n, len(t)):
        if any(j in bad for j in range(i - n + 1, i + 1)): continue
        r_ = t.sol[i] / t.sol[i - n] - 1
        if r_ >= 0.10: q.append((r_, t.close[i] / t.close[i - n], (1 + r_) ** 2))
    q = pd.DataFrame(q, columns=["rs", "act", "sq"])
    if len(q): DEC[n] = float((q.act / q.sq).median()); P(f"    {n:2d}일 {len(q):3d}구간 · 솔라나 가운데 {q.rs.median():+.0%} · SOLT 가운데 {q.act.median() - 1:+.0%} · 실제÷제곱 가운데 {DEC[n]:.3f} (아래 1/4 {(q.act / q.sq).quantile(.25):.3f})")
last = t.iloc[-1]
FAIR = last.close * (1 + 2 * (SOL_NOW / last.sol - 1))
SOL_BUY = last.sol * (1 + (BUY / last.close - 1) / 2)
a30 = pd.read_csv(os.path.join(D, "tv", "SOLT_30m.csv"), parse_dates=["date"]) if os.path.exists(os.path.join(D, "tv", "SOLT_30m.csv")) else None
P(f"  마지막 정규장 종가 {last.close:.2f} ({last.day:%m-%d} 미국 마감 = 한국 시간 12-05 06:00, 그때 솔라나 {last.sol:.2f})")
if a30 is not None: P(f"  장 마감 뒤 거래: 최저 {a30[a30.date > last.close_utc].low.min():.2f} · 마지막 {a30.close.iloc[-1]:.2f} (한국 시간 {kst(a30.date.iloc[-1]):%m-%d %H:%M} 봉)")
P(f"  지금 솔라나 {SOL_NOW:.2f} → SOLT 환산 {FAIR:.2f} (매수가 {BUY:.2f} 대비 {FAIR / BUY - 1:+.1%})")
P(f"  매수가 {BUY:.2f} 과 같은 솔라나 값: {SOL_BUY:.1f} (월요일 미국 마감 때 솔라나가 이 값이면 본전)")
sig30 = float(t.rs.iloc[-30:].std()); P(f"  솔라나 하루 변동폭(미국 마감 기준): 최근 30일 {sig30:.1%} · 90일 {float(t.rs.iloc[-90:].std()):.1%}")

# ---------- 4. 목표가 표
EW, EM, ES = 0.9, 1.3, 1.9
P(f"\n== 4. 비트코인 목표가 → 솔라나 → SOLT (저점 {LOW:,.0f} ↔ 솔라나 {SOL_LOW:.2f} 에서, 솔라나 배율 세 갈래 {EW} · {EM} · {ES})")
P(f"  배율 근거: {EW} = 이번 급락 때 빠진 비율 그대로 되돌림 · {EM} = 평소 반등(45구간 가운데 1.2)과 이번 저점 뒤 지금까지({np.log(SOL_NOW / SOL_LOW) / np.log(BTC_NOW / LOW):.2f}) · {ES} = 급락 저점 직후 30일 안 최고가 기준(12건 가운데)")
P(f"  SOLT = 지금 환산 {FAIR:.2f} × (솔라나 비율)² × 날수에 따른 깎임 (10일 {DEC[10]:.3f} · 30일 {DEC[30]:.3f} · 60일 {DEC[60]:.3f} · 90일 {DEC.get(90, float("nan")):.3f})")
def solt(sol_t, days): return FAIR * (sol_t / SOL_NOW) ** 2 * DEC.get(days, 1.0)
TG = [(46000, ""), (48000, ""), (50000, ""), (52400, "실현가격"), (55000, ""), (57000, ""), (59400, "급락 직전"), (63000, ""), (65000, ""), (70000, "")]
for T, note in TG:
    ss = [SOL_LOW * (T / LOW) ** e for e in (EW, EM, ES)]
    P(f"  비트코인 {T:,} ({T / LOW - 1:+.0%}){(' ' + note) if note else ''} → 솔라나 {ss[0]:.1f} · {ss[1]:.1f} · {ss[2]:.1f}"
      f" → SOLT 10일 {solt(ss[0], 10):.1f} · {solt(ss[1], 10):.1f} · {solt(ss[2], 10):.1f} ({solt(ss[1], 10) / BUY - 1:+.0%}) | 30일 {solt(ss[0], 30):.1f} · {solt(ss[1], 30):.1f} · {solt(ss[2], 30):.1f} ({solt(ss[1], 30) / BUY - 1:+.0%}) | 60일 {solt(ss[0], 60):.1f} · {solt(ss[1], 60):.1f} · {solt(ss[2], 60):.1f} ({solt(ss[1], 60) / BUY - 1:+.0%})")
P("  본전(17.00)이 되는 솔라나 값: " + f"월요일 미국 마감 {SOL_BUY:.1f}" + " · " + " · ".join(f"{n}일 뒤 {SOL_NOW * np.sqrt(BUY / (FAIR * DEC[n])):.1f}" for n in (10, 30, 60))
  + f" | 비트코인으로는 (배율 {EM}) " + " · ".join(f"{lab} {LOW * (x / SOL_LOW) ** (1 / EM):,.0f}" for lab, x in [("월요일", SOL_BUY)] + [(f"{n}일", SOL_NOW * np.sqrt(BUY / (FAIR * DEC[n]))) for n in (10, 30, 60)]))
P("\n  기간별 한가운데 길 (비트코인 = 급락 저점 21건의 n일째 종가 가운데 → 솔라나 세 갈래 → SOLT, 깎임은 그 기간 값)")
for n, dn in ((7, 10), (14, 10), (30, 30), (60, 60), (90, 90)):
    T = LOW * (1 + CR[f"c{n}"].median()); Tw = LOW * (1 + CR[f"m{n}"].min()); ss = [SOL_LOW * (T / LOW) ** e for e in (EW, EM, ES)]; sw = SOL_LOW * (Tw / LOW) ** EM
    P(f"  {n}일 뒤: 비트코인 {T:,.0f} → 솔라나 {ss[0]:.1f} · {ss[1]:.1f} · {ss[2]:.1f} → SOLT {solt(ss[0], dn):.1f} · {solt(ss[1], dn):.1f} · {solt(ss[2], dn):.1f} ({solt(ss[1], dn) / BUY - 1:+.0%})"
      f" | 약할 때(그 기간 최고가가 가장 낮았던 경우) 비트코인 {Tw:,.0f} → 솔라나 {sw:.1f} → SOLT {solt(sw, dn):.1f} ({solt(sw, dn) / BUY - 1:+.0%})")
P("\n  42,000 이 저점이 아닐 때 (하락 배율 1.35, 앞선 연구 · 10일 기준):")
for T in (42000, 39500, 36900, 36300, 30000, 23300):
    st_ = SOL_NOW * (T / BTC_NOW) ** 1.35
    P(f"  비트코인 {T:,} → 솔라나 {st_:.1f} → SOLT {solt(st_, 10):.1f} ({solt(st_, 10) / BUY - 1:+.0%})")

open(os.path.join(O, "after_low.txt"), "w").write("\n".join(out) + "\n")
