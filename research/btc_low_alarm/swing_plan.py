# -*- coding: utf-8 -*-
"""SOLT 를 상승 구간에만 들기: 비트코인 기록으로 사고파는 규칙을 시험하고, 지난 사이클의 상승 구간을 이번 달력에 옮긴다.

  1) 규칙 시험: 비트코인 일봉 종가로 신호 → 다음 미국 장 마감에 2배 상품을 사고판다 (신호는 하루 늦게 반영, 한 번 사고팔 때 0.25%)
  2) 고른 규칙이 지난 사이클에 실제로 들고 있던 구간
  3) 비트코인 사이클별 상승·조정 구간 (종가 20% 되돌림 기준) → 이번 달력
  4) 지금 상태: 규칙이 다시 사라고 하는 값
쓰는 법: python3 swing_plan.py
"""
import os
import numpy as np, pandas as pd
import fetch_alts as fa

S = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(S, "data"); O = os.path.join(S, "output")
LOW_D, COST, FEE = pd.Timestamp("2026-12-05"), 0.00073, 0.0025
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)

today = pd.Timestamp.now("UTC").tz_localize(None).normalize()
def fresh(sym, old):                                       # 최근 일봉은 마감된 것만 새로 받아 덮는다
    n = fa.klines(sym, "1d", "2026-10-01").set_index("date").close; n = n[n.index < today]
    return pd.concat([old[old.index < n.index[0]], n])
bc = fresh("BTC", pd.read_csv(os.path.join(D, "daily.csv"), parse_dates=["date"]).set_index("date").close)
a = pd.read_csv(os.path.join(D, "alts_1d.csv.gz"), parse_dates=["date"]); C = a.pivot(index="date", columns="sym", values="close")
eth, sol = fresh("ETH", C["ETH"].dropna()), fresh("SOL", C["SOL"].dropna())
t = pd.read_csv(os.path.join(D, "tv", "SOLT_1D.csv"), parse_dates=["date"]); t["day"] = t.date.dt.normalize(); t = t.set_index("day").close

# ---------- 신호 (비트코인 일봉 종가)
def ma(n, c=None): c = bc if c is None else c; return c > c.rolling(n).mean()
def trail(x, y):                                           # 든 뒤 최고 종가에서 x 내리면 팔고, 판 뒤 최저 종가에서 y 오르면 산다
    st = np.zeros(len(bc), bool); on = False; pk = tr = bc.iloc[0]
    for i, p in enumerate(bc.values):
        if on:
            pk = max(pk, p)
            if p <= pk * (1 - x): on, tr = False, p
        else:
            tr = min(tr, p)
            if p >= tr * (1 + y): on, pk = True, p
        st[i] = on
    return pd.Series(st, bc.index)
RULES = [("20일선 위", ma(20)), ("50일선 위", ma(50)), ("100일선 위", ma(100)), ("200일선 위", ma(200)), ("20일선이 50일선 위", bc.rolling(20).mean() > bc.rolling(50).mean()),
         ("고점 −10% 매도 · 저점 +10% 매수", trail(.10, .10)), ("−10% · +15%", trail(.10, .15)), ("−15% · +15%", trail(.15, .15)), ("−15% · +20%", trail(.15, .20)), ("−20% · +20%", trail(.20, .20)), ("−20% · +30%", trail(.20, .30))]

def run(close, sig, a_, b_, lev=True):
    w = close.dropna(); w = w[w.index.dayofweek < 5][a_:b_]; r = w.pct_change().dropna(); lr = (2 * r - COST).clip(lower=-1) if lev else r
    pos = sig.shift(1).reindex(w.index).ffill().shift(1).reindex(r.index).fillna(False).astype(bool)   # 전날 비트코인 종가 신호로 오늘 장 마감에 매매
    sw = pos.astype(int).diff().abs(); sw.iloc[0] = int(pos.iloc[0]); eq = ((1 + lr * pos) * (1 - FEE * sw)).cumprod(); hold = (1 + lr).cumprod()
    return dict(m=float(eq.iloc[-1]), h=float(hold.iloc[-1]), dd=float((eq / eq.cummax() - 1).min()), hdd=float((hold / hold.cummax() - 1).min()), n=int(sw.sum()), tin=float(pos.mean()), worst=float((lr * pos).min()), eq=eq, pos=pos, lr=lr, w=w)
TESTS = [("비트코인 2015→2018", bc, "2015-01-14", "2018-12-15", True), ("비트코인 2018→2022", bc, "2018-12-15", "2022-11-21", True), ("이더리움 2018→2022", eth, "2018-12-15", "2022-11-21", True),
         ("솔라나 2020-08→2022-11", sol, "2020-08-11", "2022-11-21", True), ("비트코인 2022→2026", bc, "2022-11-21", "2026-12-04", True), ("이더리움 2022→2026", eth, "2022-11-21", "2026-12-04", True),
         ("솔라나 2022→2026", sol, "2022-11-21", "2026-12-04", True), ("실제 SOLT 2025-03→2026-12", t, "2025-03-20", "2026-12-04", False)]

P("== 1. 규칙 시험: 2배 상품을 규칙대로 사고판 최종 배수 (괄호: 최대 낙폭 · 사고판 횟수) ↔ 그냥 들고 있은 값")
P("  그냥 들고 있음: " + " | ".join(f"{nm} {run(c, RULES[0][1], a_, b_, lv)['h']:.2f}배 ({run(c, RULES[0][1], a_, b_, lv)['hdd']:.0%})" for nm, c, a_, b_, lv in TESTS))
RES = {}
for rn, sg in RULES + [("솔라나 자기 50일선 위", None)]:
    row = []
    for nm, c, a_, b_, lv in TESTS:
        if sg is None and "솔라나" not in nm and "SOLT" not in nm: row.append(None); continue
        row.append(run(c, sg if sg is not None else ma(50, sol), a_, b_, lv))
    RES[rn] = row; rel = [x["m"] / x["h"] for x in row if x]
    P(f"  {rn}: " + " | ".join(f"{x['m']:.2f}배 ({x['dd']:.0%} · {x['n']}회)" if x else "—" for x in row) + f"  → 그냥 든 것보다 나은 구간 {sum(z > 1 for z in rel)}/{len(rel)} · 배율 가운데 {np.median(rel):.1f} · 최악 {min(rel):.2f}")

# ---------- 1-2. 고른 규칙(50일선) 주변 값 · 해마다
P("\n== 1-2. 50일선 규칙: 주변 값도 비슷한가 · 해마다 성적")
for n in (40, 50, 60, 70, 80):
    row = [run(c, ma(n), a_, b_, lv) for _, c, a_, b_, lv in TESTS]; rel = [x["m"] / x["h"] for x in row]
    P(f"  {n}일선: " + " | ".join(f"{x['m']:.2f}배" for x in row) + f"  → 나은 구간 {sum(z > 1 for z in rel)}/8 · 배율 가운데 {np.median(rel):.1f}")
m50 = bc.rolling(50).mean(); up = ma(50) & (m50 > m50.shift(10)); row = [run(c, up, a_, b_, lv) for _, c, a_, b_, lv in TESTS]
P("  50일선 위이고 50일선이 오르는 중일 때만: " + " | ".join(f"{x['m']:.2f}배 ({x['n']}회)" for x in row))
for nm, c, a_ in (("비트코인 2배", bc, "2013-01-01"), ("이더리움 2배", eth, "2018-01-01"), ("솔라나 2배", sol, "2020-10-01")):
    x = run(c, ma(50), a_, "2026-12-04"); sr = x["lr"] * x["pos"]
    P(f"  {nm} (규칙/그냥): " + " · ".join(f"{y} {(1 + sr[str(y)]).prod():.2f}/{(1 + x['lr'][str(y)]).prod():.2f}" for y in sorted(set(sr.index.year))))

# ---------- 2. 50일선 규칙이 들고 있던 구간
def trades(c, sg, a_, b_, lv=True):
    x = run(c, sg, a_, b_, lv); pos = x["pos"]; g = (pos != pos.shift()).cumsum(); o = []
    for _, k in pos[pos].groupby(g[pos]):
        ent = x["w"].index[x["w"].index.get_loc(k.index[0]) - 1]; o.append((ent, k.index[-1], float((1 + x["lr"][k.index]).prod() - 1), float(x["w"][k.index[-1]] / x["w"][ent] - 1)))
    return o
P("\n== 2. 50일선 규칙이 들고 있던 구간 (산 날 → 판 날 · 저점 뒤 며칠째 · 현물 · 2배 상품). ±25% 넘는 것만 적음")
BIGS = {}
for nm, c, a_, b_, lo, lv in (("솔라나 2배 2022→2026", sol, "2022-11-21", "2026-12-04", "2022-11-21", True), ("이더리움 2배 2018→2022", eth, "2018-12-15", "2022-11-21", "2018-12-15", True),
                              ("비트코인 2배 2015→2018", bc, "2015-01-14", "2018-12-15", "2015-01-14", True), ("실제 SOLT 2025-03→2026-12", t, "2025-03-20", "2026-12-04", "2022-11-21", False)):
    o = trades(c, ma(50), a_, b_, lv); lo_ = pd.Timestamp(lo); g = sorted(o, key=lambda z: -z[2]); tot = float(np.prod([1 + z[2] for z in o])); top2 = float(np.prod([1 + z[2] for z in g[:2]]))
    P(f"  {nm}: 구간 {len(o)}개 · 이익 {sum(z[2] > 0 for z in o)}개 · 가운데 {np.median([z[2] for z in o]):+.0%} · 가장 나쁜 구간 {min(z[2] for z in o):+.0%} · 전체 {tot:.1f}배 = 가장 큰 2개 {top2:.1f}배 × 나머지 {tot / top2:.2f}배")
    for e, x_, r, sr in o:
        if abs(r) >= 0.25: P(f"      {e:%Y-%m-%d} → {x_:%Y-%m-%d} ({(x_ - e).days}일 · 저점 뒤 {(e - lo_).days}~{(x_ - lo_).days}일) {'현물 ' + format(sr, '+.0%') + ' · 2배 ' if lv else 'SOLT '}{r:+.0%}")
    BIGS[nm] = [(e, x_, r, (e - lo_).days, (x_ - lo_).days) for e, x_, r, _ in o if r >= 0.4]

# ---------- 3. 큰 구간이 온 때 → 이번 달력
P(f"\n== 3. 2배 상품이 +40% 넘게 오른 보유 구간을 이번 달력에 옮기면 (저점 {LOW_D:%Y-%m-%d} 기준)")
for nm in list(BIGS)[:3]:
    P(f"  {nm}: " + " | ".join(f"{LOW_D + pd.Timedelta(days=a_):%Y-%m} ~ {LOW_D + pd.Timedelta(days=b_):%Y-%m} ({r:+.0%})" for _, _, r, a_, b_ in BIGS[nm]))
    b = max(BIGS[nm], key=lambda z: z[2]); P(f"      가장 큰 구간: 저점 뒤 {b[3]}~{b[4]}일 ({b[3] / 30.4:.0f}~{b[4] / 30.4:.0f}개월) → {LOW_D + pd.Timedelta(days=b[3]):%Y-%m} ~ {LOW_D + pd.Timedelta(days=b[4]):%Y-%m}")

# ---------- 4. 지금
P("\n== 4. 지금 (마감된 일봉 기준)")
P(f"  비트코인 종가 {bc.index[-1]:%m-%d} {bc.iloc[-1]:,.0f} · 20일선 {bc.rolling(20).mean().iloc[-1]:,.0f} · 50일선 {m50.iloc[-1]:,.0f} · 100일선 {bc.rolling(100).mean().iloc[-1]:,.0f} · 200일선 {bc.rolling(200).mean().iloc[-1]:,.0f}"
  f" → 50일선보다 {bc.iloc[-1] / m50.iloc[-1] - 1:+.0%} · 규칙은 {'보유' if ma(50).iloc[-1] else '밖'} (마지막으로 판 날 {ma(50)[::-1].idxmax():%Y-%m-%d} 다음 장)")
for L in (44000, 48000, 52000, 56000, 60000):
    x = bc.copy(); k = None
    for i in range(1, 121):
        x.loc[x.index[-1] + pd.Timedelta(days=1)] = L
        if L >= x.iloc[-50:].mean() - 1e-6: k = i; break
    P(f"  비트코인이 내일부터 {L:,} 에 머물면: " + (f"{k}일 뒤 ({bc.index[-1] + pd.Timedelta(days=k):%Y-%m-%d}) 50일선이 그 값까지 내려옴" if k else "120일 안에는 안 만남"))

# ---------- 5. 느린 규칙: 일주일(또는 한 달)에 한 번만 확인
P("\n== 5. 느린 규칙 (주봉은 월요일 09:00 KST 마감, 그날 밤 미국 장에서 매매) — 배수 (최대 낙폭 · 사고판 횟수)")
wkc = bc.resample("W-SUN").last().dropna(); wkc = wkc[wkc.index <= bc.index[-1]]; moc = bc.resample("ME").last().dropna(); moc = moc[moc.index <= bc.index[-1]]
def dly(sig): return sig.reindex(bc.index, method="ffill").fillna(False).astype(bool)
def brk(c, nh, nl):                                        # 종가가 nh 봉 가운데 가장 높으면 사고, nl 봉 가운데 가장 낮으면 판다
    return pd.Series(np.where(c >= c.rolling(nh).max(), 1.0, np.where(c <= c.rolling(nl).min(), 0.0, np.nan)), c.index).ffill().fillna(0).astype(bool)
YRS = [(pd.Timestamp(b_) - pd.Timestamp(a_)).days / 365 for _, _, a_, b_, _ in TESTS]
SLOW = [("일봉 50일선 위 (1번 규칙)", ma(50)), ("주봉 10주선 위", dly(wkc > wkc.rolling(10).mean())), ("주봉 20주선 위", dly(wkc > wkc.rolling(20).mean())), ("주봉 30주선 위", dly(wkc > wkc.rolling(30).mean())),
        ("월봉 5개월선 위", dly(moc > moc.rolling(5).mean())), ("월봉 10개월선 위", dly(moc > moc.rolling(10).mean())), ("50일선이 200일선 위", bc.rolling(50).mean() > bc.rolling(200).mean()),
        ("일봉 100일 신고가 매수 · 50일 신저가 매도", brk(bc, 100, 50)), ("주봉 20주 신고가 · 10주 신저가", dly(brk(wkc, 20, 10)))] + [(f"주봉 {h}주 신고가 · {l}주 신저가", dly(brk(wkc, h, l))) for h, l in ((8, 5), (10, 5), (10, 6), (12, 5), (15, 5))]
for rn, sg in SLOW:
    row = [run(c, sg, a_, b_, lv) for _, c, a_, b_, lv in TESTS]; rel = [x["m"] / x["h"] for x in row]
    P(f"  {rn}: " + " | ".join(f"{x['m']:.2f}배 ({x['dd']:.0%} · {x['n']}회)" for x in row) + f"  → 나은 구간 {sum(z > 1 for z in rel)}/8 · 배율 가운데 {np.median(rel):.1f} · 최악 {min(rel):.2f} · 한 해 왕복 {np.mean([x['n'] / 2 / y for x, y in zip(row, YRS)]):.1f}회")
W = dly(brk(wkc, 10, 5))
P("  고른 규칙(주봉 10주 신고가 매수 · 5주 신저가 매도)이 들고 있던 구간:")
for nm, c, a_, b_, lv in (("솔라나 2배 2022→2026", sol, "2022-11-21", "2026-12-04", True), ("이더리움 2배 2018→2022", eth, "2018-12-15", "2022-11-21", True), ("비트코인 2배 2015→2018", bc, "2015-01-14", "2018-12-15", True), ("실제 SOLT 2025-03→2026-12", t, "2025-03-20", "2026-12-04", False)):
    o = trades(c, W, a_, b_, lv); g = sorted(o, key=lambda z: -z[2]); tot = float(np.prod([1 + z[2] for z in o]))
    P(f"    {nm}: 구간 {len(o)}개 · 이익 {sum(z[2] > 0 for z in o)}개 · 가운데 {np.median([z[2] for z in o]):+.0%} · 최악 {min(z[2] for z in o):+.0%} · 전체 {tot:.1f}배 (가장 큰 2개 {float(np.prod([1 + z[2] for z in g[:2]])):.1f}배)")
    P("        " + " | ".join(f"{e:%y-%m-%d}→{x_:%y-%m-%d} {r:+.0%}" for e, x_, r, _ in o))
for nm, c, a_ in (("이더리움 2배", eth, "2018-01-01"), ("솔라나 2배", sol, "2020-10-01")):
    x = run(c, W, a_, "2026-12-04"); sr = x["lr"] * x["pos"]; P(f"    {nm} 해마다 (규칙/그냥): " + " · ".join(f"{y} {(1 + sr[str(y)]).prod():.2f}/{(1 + x['lr'][str(y)]).prod():.2f}" for y in sorted(set(sr.index.year))))
st = brk(wkc, 10, 5); P(f"  지금: {'보유' if st.iloc[-1] else '밖'} (바뀐 주 {st[st != st.shift()].index[-1]:%Y-%m-%d} 마감) · 최근 주봉 종가 " + " · ".join(f"{k:%m-%d} {v:,.0f}" for k, v in wkc.iloc[-9:].items()))
w2 = wkc.copy()
for i in range(9):
    nx = w2.index[-1] + pd.Timedelta(weeks=1); P(f"      {nx:%Y-%m-%d} 마감 주봉 (확인 {nx + pd.Timedelta(days=1):%m-%d} 월 09:00): 종가 {w2.iloc[-9:].max():,.0f} 이상이면 매수"); w2.loc[nx] = 0.0
P("      그 뒤(2027-02-07 마감 주봉부터): 직전 9주 주봉 종가 가운데 가장 높은 값 이상이면 매수")
open(os.path.join(O, "swing_plan.txt"), "w").write("\n".join(out) + "\n")
