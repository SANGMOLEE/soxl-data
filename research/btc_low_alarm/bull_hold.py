# -*- coding: utf-8 -*-
"""'상승장에만 잘 들고 있으면 규칙보다 낫다'를 검증한다.

저점 날 종가에 2배 상품을 사서 그대로 든 값(H)과 15번 규칙(비트코인 100일선 위 + 그 코인 10일선이 30일선 위)의 값(R)을 같은 날짜에서 견준다.
1. 솔라나 2배 2022 → 2026: 날짜별 H · R
2. 코인 · 사이클별: 가장 높았던 때의 H, 그날의 R, 파는 때가 어긋나면 H가 얼마나 줄었나
3. 저점 뒤 N일째에 한 번 파는 방법
4. 저점에서 사서 들고 가다가 느린 신호(50주선 등)로 내리는 방법
5. 저점 뒤 첫 1년: 2배 상품의 n일째 값 (언제 가장 높았고 언제부터 녹았나)
6. 첫 상승의 끝과 그 뒤 녹은 폭
7. 저점 뒤 N일까지는 신호와 상관없이 들고, 그 뒤부터 규칙을 따르면
8. 첫 상승에서 고점 대비 일정 폭 내리면 팔고, 그 뒤부터 규칙을 따르면
섞은 값 = 저점 날 종가에 사서 규칙의 첫 매수 신호까지 들고, 그 뒤로는 규칙대로 사고판 값.
쓰는 법: python3 bull_hold.py   → output/bull_hold.txt
"""
import os
import numpy as np, pandas as pd
import fetch_alts as fa

S = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(S, "data"); O = os.path.join(S, "output")
COST, FEE = 0.00073, 0.0025
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
today = pd.Timestamp.now("UTC").tz_localize(None).normalize()
def fresh(sym, old):
    n = fa.klines(sym, "1d", "2026-10-01").set_index("date").close; n = n[n.index < today]; return pd.concat([old[old.index < n.index[0]], n])
bc = fresh("BTC", pd.read_csv(os.path.join(D, "daily.csv"), parse_dates=["date"]).set_index("date").close)
a = pd.read_csv(os.path.join(D, "alts_1d.csv.gz"), parse_dates=["date"]); C = a.pivot(index="date", columns="sym", values="close").iloc[:-1]
PX = {s: C[s].dropna() for s in C.columns if s != "BTC"}
for s in ("SOL", "ETH"): PX[s] = fresh(s, PX[s])
PX["BTC"] = bc
BIG = ["ETH", "BNB", "XRP", "SOL", "DOGE", "ADA", "TRX", "LINK", "AVAX", "LTC", "BCH", "DOT", "XLM", "ATOM", "ETC", "NEO", "EOS", "XMR", "ZEC", "UNI", "NEAR", "FIL", "AAVE", "HBAR", "VET", "ALGO"]
CYC = [("2015", "2015-01-14", "2018-12-15"), ("2018", "2018-12-15", "2022-11-21"), ("2022", "2022-11-21", "2026-12-04")]
TOP = {c: bc[lo:hi].idxmax() for c, lo, hi in CYC}        # 그 사이클 비트코인 종가 고점 날
m100 = bc.rolling(100).mean()

def book(sym, lo, hi):
    """저점 날 종가부터: H 그냥 든 값 · R 규칙 값 · Y 섞은 값(저점에서 사서 규칙의 첫 매도까지 들고, 그 뒤 규칙)."""
    px = PX[sym]; w = px[px.index.dayofweek < 5][lo:hi]; r = w.pct_change().dropna(); lr = (2 * r - COST).clip(lower=-0.999999)
    sg = ((bc > m100).reindex(bc.index) & (px.rolling(10).mean() > px.rolling(30).mean()).reindex(bc.index).fillna(False))
    pos = sg.shift(1).reindex(w.index).ffill().shift(1).reindex(r.index).fillna(False).astype(bool)
    def eq(p):
        sw = p.astype(int).diff().abs(); sw.iloc[0] = int(p.iloc[0]); return ((1 + lr * p) * (1 - FEE) ** sw).cumprod()
    first_on = pos.idxmax() if pos.any() else None; y = pos.copy()
    if first_on is not None: y[:first_on] = True
    return dict(H=(1 + lr).cumprod(), R=eq(pos), Y=eq(y), lr=lr, w=w, pos=pos)

P("== 1. 솔라나 2배, 2022-11-21 비트코인 저점 날 종가에 샀을 때 — 그냥 든 값 ↔ 규칙 ↔ 섞은 값")
b = book("SOL", "2022-11-21", "2026-12-04"); H, R, Y = b["H"], b["R"], b["Y"]
for d in ("2023-03-31", "2023-06-30", "2023-09-29", "2023-12-29", "2024-03-18", "2024-06-28", "2024-08-05", "2024-09-30", "2024-11-22", "2025-01-17", "2025-04-08", "2025-06-30", "2025-10-06", "2026-06-10", "2026-09-25", "2026-12-04"):
    k = H.index[H.index.get_indexer([pd.Timestamp(d)], method="ffill")[0]]; P(f"  {k.date()} (저점 {(k - pd.Timestamp('2022-11-21')).days}일째): 솔라나 {b['w'][k]:6.1f} · 그냥 든 값 {H[k]:5.1f}배 · 규칙 {R[k]:5.1f}배 · 섞은 값 {Y[k]:5.1f}배")
P(f"  가장 높았던 때: 그냥 든 값 {H.max():.1f}배 ({H.idxmax().date()}) · 규칙 {R.max():.1f}배 ({R.idxmax().date()}) · 섞은 값 {Y.max():.1f}배 ({Y.idxmax().date()})")
bull = H[:TOP["2022"]]; P(f"  비트코인 고점({TOP['2022'].date()})까지 {len(bull)}일 가운데 그냥 든 값이 규칙보다 높았던 날 {(bull > R[:TOP['2022']]).mean():.0%} · 섞은 값보다 높았던 날 {(bull > Y[:TOP['2022']]).mean():.0%}")
pk = H.idxmax(); P("  파는 때가 어긋나면 (그냥 든 값의 고점 기준): " + " · ".join(f"{n:+d}일 {H[H.index[min(max(H.index.get_loc(pk) + n * 5 // 7, 0), len(H) - 1)]]:.1f}배" for n in (-90, -60, -30, -14, 0, 14, 30, 60, 90, 120, 180)))

P("\n== 2. 코인 · 사이클별 (저점 날 종가 매수): 그냥 든 값의 고점 ↔ 그날 규칙 · 섞은 값, 고점 ±30 · ±60일에 판 값, 비트코인 고점 날에 판 값")
rows = []
for c, lo, hi in CYC:
    for s in ["BTC"] + BIG:
        if s not in PX or PX[s].index[0] > pd.Timestamp(lo): continue
        b = book(s, lo, hi); H, R, Y = b["H"], b["R"], b["Y"]; pk = H.idxmax(); i = H.index.get_loc(pk); g = lambda n: float(H.iloc[min(max(i + n * 5 // 7, 0), len(H) - 1)])
        t = H.index[H.index.get_indexer([TOP[c]], method="ffill")[0]]; bull = H[:t]
        rows.append(dict(c=c, s=s, hmax=float(H.max()), day=(pk - pd.Timestamp(lo)).days, r_at=float(R[pk]), y_at=float(Y[pk]), rmax=float(R.max()), ymax=float(Y.max()), m30=g(-30), p30=g(30), m60=g(-60), p60=g(60), p90=g(90),
                         h_top=float(H[t]), r_top=float(R[t]), y_top=float(Y[t]), share=float((bull > R[:t]).mean()), share_y=float((bull > Y[:t]).mean()), r_end=float(R.iloc[-1]), y_end=float(Y.iloc[-1]), h_end=float(H.iloc[-1])))
T = pd.DataFrame(rows)
for r in T[T.s.isin(["BTC", "ETH", "SOL", "XRP", "DOGE", "BNB"])].itertuples():
    P(f"  {r.c} {r.s:4s}: 고점 {r.hmax:7.1f}배 (저점 {r.day}일째) · 그날 규칙 {r.r_at:6.1f} · 섞은 값 {r.y_at:6.1f} | −60일 {r.m60:6.1f} · −30일 {r.m30:6.1f} · +30일 {r.p30:6.1f} · +60일 {r.p60:6.1f} · +90일 {r.p90:6.1f} | 비트코인 고점 날: 든 값 {r.h_top:6.1f} · 규칙 {r.r_top:6.1f} · 섞은 값 {r.y_top:6.1f} | 끝: 든 값 {r.h_end:.2f} · 규칙 {r.r_end:.1f} · 섞은 값 {r.y_end:.1f} | 든 값 > 규칙인 날 {r.share:.0%}")
for c in ("2018", "2022"):
    m = T[T.c == c]; md = lambda k: m[k].median()
    P(f"  {c} 사이클 코인 {len(m)}개 가운데 값: 고점 {md('hmax'):.1f}배 (저점 {md('day'):.0f}일째) · 그날 규칙 {md('r_at'):.1f} · 섞은 값 {md('y_at'):.1f} | −60일 {md('m60'):.1f} · −30일 {md('m30'):.1f} · +30일 {md('p30'):.1f} · +60일 {md('p60'):.1f} · +90일 {md('p90'):.1f} | 비트코인 고점 날: 든 값 {md('h_top'):.1f} · 규칙 {md('r_top'):.1f} · 섞은 값 {md('y_top'):.1f} | 끝: 든 값 {md('h_end'):.2f} · 규칙 {md('r_end'):.1f} · 섞은 값 {md('y_end'):.1f}")
    P(f"     고점 날 든 값 > 규칙 {int((m.hmax > m.r_at).sum())}/{len(m)} · +30일에 팔면 {int((m.p30 > m.r_at).sum())}/{len(m)} · +60일 {int((m.p60 > m.r_at).sum())}/{len(m)} · +90일 {int((m.p90 > m.r_at).sum())}/{len(m)} · 비트코인 고점 날 든 값 > 규칙 {int((m.h_top > m.r_top).sum())}/{len(m)} · 든 값 > 섞은 값 {int((m.h_top > m.y_top).sum())}/{len(m)}")

LOHI = {c: (lo, hi) for c, lo, hi in CYC}; CASES = [("2015", "BTC"), ("2018", "BTC"), ("2018", "ETH"), ("2022", "BTC"), ("2022", "ETH"), ("2022", "SOL")]
def hold(sym, c):
    px = PX[sym]; lo, hi = LOHI[c]; w = px[px.index.dayofweek < 5][lo:hi]; return (1 + (2 * w.pct_change().dropna() - COST).clip(lower=-0.999999)).cumprod()
def at(H, c, n): return float(H.iloc[H.index.get_indexer([pd.Timestamp(LOHI[c][0]) + pd.Timedelta(days=n)], method="ffill")[0]])
P("\n== 3. 저점 뒤 N일째에 한 번 팔면 — 그냥 든 값 (같은 날짜 수가 사이클마다 통하나)")
for n in (400, 500, 600, 700, 750, 800, 850, 900, 1000, 1050, 1100):
    row = [f"{c} {s} {at(hold(s, c), c, n):7.1f}" for c, s in CASES] + [f"{c} 코인 가운데 {np.median([at(hold(s, c), c, n) for s in BIG if s in PX and PX[s].index[0] <= pd.Timestamp(LOHI[c][0])]):4.1f}" for c in ("2018", "2022")]
    P(f"  {n:4d}일째: " + " | ".join(row))

P("\n== 4. 저점에서 사서 들고 가다가 느린 신호로 내리면 — 비트코인 고점 날 값 / 사이클 끝 값 (매매 횟수)")
wk = bc.resample("W-SUN").last().dropna(); wk = wk[wk.index <= bc.index[-1]]; mo = bc.resample("ME").last().dropna(); mo = mo[mo.index <= bc.index[-1]]
dl = lambda g: g.reindex(bc.index, method="ffill").fillna(False).astype(bool)
brk = lambda c, h, l: pd.Series(np.where(c >= c.rolling(h).max(), 1.0, np.where(c <= c.rolling(l).min(), 0.0, np.nan)), c.index).ffill().fillna(0).astype(bool)
SLOW = {"비트코인 50주선 위": dl(wk > wk.rolling(50).mean()), "비트코인 10개월선 위": dl(mo > mo.rolling(10).mean()), "비트코인 200일선 위": bc > bc.rolling(200).mean(), "주봉 10주 신고가 · 5주 신저가(14번)": dl(brk(wk, 10, 5))}
def follow(sym, c, sg):                                    # 저점에서 사서 신호가 처음 켜질 때까지 들고, 그 뒤 신호대로
    px = PX[sym]; lo, hi = LOHI[c]; w = px[px.index.dayofweek < 5][lo:hi]; r = w.pct_change().dropna(); lr = (2 * r - COST).clip(lower=-0.999999)
    pos = sg.shift(1).reindex(w.index).ffill().shift(1).reindex(r.index).fillna(False).astype(bool); y = pos.copy(); y[:(pos.idxmax() if pos.any() else pos.index[-1])] = True
    sw = y.astype(int).diff().abs(); sw.iloc[0] = 1; E = ((1 + lr * y) * (1 - FEE) ** sw).cumprod(); t = E.index[E.index.get_indexer([TOP[c]], method="ffill")[0]]; return float(E[t]), float(E.iloc[-1]), int(sw.sum())
for nm, sg in SLOW.items():
    row = []
    for c, s_ in CASES: v = follow(s_, c, sg); row.append(f"{c} {s_} {v[0]:7.1f} / {v[1]:5.1f} ({v[2]})")
    for c in ("2018", "2022"):
        vs = [follow(s_, c, sg) for s_ in BIG if s_ in PX and PX[s_].index[0] <= pd.Timestamp(LOHI[c][0])]; row.append(f"{c} 코인 가운데 {np.median([v[0] for v in vs]):4.1f} / {np.median([v[1] for v in vs]):4.1f}")
    P(f"  {nm}: " + " | ".join(row))
row = []
for c, s_ in CASES: m = T[(T.c == c) & (T.s == s_)].iloc[0]; row.append(f"{c} {s_} 그냥 든 값 {m.h_top:.1f} · 섞은 값 {m.y_top:.1f} / {m.y_end:.1f}")
P("  견줄 값 (비트코인 고점 날 / 끝): " + " | ".join(row))

ALT = {c: [s_ for s_ in BIG if s_ in PX and PX[s_].index[0] <= pd.Timestamp(LOHI[c][0])] for c in ("2018", "2022")}
KEY = [("2022", "SOL"), ("2018", "ETH"), ("2022", "ETH"), ("2015", "BTC"), ("2018", "BTC"), ("2022", "BTC")]
P("\n== 5. 저점 날 종가에 산 2배 상품의 n일째 값 (첫 1년 남짓)")
DAYS = (30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330, 365, 400)
P("                  " + " ".join(f"{n:>5d}일" for n in DAYS))
for c, s_ in KEY: P(f"  {c} {s_:4s} 2배    " + " ".join(f"{at(hold(s_, c), c, n):6.2f}" for n in DAYS))
for c in ("2018", "2022"):
    P(f"  {c} 알트 {len(ALT[c])}개 2배 " + " ".join(f"{np.median([at(hold(s_, c), c, n) for s_ in ALT[c]]):6.2f}" for n in DAYS))
    P(f"  {c} 알트 현물     " + " ".join(f"{np.median([float(PX[s_].asof(pd.Timestamp(LOHI[c][0]) + pd.Timedelta(days=n)) / PX[s_].asof(pd.Timestamp(LOHI[c][0]))) for s_ in ALT[c]]):6.2f}" for n in DAYS))

P("\n== 6. 첫 상승의 끝(저점 뒤 20 ~ 250일 사이 2배 값이 가장 높았던 날) → 그 뒤 400일째까지 가장 낮았던 날")
rows = []
for c, lo, hi in CYC:
    for s_ in ["BTC"] + BIG:
        if s_ not in PX or PX[s_].index[0] > pd.Timestamp(lo): continue
        b = book(s_, lo, hi); H, Y, w = b["H"], b["Y"], b["w"]; L = pd.Timestamp(lo); pk = H[L + pd.Timedelta(days=20):L + pd.Timedelta(days=250)].idxmax(); tr = H[pk:L + pd.Timedelta(days=400)].idxmin(); rec = H[tr:][H[tr:] > H[pk]]
        rows.append(dict(c=c, s=s_, pk=(pk - L).days, hpk=float(H[pk]), tr=(tr - L).days, htr=float(H[tr]), melt=float(H[tr] / H[pk] - 1), spot=float(w[tr] / w[pk] - 1), rec=(rec.index[0] - L).days if len(rec) else np.nan, ypk=float(Y[pk]), ytr=float(Y[tr])))
F = pd.DataFrame(rows)
for c, s_ in KEY:
    r = F[(F.c == c) & (F.s == s_)].iloc[0]; P(f"  {c} {s_:4s}: 첫 고점 {r.pk:3.0f}일째 {r.hpk:5.2f}배 → {r.tr:3.0f}일째 {r.htr:5.2f}배 (2배 {r.melt:+.0%} · 현물 {r.spot:+.0%}) · 첫 고점을 되찾은 날 {r.rec:.0f}일째 | 섞은 값은 {r.ypk:.2f} → {r.ytr:.2f}배")
for c in ("2018", "2022"):
    m = F[(F.c == c) & (F.s != "BTC")]; md = lambda k: m[k].median()
    P(f"  {c} 알트 {len(m)}개 가운데: 첫 고점 {md('pk'):.0f}일째 {md('hpk'):.2f}배 → {md('tr'):.0f}일째 {md('htr'):.2f}배 (2배 {md('melt'):+.0%} · 현물 {md('spot'):+.0%}) · 되찾은 날 {md('rec'):.0f}일째 | 섞은 값은 {md('ypk'):.2f} → {md('ytr'):.2f}배")
    P("     첫 고점 날(일째): " + " ".join(str(int(x)) for x in sorted(m.pk.tolist())) + f" · 저점 날 값이 산 값보다 낮았던 코인 {int((m.htr < 1).sum())}/{len(m)}")

P("\n== 7. 저점 뒤 N일까지는 신호와 상관없이 들고, 그 뒤부터 15번 규칙 그대로 — 400일째 / 비트코인 고점 날 / 사이클 끝")
def keep(sym, c, N):                                       # N=0 이면 섞은 값(첫 매수 신호까지만 보유)
    b = book(sym, *LOHI[c]); pos, lr = b["pos"], b["lr"]; y = pos.copy(); L = pd.Timestamp(LOHI[c][0])
    if N: y[:L + pd.Timedelta(days=N)] = True
    elif pos.any(): y[:pos.idxmax()] = True
    sw = y.astype(int).diff().abs(); sw.iloc[0] = 1; E = ((1 + lr * y) * (1 - FEE) ** sw).cumprod(); g = lambda d: float(E.iloc[E.index.get_indexer([d], method="ffill")[0]])
    return g(L + pd.Timedelta(days=400)), g(TOP[c]), float(E.iloc[-1])
base = {c: {s_: keep(s_, c, 0) for s_ in ALT[c]} for c in ALT}
for N in (0, 60, 90, 120, 150, 165, 180, 200, 240, 300, 365):
    row = []
    for c, s_ in KEY: v = keep(s_, c, N); row.append(f"{c} {s_} {v[0]:5.1f}/{v[1]:6.1f}/{v[2]:6.1f}")
    for c in ("2018", "2022"):
        vs = {s_: keep(s_, c, N) for s_ in ALT[c]} if N else base[c]; row.append(f"{c} 알트 가운데 {np.median([v[0] for v in vs.values()]):5.2f}/{np.median([v[1] for v in vs.values()]):5.1f}/{np.median([v[2] for v in vs.values()]):5.1f}" + ("" if N == 0 else f" (섞은 값보다 나은 코인 {sum(vs[k][2] > base[c][k][2] for k in vs)}/{len(vs)})"))
    P(f"  {'섞은 값(첫 신호까지)' if N == 0 else f'{N}일까지 보유':14s} " + " | ".join(row))

P("\n   N일까지 들고 난 뒤 처음 판 날 · 그때 값 · 그 뒤 400일째까지 가장 낮았던 값 (괄호는 계속 든 경우의 같은 기간 최저)")
def sale(sym, c, N):
    b = book(sym, *LOHI[c]); pos, lr, H = b["pos"], b["lr"], b["H"]; y = pos.copy(); L = pd.Timestamp(LOHI[c][0]); y[:L + pd.Timedelta(days=N)] = True
    sw = y.astype(int).diff().abs(); sw.iloc[0] = 1; E = ((1 + lr * y) * (1 - FEE) ** sw).cumprod(); d = y[~y].index[0]; e = L + pd.Timedelta(days=400)
    return (d - L).days, float(E[d]), float(E[d:e].min()), float(H[d:e].min())
for N in (120, 150, 165):
    row = []
    for c, s_ in KEY[:3]: v = sale(s_, c, N); row.append(f"{c} {s_} {v[0]}일째 {v[1]:.2f}배 → 최저 {v[2]:.2f}배 ({v[3]:.2f})")
    for c in ("2018", "2022"): vs = np.array([sale(s_, c, N) for s_ in ALT[c]]); m = np.median(vs, axis=0); row.append(f"{c} 알트 가운데 {m[0]:.0f}일째 {m[1]:.2f}배 → 최저 {m[2]:.2f}배 ({m[3]:.2f}) · 산 값 밑으로 간 코인 {int((vs[:, 2] < 1).sum())}/{len(vs)} (계속 들면 {int((vs[:, 3] < 1).sum())}/{len(vs)})")
    P(f"  {N}일까지 보유: " + " | ".join(row))

b = book("SOL", *LOHI["2022"]); L = pd.Timestamp(LOHI["2022"][0])
P("   솔라나 2022, 섞은 값과 그냥 든 값: " + " · ".join(f"{n}일째 {at(b['Y'], '2022', n):.2f} / {at(b['H'], '2022', n):.2f}배" for n in (60, 90, 120, 150, 165, 205)))

P("\n== 8. 첫 매수 신호 뒤, 든 값이 고점 대비 X 내리면 팔고 그 뒤부터 규칙(꺼졌다 다시 켜질 때 매수) — 400일째 / 비트코인 고점 날 / 사이클 끝")
def trail(sym, c, X):
    b = book(sym, *LOHI[c]); pos, lr = b["pos"], b["lr"]; p = pos.values; v = lr.values; n = len(p); y = np.zeros(n, bool); first = int(np.argmax(p)) if p.any() else n; eq = pk = 1.0; i = 0
    while i < n:
        y[i] = True; eq *= 1 + v[i]; pk = max(pk, eq); i += 1
        if i > first and eq / pk - 1 <= -X: break
    ok = False
    for j in range(i, n):
        if not p[j]: ok = True
        y[j] = p[j] and ok
    y = pd.Series(y, pos.index); sw = y.astype(int).diff().abs(); sw.iloc[0] = 1; E = ((1 + lr * y) * (1 - FEE) ** sw).cumprod(); L = pd.Timestamp(LOHI[c][0]); g = lambda d: float(E.iloc[E.index.get_indexer([d], method="ffill")[0]])
    return g(L + pd.Timedelta(days=400)), g(TOP[c]), float(E.iloc[-1])
for X in (0.3, 0.4, 0.5):
    row = []
    for c, s_ in KEY: v = trail(s_, c, X); row.append(f"{c} {s_} {v[0]:5.1f}/{v[1]:6.1f}/{v[2]:6.1f}")
    for c in ("2018", "2022"): vs = {s_: trail(s_, c, X) for s_ in ALT[c]}; row.append(f"{c} 알트 가운데 {np.median([v[0] for v in vs.values()]):5.2f}/{np.median([v[1] for v in vs.values()]):5.1f}/{np.median([v[2] for v in vs.values()]):5.1f} (섞은 값보다 나은 코인 {sum(vs[k][2] > base[c][k][2] for k in vs)}/{len(vs)})")
    P(f"  −{int(X * 100)}% 내리면 매도  " + " | ".join(row))
T.to_csv(os.path.join(O, "bull_hold.csv"), index=False)
open(os.path.join(O, "bull_hold.txt"), "w").write("\n".join(out) + "\n")
