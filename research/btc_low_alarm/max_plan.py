# -*- coding: utf-8 -*-
"""max_search.py가 찾은 규칙의 검증 · 추가 수단 시험 · 지금 상태.

1. 종이 위 1등(솔라나 5일 신호)은 숫자를 조금만 바꿔도 유지되나
2. 두 기간 모두 버틴 규칙과 그 주변 값
3. 고른 규칙의 실제 매매 모습
4. 수익률을 더 올리는 수단: 판단 시각 앞당기기 · 종목 갈아타기 · 밖에 있을 때 인버스 · 저점에서 미리 사 두기
5. 지금 상태와 매수 조건
규칙 표기: B 비트코인 · A 그 코인 자신.  MAn n일 평균선 위 · MOMn n일 전보다 높음 · Xf/s f일 평균선이 s일 평균선 위 · BRKh/l h일 신고가 매수 l일 신저가 매도
매매: 한국 시간 09:00 일봉 마감 신호 → 그날 밤 미국 장 마감에 매매, 한 번에 0.25% 차감, 2배 상품 하루 비용 0.073%.
쓰는 법: python3 max_plan.py   → output/max_plan.txt
"""
import os, re
import numpy as np, pandas as pd
import fetch_alts as fa

S = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(S, "data"); O = os.path.join(S, "output")
COST, FEE, SPLIT, T0, END = 0.00073, 0.0025, "2022-11-21", "2018-12-15", "2026-12-04"
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)

today = pd.Timestamp.now("UTC").tz_localize(None).normalize()
def fresh(sym, old):
    n = fa.klines(sym, "1d", "2026-10-01").set_index("date").close; n = n[n.index < today]; return pd.concat([old[old.index < n.index[0]], n])
bc = fresh("BTC", pd.read_csv(os.path.join(D, "daily.csv"), parse_dates=["date"]).set_index("date").close)
a = pd.read_csv(os.path.join(D, "alts_1d.csv.gz"), parse_dates=["date"]); C = a.pivot(index="date", columns="sym", values="close").iloc[:-1]
PX = {s: C[s].dropna() for s in C.columns if s != "BTC"}
for s in ("SOL", "ETH", "XRP", "DOGE"): PX[s] = fresh(s, PX[s])
PX["BTC"] = bc[bc.index >= "2017-08-17"]
t = pd.read_csv(os.path.join(D, "tv", "SOLT_1D.csv"), parse_dates=["date"]); t["day"] = t.date.dt.normalize(); t = t.set_index("day").close
BIG = ["ETH", "BNB", "XRP", "SOL", "DOGE", "ADA", "TRX", "LINK", "AVAX", "LTC", "BCH", "DOT", "XLM", "ATOM", "ETC", "NEO", "EOS", "XMR", "ZEC", "UNI", "NEAR", "FIL", "AAVE", "HBAR", "VET", "ALGO"]
TRS = [s for s in BIG if s in PX and PX[s].index[0] <= pd.Timestamp(T0) and s != "SOL"]; TES = [s for s in BIG if s in PX and PX[s].index[0] <= pd.Timestamp(SPLIT)]

def sig(x, k):
    if k.startswith("MOM"): return x > x.shift(int(k[3:]))
    if k.startswith("MA"): return x > x.rolling(int(k[2:])).mean()
    if k.startswith("BRK"):
        h, l = map(int, k[3:].split("/")); return pd.Series(np.where(x >= x.rolling(h).max(), 1.0, np.where(x <= x.rolling(l).min(), 0.0, np.nan)), x.index).ffill().fillna(0).astype(bool)
    f, s = map(int, k[1:].split("/")); return x.rolling(f).mean() > x.rolling(s).mean()
wkc = bc.resample("W-SUN").last().dropna(); wkc = wkc[wkc.index <= bc.index[-1]]   # 주봉 종가(월요일 09:00 KST 마감)
WEEK = pd.Series(np.where(wkc >= wkc.rolling(10).max(), 1.0, np.where(wkc <= wkc.rolling(5).min(), 0.0, np.nan)), wkc.index).ffill().fillna(0).astype(bool).reindex(bc.index, method="ffill").fillna(False).astype(bool)
def rsig(px, rule, b=None, neg=False):                     # 규칙 → 켜짐/꺼짐. neg: 모든 조건이 반대일 때 켜짐(인버스용)
    if rule == "WEEK": return WEEK                         # 14번의 주봉 규칙(10주 신고가 매수 · 5주 신저가 매도)
    b = bc if b is None else b; s = None
    for p in rule.split("+"):
        src, k = p.split(":"); x = b if src == "B" else px; g = sig(x, k)
        if neg: g = ~g & x.shift(max(int(v) for v in re.findall(r"\d+", k))).notna()
        g = g.reindex(b.index).fillna(False).astype(bool); s = g if s is None else s & g   # 비트코인 날짜에 맞춘다(상장 첫날 신호를 잃지 않게)
    return s
def run(px, sg, a_, b_, actual=None, sh=None, shlev=1.0, now=False):
    """sg가 켜진 날 2배 상품을 든다. sh: 밖일 때 인버스를 드는 신호. now=True면 신호와 매매가 같은 시각(미국 장 마감)."""
    src = px if actual is None else actual; w = src[src.index.dayofweek < 5][a_:b_]; r = w.pct_change().dropna()
    lr = (2 * r - COST).clip(lower=-0.999999) if actual is None else r
    al = (lambda g: g.reindex(w.index).ffill().shift(1)) if now else (lambda g: g.shift(1).reindex(w.index).ffill().shift(1))
    pos = al(sg).reindex(r.index).fillna(False).astype(bool); ret = lr * pos; st = pos.astype(int)
    if sh is not None:
        ps = al(sh).reindex(r.index).fillna(False).astype(bool) & ~pos; ret = ret + (-shlev * r - COST).clip(lower=-0.999999) * ps; st = st - ps.astype(int)
    sw = st.diff().abs(); sw.iloc[0] = abs(st.iloc[0]); eq = ((1 + ret) * (1 - FEE) ** sw).cumprod(); hold = (1 + lr).cumprod()
    tr, i, pv = [], 0, pos.values
    while i < len(pv):
        if pv[i]:
            j = i
            while j + 1 < len(pv) and pv[j + 1]: j += 1
            tr.append((w.index[i], r.index[j], float((1 + lr.iloc[i:j + 1]).prod() * (1 - FEE) ** 2 - 1), float(w.iloc[j + 1] / w.iloc[i] - 1))); i = j + 1
        else: i += 1
    return dict(m=float(eq.iloc[-1]), h=float(hold.iloc[-1]), dd=float((eq / eq.cummax() - 1).min()), hdd=float((hold / hold.cummax() - 1).min()), n=float(sw.sum() / 2),
                yrs=(w.index[-1] - w.index[0]).days / 365, tin=float(pos.mean()), tr=tr, eq=eq, pos=pos, w=w)
def score(rule):                                           # 앞 기간 알트 가운데 · 앞 솔라나 · 뒤 알트 가운데 · 뒤 솔라나 · 실제 SOLT · 한 해 왕복
    tr = [run(PX[s], rsig(PX[s], rule), T0, SPLIT)["m"] for s in TRS]; te = [run(PX[s], rsig(PX[s], rule), SPLIT, END)["m"] for s in TES]
    sg = rsig(PX["SOL"], rule); x = run(PX["SOL"], sg, SPLIT, END)
    return float(np.median(tr)), run(PX["SOL"], sg, "2020-08-11", SPLIT)["m"], float(np.median(te)), x["m"], run(PX["SOL"], sg, "2025-03-20", END, actual=t)["m"], x["n"] / x["yrs"]
SC = {}
def line(rule, nm=None):
    v = score(rule); SC[rule] = v; return f"  {nm or rule:22s} 앞 기간: 알트 가운데 {v[0]:5.1f}배 · 솔라나 {v[1]:5.0f}배 | 뒤 기간: 알트 가운데 {v[2]:.2f}배 · 솔라나 {v[3]:5.1f}배 · 실제 SOLT {v[4]:.2f}배 · 한 해 왕복 {v[5]:.0f}회"

def fam(nm, keys):                                         # 묶음 요약: 뒤 기간 솔라나 · 뒤 기간 알트 가운데 · 실제 SOLT
    v = np.array([SC[k] for k in keys]); P(f"  → {nm} {len(keys)}개: 뒤 기간 솔라나 {v[:, 3].min():.1f} ~ {v[:, 3].max():.1f}배 (가운데 {np.median(v[:, 3]):.1f}배) · 뒤 기간 알트 가운데 {np.median(v[:, 2]):.2f}배 · 실제 SOLT 가운데 {np.median(v[:, 4]):.2f}배 · 앞 기간 알트 가운데 {np.median(v[:, 0]):.1f}배 · 한 해 왕복 {np.median(v[:, 5]):.0f}회")
sol = PX["SOL"]
P("== 1. 종이 위 1등: 비트코인 100일선 위 + 솔라나가 n일 전보다 높음 — n을 바꾸면")
for n in (3, 4, 5, 6, 7, 8, 10): P(line(f"B:MA100+A:MOM{n}", f"n = {n}일"))
P("   비트코인 50일선으로 바꾸면")
for n in (3, 4, 5, 6, 7, 8, 10): P(line(f"B:MA50+A:MOM{n}", f"n = {n}일"))
fam("빠른 규칙", list(SC))

P("\n== 2. 두 기간 모두 버틴 규칙과 주변 값")
P("  (가) 비트코인 n일선 위 + 솔라나 f일 평균선이 s일 평균선 위")
for b in (50, 70, 85, 100, 120, 150): P(line(f"B:MA{b}+A:X10/30", f"비트 {b}일선 · 10/30"))
for f, s in ((7, 25), (8, 30), (10, 25), (10, 35), (12, 30), (12, 40), (15, 40)): P(line(f"B:MA100+A:X{f}/{s}", f"비트 100일선 · {f}/{s}"))
fam("(가) 묶음", [k for k in SC if "X" in k])
P("  (나) 비트코인이 n일 전보다 높음 + 솔라나가 m일 전보다 높음")
for n, m in ((45, 30), (50, 30), (60, 30), (70, 30), (80, 30), (60, 20), (60, 25), (60, 35), (60, 40)): P(line(f"B:MOM{n}+A:MOM{m}", f"비트 {n}일 · 솔 {m}일"))
fam("(나) 묶음", [k for k in SC if k.startswith("B:MOM") and "A:MOM" in k])
P("  (다) 비트코인이 n일 전보다 높음 + 솔라나 10/30")
for n in (45, 50, 60, 70, 80): P(line(f"B:MOM{n}+A:X10/30", f"비트 {n}일 · 10/30"))
fam("(다) 묶음", [k for k in SC if k.startswith("B:MOM") and "X" in k])
P("  견줄 값")
P(line("WEEK", "주봉 규칙 (14번)")); P(line("B:MA50", "비트 50일선 (13번)")); P(line("A:X10/30", "솔라나 10/30만")); P(line("B:MA100", "비트 100일선만"))

MAIN = "B:MA100+A:X10/30"; ALT = ("B:MA70+A:X10/30", "B:MA150+A:X10/30", "B:MOM60+A:X10/30", "B:MOM60+A:MOM30")
P(f"\n== 3. 고른 규칙 {MAIN} (비트코인 종가가 100일 평균선 위 + 솔라나 10일 평균선이 30일 평균선 위일 때만 보유)")
def show(nm, px, a_, b_, rule=MAIN, actual=None, lst=True):
    x = run(px, rsig(px, rule), a_, b_, actual=actual); tr = x["tr"]; win = [v for v in tr if v[2] > 0]
    P(f"  {nm}: {x['m']:.2f}배 ↔ 그냥 들고 있음 {x['h']:.2f}배 · 최대 낙폭 {x['dd']:.0%} ↔ {x['hdd']:.0%} · 매매 {len(tr)}번(한 해 {len(tr) / x['yrs']:.1f}번) · 번 것 {len(win)}번 · 든 날 {x['tin']:.0%} · 가장 크게 잃은 매매 {min(v[2] for v in tr):+.0%}")
    if lst:
        P("     매매: " + " · ".join(f"{v[2]:+.0%}" for v in tr)); big = sorted(tr, key=lambda v: -v[2])[:3]
        P("     큰 것: " + " | ".join(f"{v[0].date()} → {v[1].date()} ({(v[1] - v[0]).days}일) " + (f"현물 {v[3]:+.0%} · 2배 {v[2]:+.0%}" if actual is None else f"SOLT {v[2]:+.0%}") for v in big))
        P("     잃은 것: " + " | ".join(f"{v[0].date()} → {v[1].date()} ({(v[1] - v[0]).days}일) 2배 {v[2]:+.0%}" for v in sorted(tr, key=lambda v: v[2])[:3]))
        y = x["eq"].groupby(x["eq"].index.year).last(); yy = (y / y.shift(1).fillna(1.0))
        P("     해마다: " + " · ".join(f"{k} {v:.2f}배" for k, v in yy.items()))
    return x
show("솔라나 2배 2022 → 2026", sol, SPLIT, END); show("솔라나 2배 2020-08 → 2022", sol, "2020-08-11", SPLIT); show("이더리움 2배 2018 → 2022", PX["ETH"], T0, SPLIT)
show("비트코인 2배 2018 → 2022", PX["BTC"], T0, SPLIT, lst=False); show("비트코인 2배 2022 → 2026", PX["BTC"], SPLIT, END, lst=False); show("이더리움 2배 2022 → 2026", PX["ETH"], SPLIT, END, lst=False)
show("실제 SOLT 2025-03 → 지금", sol, "2025-03-20", END, actual=t)
te = [(s, run(PX[s], rsig(PX[s], MAIN), SPLIT, END)) for s in TES]; tr_ = [(s, run(PX[s], rsig(PX[s], MAIN), T0, SPLIT)) for s in TRS]
P(f"  다른 코인 2배에 같은 규칙: 뒤 기간 {len(te)}개 가운데 {sum(x['m'] > x['h'] for _, x in te)}개가 그냥 든 것보다 나음 · 1배 넘은 것 {sum(x['m'] > 1 for _, x in te)}개 | 앞 기간 {len(tr_)}개 가운데 {sum(x['m'] > x['h'] for _, x in tr_)}개 나음 · 1배 넘은 것 {sum(x['m'] > 1 for _, x in tr_)}개")
P("     뒤 기간: " + " · ".join(f"{s} {x['m']:.1f}" for s, x in sorted(te, key=lambda v: -v[1]["m"])))

P("\n== 4. 수익률을 더 올리는 수단")
P("  (가) 판단 시각: 한국 09:00 신호(매매까지 20시간) ↔ 미국 장 마감 직전 값으로 판단하고 바로 매매")
def uclose(h):                                             # 미국 장 마감(뉴욕 16:00) 때 값, 하루 한 개
    e = (h.date + pd.Timedelta(hours=1)).dt.tz_localize("UTC").dt.tz_convert("America/New_York"); m = (e.dt.hour == 16).values
    return pd.Series(h.close.values[m], index=pd.DatetimeIndex(e[m].dt.tz_localize(None).dt.normalize().values)).groupby(level=0).last()
hb = pd.read_csv(os.path.join(D, "hourly_full.csv.gz"), parse_dates=["date"])[["date", "close"]]; nb = fa.klines("BTC", "1h", "2026-11-25")[["date", "close"]]
hb = pd.concat([hb[hb.date < nb.date.iloc[0]], nb]); hs = pd.read_csv(os.path.join(D, "sol_1h_full.csv.gz"), parse_dates=["date"])[["date", "close"]]
ub, us = uclose(hb), uclose(hs)
for rule in (MAIN,) + ALT + ("B:MA50", "B:MA100+A:MOM5"):
    row = []
    for nm, a_, b_, act in (("솔라나 2배 2020-08→2022", "2020-08-11", SPLIT, None), ("솔라나 2배 2022→2026", SPLIT, END, None), ("실제 SOLT", "2025-03-20", END, t)):
        slow = run(us, rsig(sol, rule), a_, b_, actual=act)["m"]; fast = run(us, rsig(us, rule, b=ub), a_, b_, actual=act, now=True)["m"]; row.append(f"{nm} {slow:.2f} → {fast:.2f}배")
    P(f"    {rule:18s} " + " | ".join(row))

P("  (나) 종목 갈아타기: 규칙이 켜진 코인 가운데 최근 K일 수익률이 가장 높은 코인의 2배 상품을 든다 (갈아탈 때 0.5% 차감)")
def rotate(syms, rule, a_, b_, K=30, daily=False):
    idx = bc[bc.index.dayofweek < 5][a_:b_].index; al = lambda g: g.shift(1).reindex(idx).ffill().shift(1)
    R = {s: (2 * PX[s].reindex(idx).pct_change(fill_method=None) - COST).clip(lower=-0.999999) for s in syms}
    ON = {s: al(rsig(PX[s], rule)).fillna(False).astype(bool) for s in syms}; MO = {s: al(PX[s] / PX[s].shift(K) - 1) for s in syms}
    cur, eq, n, held = None, 1.0, 0, {}
    for d in idx[1:]:
        c = [s for s in syms if ON[s][d] and MO[s][d] == MO[s][d] and R[s][d] == R[s][d]]
        new = (max(c, key=lambda s: MO[s][d]) if c else None) if (daily or cur not in c) else cur
        if new != cur: eq *= (1 - FEE) ** ((cur is not None) + (new is not None)); n += 1; cur = new
        if cur: eq *= 1 + R[cur][d]; held[cur] = held.get(cur, 0) + 1
    return eq, n, held
U = ["BTC", "ETH", "SOL", "XRP", "DOGE"]
for rule in (MAIN, "B:MOM60+A:X10/30", "B:MA50"):
    for nm, a_, b_ in (("앞 기간 2018→2022", T0, SPLIT), ("뒤 기간 2022→2026", SPLIT, END)):
        one = " · ".join(f"{s} {run(PX[s], rsig(PX[s], rule), max(a_, str(PX[s].index[0].date())), b_)['m']:.1f}" for s in U)
        rot = " | ".join(f"K={K}{'·매일' if dl else ''}: {rotate(U, rule, a_, b_, K, dl)[0]:.1f}배" for K, dl in ((10, False), (20, False), (30, False), (60, False), (90, False), (30, True)))
        P(f"    {rule} {nm} — 한 종목만: {one} || 갈아타기 {rot}")
e, n, held = rotate(U, MAIN, SPLIT, END, 30); P(f"    (뒤 기간 K=30 갈아타기가 든 날: " + " · ".join(f"{k} {v}일" for k, v in sorted(held.items(), key=lambda v: -v[1])) + f" · 바꾼 횟수 {n})")

P("  (다) 밖에 있을 때 인버스: 조건이 모두 반대(비트코인 100일선 아래 + 솔라나 10일선이 30일선 아래)일 때 솔라나 인버스를 든다")
for rule in (MAIN, "B:MOM60+A:X10/30"):
    for lev in (1.0, 2.0):
        row = []
        for nm, s_, a_, b_ in (("ETH 2018→2022", "ETH", T0, SPLIT), ("SOL 2020-08→2022", "SOL", "2020-08-11", SPLIT), ("ETH 2022→2026", "ETH", SPLIT, END), ("SOL 2022→2026", "SOL", SPLIT, END)):
            px = PX[s_]; b0 = run(px, rsig(px, rule), a_, b_); b1 = run(px, rsig(px, rule), a_, b_, sh=rsig(px, rule, neg=True), shlev=lev); row.append(f"{nm} {b0['m']:.1f} → {b1['m']:.1f}배 (낙폭 {b0['dd']:.0%} → {b1['dd']:.0%})")
        P(f"    {rule} · 인버스 {lev:.0f}배: " + " | ".join(row))
    for lev in (1.0, 2.0):
        a0 = [run(PX[s], rsig(PX[s], rule), T0, SPLIT)["m"] for s in TRS]; a1 = [run(PX[s], rsig(PX[s], rule), T0, SPLIT, sh=rsig(PX[s], rule, neg=True), shlev=lev)["m"] for s in TRS]
        b0 = [run(PX[s], rsig(PX[s], rule), SPLIT, END)["m"] for s in TES]; b1 = [run(PX[s], rsig(PX[s], rule), SPLIT, END, sh=rsig(PX[s], rule, neg=True), shlev=lev)["m"] for s in TES]
        P(f"      알트 가운데 값 · 인버스 {lev:.0f}배: 앞 기간 {np.median(a0):.1f} → {np.median(a1):.1f}배 (나아진 코인 {sum(y > x for x, y in zip(a0, a1))}/{len(a0)}) | 뒤 기간 {np.median(b0):.2f} → {np.median(b1):.2f}배 (나아진 코인 {sum(y > x for x, y in zip(b0, b1))}/{len(b0)})")

P("  (라) 저점에서 미리 사 둔 물량: 비트코인 저점 날 종가에 2배 상품을 사서 규칙의 첫 매수 신호까지 들면")
for low in (T0, SPLIT):
    row = []
    for s in ("BTC", "ETH", "SOL", "XRP", "DOGE", "BNB", "ADA", "LINK", "LTC"):
        px = PX[s]
        if px.index[0] > pd.Timestamp(low): continue
        x = run(px, rsig(px, MAIN), low, END); 
        if not x["tr"]: continue
        d0 = x["tr"][0][0]; w = x["w"][:d0]; lr = (2 * w.pct_change().dropna() - COST); e = (1 + lr).cumprod(); row.append((s, d0, float(e.iloc[-1]) if len(e) else 1.0, float(e.min()) if len(e) else 1.0))
    P(f"    {low} 저점: " + " | ".join(f"{s} 첫 신호 {d.date()} ({(d - pd.Timestamp(low)).days}일 뒤) {m:.2f}배 (도중 최저 {mn:.2f}배)" for s, d, m, mn in row))
    P(f"      가운데 값: 첫 신호까지 {np.median([(d - pd.Timestamp(low)).days for _, d, _, _ in row]):.0f}일 · {np.median([m for _, _, m, _ in row]):.2f}배 · 도중 최저 {np.median([mn for *_, mn in row]):.2f}배")

P("  (마) 세 번째 조건을 더하면 (다섯 잣대가 고른 규칙보다 모두 나아지는 것이 있나)")
base = score(MAIN); third = []
for src in "BA":
    for k in [f"MA{n}" for n in (5, 10, 20, 30, 50, 200)] + [f"MOM{n}" for n in (5, 10, 20, 30, 60, 90)] + ["BRK20/10", "BRK20/5", "BRK55/20", "X5/20", "X20/50", "X50/200"]:
        v = score(f"{MAIN}+{src}:{k}"); third.append((f"{src}:{k}", v, sum(v[i] > base[i] for i in range(5))))
P(f"    시험 {len(third)}개 가운데 다섯 잣대 모두 나아진 것 {sum(n == 5 for *_, n in third)}개 · 넷 {sum(n == 4 for *_, n in third)}개 · 뒤 기간 솔라나가 나아진 것 {sum(v[3] > base[3] for _, v, _ in third)}개")
for nm, v, n in sorted(third, key=lambda x: (-x[2], -x[1][3]))[:5]: P(f"    + {nm:10s} 나아진 잣대 {n}개: 앞 알트 {v[0]:.1f} · 앞 솔라나 {v[1]:.0f} | 뒤 알트 {v[2]:.2f} · 뒤 솔라나 {v[3]:.1f} · SOLT {v[4]:.2f}배 (고른 규칙 {base[0]:.1f} · {base[1]:.0f} | {base[2]:.2f} · {base[3]:.1f} · {base[4]:.2f})")

P("    솔라나 종가가 n일 평균선 위일 것을 더하면:")
for n in (10, 15, 20, 25, 30, 40): P(line(f"{MAIN}+A:MA{n}", f"  + 솔라나 {n}일선"))
x = run(sol, rsig(sol, MAIN), SPLIT, END); h2 = (1 + (2 * x["w"].pct_change().dropna() - COST)).cumprod()
P(f"  (바) 견줄 값 — 솔라나 2배 2022 → 2026: 고점에 정확히 팔았다면 {h2.max():.1f}배 ({h2.idxmax().date()}) · 규칙의 가장 높았던 때 {x['eq'].max():.1f}배 ({x['eq'].idxmax().date()}) · 끝 {x['m']:.1f}배")
x0 = run(sol, rsig(sol, MAIN), "2020-08-11", SPLIT); h0 = (1 + (2 * x0["w"].pct_change().dropna() - COST)).cumprod()
P(f"       솔라나 2배 2020-08 → 2022: 고점에 정확히 팔았다면 {h0.max():,.0f}배 ({h0.idxmax().date()}) · 규칙의 가장 높았던 때 {x0['eq'].max():,.0f}배 ({x0['eq'].idxmax().date()}) · 끝 {x0['m']:,.0f}배")

P("\n== 5. 지금 (마감된 일봉 기준)")
sg = rsig(sol, MAIN); m100 = bc.rolling(100).mean(); s10, s30 = sol.rolling(10).mean(), sol.rolling(30).mean(); d = bc.index[-1]
P(f"  {d.date()} 일봉(다음 날 09:00 KST 마감): 비트코인 {bc.iloc[-1]:,.0f} ↔ 100일선 {m100.iloc[-1]:,.0f} ({bc.iloc[-1] / m100.iloc[-1] - 1:+.0%}) · 솔라나 10일선 {s10.iloc[-1]:.1f} ↔ 30일선 {s30.iloc[-1]:.1f} · 솔라나 {sol.iloc[-1]:.1f}")
on = sg[sg].index; P(f"  규칙 상태: {'안(보유)' if sg.iloc[-1] else '밖'} · 마지막으로 켜져 있던 날 {on[-1].date()}")
P("  비트코인이 X에서 옆으로 가면 100일선이 X까지 내려오는 날:")
for X in (bc.iloc[-1], 50000, 55000, 60000, 65000, 70000):
    f = pd.concat([bc, pd.Series(X, index=pd.date_range(d + pd.Timedelta(days=1), periods=150))]); m = f.rolling(100).mean(); hit = m[(m.index > d) & (f >= m)]
    P(f"    {X:,.0f}달러: {hit.index[0].date() if len(hit) else '150일 안에 없음'}")
f = pd.concat([bc, pd.Series(bc.iloc[-1], index=pd.date_range(d + pd.Timedelta(days=1), periods=150))]); m = f.rolling(100).mean()
P("  날짜별 100일선 (비트코인이 지금 값에서 옆으로 갈 때 — 이보다 오르면 100일선도 조금 높아짐): " + " · ".join(f"{k} {m[k]:,.0f}" for k in ("2026-12-15", "2026-12-31", "2027-01-15", "2027-01-31", "2027-02-15", "2027-02-28", "2027-03-15")))
P("  솔라나가 지금 값보다 g 높은 값에서 옆으로 가면 10일선이 30일선 위로 올라서는 날:")
for g in (0.0, 0.05, 0.1, 0.2, 0.3):
    f = pd.concat([sol, pd.Series(sol.iloc[-1] * (1 + g), index=pd.date_range(sol.index[-1] + pd.Timedelta(days=1), periods=60))]); c = f.rolling(10).mean() > f.rolling(30).mean(); hit = c[(c.index > sol.index[-1]) & c]
    P(f"    {g:+.0%} ({sol.iloc[-1] * (1 + g):.1f}달러): {hit.index[0].date() if len(hit) else '60일 안에 없음'}")
fs = [(lo, run(sol if lo == SPLIT else PX["ETH"], rsig(sol if lo == SPLIT else PX["ETH"], MAIN), lo, END)["tr"][0][0]) for lo in (T0, SPLIT)]
P("  지난 두 번 첫 매수 신호 날의 비트코인: " + " | ".join(f"{lo} 저점 날 종가 {bc[lo]:,.0f} → {d1.date()} {bc[d1]:,.0f} ({bc[d1] / bc[lo] - 1:+.0%}) · 100일선 {m100[d1]:,.0f}" for lo, d1 in fs) + f" → 이번 저점 날 종가 {bc.iloc[-1]:,.0f}에 대입하면 {bc.iloc[-1] * min(bc[d1] / bc[lo] for lo, d1 in fs):,.0f} ~ {bc.iloc[-1] * max(bc[d1] / bc[lo] for lo, d1 in fs):,.0f}")
P(f"  지난 두 번은 비트코인 저점 52일 · 67일 뒤에 첫 매수 신호 → 12월 5일 저점이면 {(pd.Timestamp('2026-12-05') + pd.Timedelta(days=52)).date()} ~ {(pd.Timestamp('2026-12-05') + pd.Timedelta(days=67)).date()}")
open(os.path.join(O, "max_plan.txt"), "w").write("\n".join(out) + "\n")
