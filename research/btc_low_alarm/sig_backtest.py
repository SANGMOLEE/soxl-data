# -*- coding: utf-8 -*-
"""실시간 저점 신호의 과거 시험 (시간봉).  — 알람 설계를 위한 조사용. 알람 본체가 아니다.

신호는 모두 '시간봉이 마감되는 순간' 그때까지의 자료만으로 판정한다(뒤늦은 정보 없음).

 구역(Z)   : 시간봉 저가 ≤ 실현가격(하루 전 값) × ZONE
 투매(A)   : 최근 3시간 안에 '거래량 K배 이상 + 30일 신저가' 시간봉이 있고,
             지금 봉이 그 저가에서 W 이상 되올라 마감   → "투매 저점 후보"
 조용(B)   : 마지막 투매 뒤 7일 이상 지났고, 투매 뒤 최저가를 새로 깨는데(신저가)
             최근 24시간 거래량이 조용하고(최대 Q배 이하), 일봉 RSI가 투매 때 최저보다 5 이상 높다 → "조용한 신저가 후보"

출력: output/sig_backtest.txt
"""
import os, sys
import numpy as np, pandas as pd

S = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(S, "output"); os.makedirs(OUT, exist_ok=True)
L = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); L.append(s)

h = pd.read_csv(os.path.join(S, "data", "hourly.csv.gz")); h["date"] = pd.to_datetime(h["date"], format="mixed")
h = h.drop_duplicates("date").set_index("date").sort_index()
oc = pd.read_csv(os.path.join(S, "data", "onchain.csv"), parse_dates=["date"]).set_index("date")
rp = oc["realized_price"].shift(1).reindex(h.index, method="ffill")          # 하루 늦게 아는 값
h["rp"] = rp
h["vx"] = h.volume / h.volume.rolling(720, min_periods=300).median().shift(1)
h["lo30"] = h.low.rolling(720, min_periods=300).min().shift(1)
h["newlow"] = h.low <= h.lo30
h["ath"] = h.high.cummax()

# 살아 있는 일봉 RSI(14): 어제까지의 일봉 + 지금 가격
dc = h.close.resample("1D").last().dropna()
dlt = dc.diff(); up = dlt.clip(lower=0); dn = -dlt.clip(upper=0)
ag = up.ewm(alpha=1 / 14, adjust=False).mean(); al = dn.ewm(alpha=1 / 14, adjust=False).mean()
prev_c = dc.shift(1).reindex(h.index, method="ffill"); pag = ag.shift(1).reindex(h.index, method="ffill"); pal = al.shift(1).reindex(h.index, method="ffill")
day0 = h.index.normalize()
prev_c = pd.Series(dc.shift(1).reindex(day0).values, index=h.index); pag = pd.Series(ag.shift(1).reindex(day0).values, index=h.index); pal = pd.Series(al.shift(1).reindex(day0).values, index=h.index)
chg = h.close - prev_c
lag_ = (pag * 13 + chg.clip(lower=0)) / 14; lal_ = (pal * 13 + (-chg.clip(upper=0))) / 14
h["rsi"] = 100 - 100 / (1 + lag_ / lal_)

CYC = [("2015", "2014-09-01", "2015-10-31", "2015-01-14"), ("2018", "2018-11-01", "2019-04-30", "2018-12-15"),
       ("2020", "2020-03-01", "2020-04-30", "2020-03-13"), ("2022", "2022-05-01", "2023-01-31", "2022-11-21")]


def run(K=10, W=0.015, ZONE=1.03, Q=5, quiet_days=7, tag=""):
    lo = h.low.values; cl = h.close.values; vx = h.vx.values; nl = h.newlow.values; rpv = h.rp.values; rsi = h.rsi.values; idx = h.index
    cap = (vx >= K) & nl                                   # 투매 시간봉
    A = []; B = []
    last_cap_i = None; ep_low = np.inf; ep_rsi = np.inf; lastA_ref = None; lastA_i = -10 ** 9; lastB_px = None; lastB_i = -10 ** 9
    run_low = np.inf                                        # 마지막 투매 이후 최저
    for i in range(800, len(h)):
        inzone = lo[i] <= rpv[i] * ZONE if rpv[i] == rpv[i] else False
        if cap[i] and inzone:
            if last_cap_i is None or i - last_cap_i > 24 * 30: ep_low = np.inf; ep_rsi = np.inf   # 새 투매 국면
            last_cap_i = i
        if last_cap_i is not None and i - last_cap_i <= 72:  # 투매 국면(72시간) 안의 최저·최저 RSI
            ep_low = min(ep_low, lo[i]); ep_rsi = min(ep_rsi, rsi[i]) if rsi[i] == rsi[i] else ep_rsi
        # ── A: 최근 3봉 안 투매 + 되올림 마감
        j0 = max(0, i - 2)
        if inzone and cap[j0:i + 1].any():
            ref = lo[j0:i + 1].min()
            if cl[i] >= ref * (1 + W) and (lastA_ref is None or ref < lastA_ref * 0.999 or i - lastA_i > 24 * 14):
                A.append((idx[i], cl[i], ref, np.nanmax(vx[j0:i + 1]))); lastA_ref = ref; lastA_i = i
        # ── B: 조용한 신저가
        if last_cap_i is not None and inzone and i - last_cap_i >= quiet_days * 24 and i - last_cap_i <= 24 * 200:
            lowsince = lo[last_cap_i:i].min()
            if lo[i] < lowsince and np.nanmax(vx[i - 23:i + 1]) <= Q and rsi[i] >= ep_rsi + 5:
                if lastB_px is None or cl[i] < lastB_px * 0.98 or i - lastB_i > 24:
                    B.append((idx[i], cl[i], lo[i], np.nanmax(vx[i - 23:i + 1]), rsi[i], ep_rsi)); lastB_px = cl[i]; lastB_i = i
    return A, B


def report(A, B, title):
    P(f"\n=== {title}")
    tot = dict(A=0, B=0)
    for cy, s, e, lowd in CYC:
        w = h.loc[s:e]; t0 = pd.Timestamp(lowd); ww = h.loc[t0 - pd.Timedelta(days=2): t0 + pd.Timedelta(days=2)]
        lt = ww.low.idxmin(); lp = ww.low.min()
        a = [x for x in A if pd.Timestamp(s) <= x[0] <= pd.Timestamp(e) + pd.Timedelta(hours=23)]
        b = [x for x in B if pd.Timestamp(s) <= x[0] <= pd.Timestamp(e) + pd.Timedelta(hours=23)]
        tot["A"] += len(a); tot["B"] += len(b)
        P(f"-- {cy}: 진짜 저점 {lt:%Y-%m-%d %H}시(UTC) {lp:,.0f} | 투매 후보 {len(a)}번, 조용한 신저가 후보 {len(b)}번")
        ev = sorted([("투매", x[0], x[1], x[2], x[3]) for x in a] + [("조용", x[0], x[1], x[2], x[3]) for x in b], key=lambda z: z[1])
        for kind, t, px, ref, v in ev:
            fut = h.low.loc[t: pd.Timestamp(e) + pd.Timedelta(hours=23)].min()        # 울린 뒤 그 약세장 끝까지 최저
            dh = (t - lt).total_seconds() / 3600
            mark = "  ◀ 진짜 저점" if abs(dh) <= 3 and ref <= lp * 1.03 else ""
            P(f"   {kind} {t:%Y-%m-%d %H}시  울린 값 {px:>9,.0f} (기준 저가 {ref:>9,.0f}, 거래량 {v:4.1f}배)  진짜 저점까지 {lp/px-1:+6.1%}  · 울린 뒤 최저 {fut/px-1:+6.1%} · 저점과 {dh:+7.0f}시간{mark}")
    return tot


if __name__ == "__main__":
    for K, W in ((10, 0.015), (8, 0.015), (15, 0.015), (10, 0.0), (10, 0.03)):
        A, B = run(K=K, W=W)
        report(A, B, f"구역 = 실현가격×1.03 이하 · 투매 거래량 {K}배 이상 · 되올림 {W:.1%} · 조용 기준 5배 이하")
    # 지금
    A, B = run()
    P("\n=== 이번 약세장 (2026-06 ~ 지금) — 기본 설정")
    for kind, lst in (("투매", A), ("조용", B)):
        for x in lst:
            if x[0] >= pd.Timestamp("2026-01-01"): P(f"   {kind} {x[0]:%Y-%m-%d %H}시 울린 값 {x[1]:,.0f} (기준 저가 {x[2]:,.0f}, 거래량 {x[3]:.1f}배)")
    t = h.tail(6)[["open", "high", "low", "close", "vx", "rp", "rsi", "newlow"]]
    P("\n최근 6시간:"); P(t.round({"open": 0, "high": 0, "low": 0, "close": 0, "vx": 1, "rp": 0, "rsi": 1}).to_string())
    open(os.path.join(OUT, "sig_backtest.txt"), "w").write("\n".join(L) + "\n")
