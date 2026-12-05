# -*- coding: utf-8 -*-
"""2배 상품(SOLT)의 수익률이 가장 높은 매매 규칙 찾기 — 횟수 제한 없음.

신호 재료 3가지(비트코인 B · 그 코인 자신 A · 코인÷비트코인 비율 R) × 신호 31가지를 하나 또는 둘씩 묶어 모두 시험한다.
  MAn    종가가 n일 평균선 위            MOMn   종가가 n일 전보다 높음
  BRKh/l h일 신고가에 사고 l일 신저가에 팜   Xf/s   f일 평균선이 s일 평균선 위
과거에만 맞는 규칙을 거르려고 기간을 둘로 나눈다.
  앞 기간(고르는 데 씀): ~2022-11-21, 알트 11개 2배 + 솔라나 2배(2020-08~)
  뒤 기간(검증):        2022-11-21~, 알트 26개 2배 · 솔라나 2배 · 실제 SOLT
매매: 한국 시간 09:00 일봉 마감 신호 → 하루 뒤 미국 장 마감에 매매, 한 번에 0.25% 차감, 2배 상품 하루 비용 0.073%.
5번은 재료를 B · A로 줄이고 조건을 셋까지 묶는다(39,773개). 다섯 잣대 = 앞 기간 알트 가운데 · 앞 기간 솔라나 · 뒤 기간 알트 가운데 · 뒤 기간 솔라나 · 실제 SOLT.
쓰는 법: python3 max_search.py   → output/max_search.txt, output/max_search.csv
"""
import os, itertools
import numpy as np, pandas as pd
import fetch_alts as fa

S = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(S, "data"); O = os.path.join(S, "output")
COST, FEE, SPLIT = 0.00073, 0.0025, "2022-11-21"
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)

today = pd.Timestamp.now("UTC").tz_localize(None).normalize()
def fresh(sym, old):
    n = fa.klines(sym, "1d", "2026-10-01").set_index("date").close; n = n[n.index < today]; return pd.concat([old[old.index < n.index[0]], n])
bc = fresh("BTC", pd.read_csv(os.path.join(D, "daily.csv"), parse_dates=["date"]).set_index("date").close)
a = pd.read_csv(os.path.join(D, "alts_1d.csv.gz"), parse_dates=["date"]); C = a.pivot(index="date", columns="sym", values="close").iloc[:-1]   # 마지막 날은 덜 끝난 봉
PX = {s: C[s].dropna() for s in C.columns if s != "BTC"}; PX["SOL"] = fresh("SOL", PX["SOL"]); PX["ETH"] = fresh("ETH", PX["ETH"])
t = pd.read_csv(os.path.join(D, "tv", "SOLT_1D.csv"), parse_dates=["date"]); t["day"] = t.date.dt.normalize(); t = t.set_index("day").close
BIG = ["ETH", "BNB", "XRP", "SOL", "DOGE", "ADA", "TRX", "LINK", "AVAX", "LTC", "BCH", "DOT", "XLM", "ATOM", "ETC", "NEO", "EOS", "XMR", "ZEC", "UNI", "NEAR", "FIL", "AAVE", "HBAR", "VET", "ALGO"]

MAS, MOMS = (5, 10, 15, 20, 30, 40, 50, 70, 100, 150, 200), (5, 10, 20, 30, 60, 90)
BRKS, XS = ((10, 5), (20, 10), (20, 5), (30, 10), (40, 20), (55, 20), (70, 35), (100, 50)), ((5, 20), (10, 30), (10, 50), (20, 50), (20, 100), (50, 200))
def prims(x):
    o = {}
    for n in MAS: o[f"MA{n}"] = x > x.rolling(n).mean()
    for n in MOMS: o[f"MOM{n}"] = x > x.shift(n)
    for h, l in BRKS: o[f"BRK{h}/{l}"] = pd.Series(np.where(x >= x.rolling(h).max(), 1.0, np.where(x <= x.rolling(l).min(), 0.0, np.nan)), x.index).ffill().fillna(0).astype(bool)
    for f, s in XS: o[f"X{f}/{s}"] = x.rolling(f).mean() > x.rolling(s).mean()
    return o
PN = list(prims(bc.iloc[:300]).keys()); PB = prims(bc)

class Book:                                                # 한 종목 · 한 기간: 2배 수익률과 신호 31×3개를 매매일에 맞춰 둔다
    def __init__(self, sym, a_, b_, actual=None):
        px = PX[sym]; src = px if actual is None else actual; w = src[src.index.dayofweek < 5][a_:b_]; r = w.pct_change().dropna().values
        lr = np.clip(2 * r - COST, -0.999999, None) if actual is None else r
        self.L = np.log1p(lr); self.n = len(r); self.yrs = (w.index[-1] - w.index[0]).days / 365; self.hold = float(np.exp(self.L.sum()))
        al = lambda sg: sg.shift(1).reindex(w.index).ffill().shift(1).iloc[1:].fillna(False).values.astype(bool)   # 전날 종가 신호 → 오늘 장 마감 매매
        pa, pr = prims(px), prims((px / bc).dropna())
        self.S = {"B:" + k: al(v) for k, v in PB.items()} | {"A:" + k: al(v) for k, v in pa.items()} | {"R:" + k: al(v) for k, v in pr.items()}
    def ev(self, pos):
        sw = int(pos[0]) + int(np.count_nonzero(pos[1:] != pos[:-1])); return float(np.exp(self.L[pos].sum() + sw * np.log(1 - FEE))), sw
    def rule(self, names):
        pos = self.S[names[0]]
        for k in names[1:]: pos = pos & self.S[k]
        return self.ev(pos)

TR = [Book(s, "2018-12-15", SPLIT) for s in BIG if s in PX and PX[s].index[0] <= pd.Timestamp("2018-12-15")] + [Book("SOL", "2020-08-11", SPLIT)]
TE = [Book(s, SPLIT, "2026-12-04") for s in BIG if s in PX and PX[s].index[0] <= pd.Timestamp(SPLIT)]
SOLTR, SOLTE, SOLT = TR[-1], Book("SOL", SPLIT, "2026-12-04"), Book("SOL", "2025-03-20", "2026-12-04", actual=t)
ALLS = ["B:" + k for k in PN] + ["A:" + k for k in PN] + ["R:" + k for k in PN]
RULES = [(k,) for k in ALLS] + [(x, y) for x, y in itertools.combinations(ALLS, 2)]
P(f"시험한 규칙 {len(RULES):,}개 (신호 하나 {len(ALLS)}개 + 둘 묶음 {len(RULES) - len(ALLS):,}개) · 앞 기간 알트 {len(TR) - 1}개 + 솔라나 · 뒤 기간 알트 {len(TE)}개(솔라나 포함)")
rows = []
for nm in RULES:
    tr = [b.rule(nm)[0] for b in TR]; te = [b.rule(nm)[0] for b in TE]; s1, n1 = SOLTE.rule(nm); s2, _ = SOLT.rule(nm)
    rows.append(("+".join(nm), float(np.median(np.log(tr[:-1]))), tr[-1], float(np.median(np.log(te))), s1, s2, n1 / 2 / SOLTE.yrs, float(np.mean([x > b.hold for x, b in zip(tr, TR)])), float(np.mean([x > b.hold for x, b in zip(te, TE)]))))
R = pd.DataFrame(rows, columns=["rule", "tr_med", "tr_sol", "te_med", "te_sol", "te_solt", "rt_yr", "tr_win", "te_win"])
R["tr_rank"] = R.tr_med.rank(pct=True); R["te_rank"] = R.te_med.rank(pct=True); R["sol_rank"] = R.te_sol.rank(pct=True)
R.to_csv(os.path.join(O, "max_search.csv"), index=False)
f = lambda r: f"{r.rule}: 앞 기간 알트 가운데 {np.exp(r.tr_med):.1f}배 · 솔라나 {r.tr_sol:,.0f}배 | 뒤 기간 알트 가운데 {np.exp(r.te_med):.2f}배 · 솔라나 {r.te_sol:.1f}배 · 실제 SOLT {r.te_solt:.2f}배 · 한 해 왕복 {r.rt_yr:.0f}회"
P(f"그냥 들고 있음: 앞 기간 알트 가운데 {np.median([b.hold for b in TR[:-1]]):.2f}배 · 솔라나 {SOLTR.hold:.2f}배 | 뒤 기간 알트 가운데 {np.median([b.hold for b in TE]):.2f}배 · 솔라나 {SOLTE.hold:.2f}배 · 실제 SOLT {SOLT.hold:.2f}배")
P(f"앞 기간 성적과 뒤 기간 성적의 순위 상관: 알트 가운데 {R.tr_med.rank().corr(R.te_med.rank()):.2f} · 뒤 기간 솔라나 {R.tr_med.rank().corr(R.te_sol.rank()):.2f}")
P("\n== 1. 뒤 기간 솔라나에서 가장 높았던 규칙 20개 (결과를 보고 고른 값 — 과거에 맞춘 것)")
for r in R.sort_values("te_sol", ascending=False).head(20).itertuples(): P("  " + f(r) + f" · 앞 기간 순위 상위 {1 - r.tr_rank:.0%}")
P("\n== 2. 앞 기간에서 고른 상위 20개가 뒤 기간에 어떻게 됐나 (정직한 검증)")
top = R.sort_values("tr_med", ascending=False).head(20)
for r in top.itertuples(): P("  " + f(r) + f" · 뒤 기간 솔라나 순위 상위 {1 - r.sol_rank:.0%}")
P(f"  → 20개의 뒤 기간 솔라나: 가운데 {top.te_sol.median():.1f}배 · 범위 {top.te_sol.min():.1f}~{top.te_sol.max():.1f}배 · 실제 SOLT 가운데 {top.te_solt.median():.2f}배 | 전체 규칙의 가운데 {R.te_sol.median():.1f}배")
P("\n== 3. 앞 · 뒤 기간 모두 상위 5% 안에 든 규칙 (알트 가운데 기준) — 뒤 기간 솔라나 순")
both = R[(R.tr_rank >= 0.95) & (R.te_rank >= 0.95)].sort_values("te_sol", ascending=False)
P(f"  {len(both)}개")
for r in both.head(25).itertuples(): P("  " + f(r))
P("\n== 4. 신호 재료별 · 신호 종류별 (그 신호가 들어간 규칙들의 뒤 기간 솔라나 가운데 값 · 앞 기간 알트 가운데 값)")
for k in ("B:", "A:", "R:"):
    m = R[R.rule.str.contains(k, regex=False)]; P(f"  {k} 들어간 규칙 {len(m):,}개: 뒤 기간 솔라나 가운데 {m.te_sol.median():.1f}배 · 앞 기간 알트 가운데 {np.exp(m.tr_med.median()):.1f}배")
one = R[~R.rule.str.contains("+", regex=False)].sort_values("te_sol", ascending=False)
P("  신호 하나짜리 상위 12개: " + " | ".join(f"{r.rule} 뒤 {r.te_sol:.1f}배·앞 {np.exp(r.tr_med):.1f}배" for r in one.head(12).itertuples()))

P("\n== 5. 조건을 셋까지 묶으면 (재료 B · A, 신호 62개)")
BA = ["B:" + k for k in PN] + ["A:" + k for k in PN]; ix = {k: i for i, k in enumerate(BA)}; LF = np.log(1 - FEE)
for b in TR + TE + [SOLTE, SOLT]: b.M = np.array([b.S[k] for k in BA])
def ev3(b, idx):
    pos = b.M[idx[0]]
    for i in idx[1:]: pos = pos & b.M[i]
    return b.L[pos].sum() + (int(pos[0]) + int(np.count_nonzero(pos[1:] != pos[:-1]))) * LF
rows = []
for k in (1, 2, 3):
    for nm in itertools.combinations(BA, k):
        idx = [ix[x] for x in nm]; tr = [ev3(b, idx) for b in TR]; rows.append(("+".join(nm), k, float(np.median(tr[:-1])), tr[-1], float(np.median([ev3(b, idx) for b in TE])), ev3(SOLTE, idx), ev3(SOLT, idx)))
T = pd.DataFrame(rows, columns=["rule", "k", "tr_med", "tr_sol", "te_med", "te_sol", "te_solt"]); FIVE = ["tr_med", "tr_sol", "te_med", "te_sol", "te_solt"]   # 값은 모두 로그
T["mn"] = pd.concat([T[c].rank(pct=True) for c in FIVE], axis=1).min(axis=1); e = np.exp
g = lambda r: f"{r.rule}: 앞 기간 알트 가운데 {e(r.tr_med):.1f}배 · 솔라나 {e(r.tr_sol):,.0f}배 | 뒤 기간 알트 가운데 {e(r.te_med):.2f}배 · 솔라나 {e(r.te_sol):.1f}배 · 실제 SOLT {e(r.te_solt):.2f}배"
P(f"  규칙 {len(T):,}개 (하나 {(T.k == 1).sum()} · 둘 {(T.k == 2).sum():,} · 셋 {(T.k == 3).sum():,})")
P("  뒤 기간 솔라나 최고 5개 (과거에 맞춘 값):")
for r in T.sort_values("te_sol", ascending=False).head(5).itertuples(): P("    " + g(r) + f" · 다섯 잣대 가운데 가장 낮은 순위 상위 {1 - r.mn:.0%}")
P("  다섯 잣대에서 고르게 높은 규칙 10개 (가장 낮은 순위가 높은 순):")
for r in T.sort_values("mn", ascending=False).head(10).itertuples(): P("    " + g(r) + f" · 다섯 모두 상위 {1 - r.mn:.0%} 안")
m = T[T.rule == "B:MA100+A:X10/30"].iloc[0]; P(f"  B:MA100+A:X10/30 보다 다섯 잣대가 모두 높은 규칙: {int(np.logical_and.reduce([T[c] > m[c] for c in FIVE]).sum())}개 · 넷이 높은 규칙: {int((sum((T[c] > m[c]).astype(int) for c in FIVE) == 4).sum())}개")
P("  앞 기간(알트 가운데 값)만 보고 고른 상위 20개의 뒤 기간 성적:")
for k in (1, 2, 3):
    s_ = T[T.k == k]; top = s_.sort_values("tr_med", ascending=False).head(20)
    P(f"    조건 {k}개: 뒤 기간 솔라나 가운데 {e(top.te_sol.median()):.1f}배 ({e(top.te_sol.min()):.1f} ~ {e(top.te_sol.max()):.1f}배) · 알트 가운데 {e(top.te_med.median()):.2f}배 · 실제 SOLT {e(top.te_solt.median()):.2f}배 | 그 묶음 전체의 가운데: 솔라나 {e(s_.te_sol.median()):.1f}배 · 알트 {e(s_.te_med.median()):.2f}배 · SOLT {e(s_.te_solt.median()):.2f}배")
open(os.path.join(O, "max_search.txt"), "w").write("\n".join(out) + "\n")
