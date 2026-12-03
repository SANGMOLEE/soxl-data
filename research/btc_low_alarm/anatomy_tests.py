# -*- coding: utf-8 -*-
"""저점 해부 — 검증 묶음.
 (가) 2013년 이후 모든 큰 하락(30% 이상)에서: 마지막 저점의 '앞 파동 대비 강도'가 정말 양극단인가
 (나) 조건 시계: 사이클 최종 저점에 공통이던 상태 조건이 저점 며칠 전에 켜졌나, 지금은 켜졌나
 (다) 1파(실현가격 구역의 첫 투매) 뒤에 실제로 벌어진 일
 (라) 72시간 −35% 이상 붕괴 전수
 (마) 온체인(보유자별 손익) — 2022 최종 저점과 이번 사이클
출력: output/anatomy_tests.txt
"""
import os
import numpy as np, pandas as pd
import anatomy_lib as al

OUT = os.path.join(al.S, "output")
L = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); L.append(s)

h = al.load_hourly()
cm = al.rd("cm_daily.csv").set_index("date")
d = h.resample("1D").agg(dict(open="first", high="max", low="min", close="last", volume="sum")).dropna()

# ───────── (가) 모든 큰 하락의 마지막 저점
P("== (가) 2013년 이후 30% 이상 하락 전부 — 그 안의 10% 파동 저점(신저가)들, 마지막 저점이 앞 파동들과 어떻게 달랐나")
maj = al.zigzag_lows(h, "2013-01-01", h.index[-1], 0.30)
mino = al.zigzag_lows(h, "2013-01-01", h.index[-1], 0.10)
rowsA = []
for did, (t_low, low, conf, pk_t, pk) in enumerate(maj):
    ws = []; run = np.inf
    for (t, lo, c_, _, _) in mino:
        if pk_t < t <= t_low and lo < run:
            if ws and (t - ws[-1][0]).total_seconds() <= 6 * 3600: ws[-1] = (t, lo)
            else: ws.append((t, lo))
            run = lo
    if not ws or abs((ws[-1][0] - t_low).total_seconds()) > 6 * 3600: ws.append((t_low, low))
    hist = []
    for k, (t, lo) in enumerate(ws):
        r = h.loc[t]; i = h.index.get_loc(t)
        f = dict(did=did, decline=f"{al.kst(pk_t,'%Y-%m-%d')} {pk:,.0f} → {al.kst(t_low,'%Y-%m-%d')} {low:,.0f}", days=(t_low - pk_t).total_seconds() / 86400, drop=low / pk - 1, n=len(ws), k=k + 1, t=t, low=lo, final=(k == len(ws) - 1), confirmed=conf is not None,
                 ratio=lo / r.rp, vx=r.vx, vx24=r.vx24, vx72=r.vx72max, dd72=r.dd72, rsi_d=r.rsi_d, to_final=low / lo - 1,
                 up1h=h.high.iloc[i + 1] / lo - 1 if i + 1 < len(h) else np.nan)
        if hist:
            f["v24_rel"] = r.vx24 / max(x["vx24"] for x in hist); f["vx_rel"] = r.vx72max / max(x["vx72"] for x in hist); f["rsi_up"] = r.rsi_d - min(x["rsi_d"] for x in hist)
            f["days_prev"] = (t - hist[-1]["t"]).total_seconds() / 86400
        hist.append(dict(t=t, vx24=r.vx24, vx72=r.vx72max, rsi_d=r.rsi_d)); rowsA.append(f)
A = pd.DataFrame(rowsA); A.to_csv(os.path.join(OUT, "anatomy_declines.csv"), index=False)
for _, g in A.groupby("did", sort=False):
    dec = g.decline.iloc[0]
    P(f" {dec} ({g['drop'].iloc[0]:+.0%}, {g['days'].iloc[0]:.0f}일, 파동 {len(g)}개){'' if g.confirmed.iloc[0] else ' — 진행 중'}")
    for r in g.itertuples():
        rel = f"24h거래 앞파동比 {r.v24_rel:4.2f} · 72h최대比 {r.vx_rel:4.2f} · RSI {r.rsi_up:+3.0f} · 앞파동 {r.days_prev:5.1f}일 뒤" if r.k > 1 else "첫 파동"
        P(f"    #{r.k} {al.kst(r.t)} {r.low:>9,.0f}{'★' if r.final else ' '} 실현가比 {r.ratio:4.2f} | 시간 {r.vx:5.1f}배 24h {r.vx24:4.1f}배 72h낙폭 {r.dd72:+4.0%} RSI {r.rsi_d:3.0f} +1h {r.up1h:+4.0%} | {rel} | 마지막 저점까지 {r.to_final:+4.0%}")
M = A[(A.k > 1) & A.confirmed]
fin = M[M.final]; non = M[~M.final]
P(f"\n 요약 (파동이 2개 이상인 끝난 하락 {fin.did.nunique()}건): 마지막 저점 {len(fin)}개 vs 중간 저점 {len(non)}개")
def cls(v):
    return "붕괴형(1.5배 이상)" if v >= 1.5 else ("조용형(0.25배 이하)" if v <= 0.25 else "중간")
for nm, g in (("마지막 저점", fin), ("중간 저점", non)):
    c = g.v24_rel.map(cls).value_counts()
    P(f"  {nm}: 붕괴형 {c.get('붕괴형(1.5배 이상)',0)} · 조용형 {c.get('조용형(0.25배 이하)',0)} · 중간 {c.get('중간',0)}  | 24h거래 앞파동比 값: " + ", ".join(f"{x:.2f}" for x in sorted(g.v24_rel)))
for lo_, hi_ in ((0.25, 1.5), (0.30, 1.5), (0.25, 1.3), (0.35, 1.3), (0.20, 2.0)):
    ext = M[(M.v24_rel <= lo_) | (M.v24_rel >= hi_)]
    P(f"  기준 ≤{lo_} 또는 ≥{hi_}: 해당 저점 {len(ext)}개 중 마지막 저점 {int(ext.final.sum())}개 · 마지막 저점 {len(fin)}개 중 {int(((fin.v24_rel <= lo_) | (fin.v24_rel >= hi_)).sum())}개 포착 · 해당 저점의 '마지막 저점까지' 중앙 {ext.to_final.median():+.1%}, 최악 {ext.to_final.min():+.1%} (중간 강도 저점은 중앙 {M[(M.v24_rel > lo_) & (M.v24_rel < hi_)].to_final.median():+.1%})")
q = M[M.v24_rel <= 0.25]; P("  조용형 저점 전부: " + ", ".join(f"{al.kst(r.t,'%Y-%m-%d')}({r.to_final:+.0%})" for r in q.itertuples()))
q = M[M.v24_rel >= 1.5]; P("  붕괴형 저점 전부: " + ", ".join(f"{al.kst(r.t,'%Y-%m-%d')}({r.to_final:+.0%})" for r in q.itertuples()))

# ───────── (나) 조건 시계
P("\n== (나) 조건 시계 — 각 조건이 그 약세장에서 처음 켜진 날(최종 저점 며칠 전) / 최종 저점일에 켜져 있었나 / 지금")
dd = d.copy(); dd["ret"] = dd.close.pct_change(); dd["sig"] = dd.ret / dd.ret.rolling(60).std().shift(1)
dd["rsi"] = al.rsi_wilder(dd.close)[0]
wk = dd.close.resample("W-SUN").last(); dd["rsi_w"] = al.rsi_wilder(wk)[0].reindex(dd.index, method="ffill")
dd["ma200w"] = dd.close.rolling(1400).mean(); dd["ath"] = dd.high.cummax()
x = cm.reindex(dd.index)
dd["mvrv"] = x.CapMVRVCur; dd["rp"] = dd.close / dd.mvrv
dd["puell7"] = x.IssTotUSD.rolling(7).mean() / x.IssTotUSD.rolling(365).mean()
dd["hashcap"] = x.HashRate.rolling(30).mean() < x.HashRate.rolling(60).mean()
dd["in_z"] = (x.FlowInExNtv - x.FlowInExNtv.rolling(90).mean().shift(1)) / x.FlowInExNtv.rolling(90).std().shift(1)
fng = al.rd("FNG.csv").set_index("date").value.reindex(dd.index)
pr = al.rd("fut_premium_1h.csv.gz").set_index("date").low.resample("1D").min().reindex(dd.index) * 1e4
oi = al.rd("fut_metrics_1h.csv.gz").set_index("date").oi_btc.resample("1D").last().reindex(dd.index); oi7 = oi / oi.rolling(7).max().shift(1) - 1
low_ratio = dd.low / dd.rp.shift(1)
CONDS = [("종가가 실현가격 아래", dd.mvrv < 1), ("저가가 실현가격의 0.9배 아래", low_ratio <= 0.90), ("저가가 실현가격의 0.8배 아래", low_ratio <= 0.80),
         ("종가가 200주선 아래", dd.close < dd.ma200w), ("주봉 RSI 30 이하", dd.rsi_w <= 30), ("일봉 RSI 20 이하", dd.rsi <= 20),
         ("5배 음봉(종가 −5σ)", dd.sig <= -5), ("퓨엘(7일) 0.5 이하", dd.puell7 <= 0.5), ("해시 항복(30일<60일)", dd.hashcap),
         ("거래소 유입 z +5 이상", dd.in_z >= 5), ("공포지수 10 이하", fng <= 10), ("선물 괴리 −100bp 이하", pr <= -100), ("미결제약정 7일 −15%", oi7 <= -0.15),
         ("고점 대비 −75%", dd.low <= dd.ath * 0.25), ("고점 대비 −55%", dd.low <= dd.ath * 0.45)]
BEAR = [("2015", "2013-12-01", "2015-01-14"), ("2018", "2017-12-17", "2018-12-15"), ("2020", "2020-02-13", "2020-03-13"), ("2022", "2021-11-10", "2022-11-21"), ("지금", "2025-10-06", str(dd.index[-1].date()))]
P("  조건                              | " + " | ".join(f"{b[0]:^22s}" for b in BEAR))
for nm, s in CONDS:
    cells = []
    for b, st, en in BEAR:
        seg = s.loc[st:en].fillna(False).astype(bool); avail = s.loc[st:en].notna().any()
        if not avail: cells.append(f"{'자료 없음':^22s}"); continue
        if not seg.any(): cells.append(f"{'켜진 적 없음':^22s}"); continue
        first = seg[seg].index[0]; ndays = int(seg.sum()); last_on = bool(seg.iloc[-3:].any())
        cells.append(f"{(pd.Timestamp(en)-first).days:>3d}일 전 첫 · {ndays:>3d}일 · {'O' if last_on else 'X'}")
    P(f"  {nm:<30s} | " + " | ".join(cells))
P("  (칸: 최종 저점 며칠 전에 처음 켜졌나 · 그 약세장에서 켜진 날수 · 저점 전 3일 안에 켜져 있었나)")
# 헛울림: 상태 조건이 전 기간에 며칠 켜졌고, 그날 종가에서 이후 최저까지
P("\n  조건이 켜진 모든 날(2012~2025)의 뒤: 그날 종가 → 이후 365일 안 최저")
fwd = dd.low[::-1].rolling(365, min_periods=1).min()[::-1].shift(-1) / dd.close - 1
for nm, s in CONDS:
    m = s.loc["2012-01-01":"2025-06-30"].fillna(False).astype(bool)
    if m.sum() < 3: P(f"   {nm}: {int(m.sum())}일"); continue
    v = fwd.loc[m[m].index].dropna()
    P(f"   {nm}: {len(v)}일 · 이후 최저 중앙 {v.median():+.0%} · −10% 안에서 멈춘 날 {(v > -0.10).mean():.0%} · 최악 {v.min():+.0%}")

# ───────── (다) 1파 뒤
P("\n== (다) 1파(실현가격 구역의 첫 투매 저점) 뒤에 벌어진 일")
W = pd.read_csv(os.path.join(OUT, "anatomy_waves.csv"), parse_dates=["t"]); W["cy"] = W.cy.astype(str)
for cy in ("2015", "2018", "2020", "2022", "2026"):
    g = W[(W.cy == cy) & (W.ratio <= 1.0)].reset_index(drop=True)
    if not len(g): continue
    w1 = g.iloc[0]; c = al.CYCLES[cy]; t1 = w1.t
    fin = g[g.final]; tf = fin.t.iloc[0] if len(fin) else None
    seg = h.loc[t1: tf if tf is not None else h.index[-1]]
    # 1파 저점 뒤 첫 되오름(다음 신저가 전까지 최고)
    nxt = g.iloc[1] if len(g) > 1 else None
    reb = h.high.loc[t1: nxt.t].max() / w1.low - 1 if nxt is not None else h.high.loc[t1:].max() / w1.low - 1
    P(f" {cy}: 1파 {al.kst(t1)} {w1.low:,.0f} (실현가比 {w1.ratio:.2f}, 시간 {w1.vx:.0f}배, 24h {w1.vx24:.1f}배, 72h낙폭 {w1.dd72:+.0%}, RSI {w1.rsi_d:.0f})")
    if nxt is not None:
        P(f"      → 되오름 최고 {reb:+.0%}, 다음 신저가까지 {(nxt.t - t1).total_seconds()/86400:.1f}일 → 실현가 아래 신저가 파동 총 {len(g)}개" + (f", 최종 저점 {al.kst(tf)} {fin.low.iloc[0]:,.0f} (1파 저가 대비 {fin.low.iloc[0]/w1.low-1:+.0%}, {(tf - t1).total_seconds()/86400:.0f}일 뒤)" if tf is not None else " (진행 중)"))
        P("      파동별: " + " → ".join(f"{al.kst(r.t,'%m-%d')} {r.low:,.0f}[시간 {r.vx:.0f}배·24h {r.vx24:.1f}배·RSI {r.rsi_d:.0f}]" for r in g.itertuples()))
    else:
        P(f"      → 지금까지 되오름 최고 {reb:+.0%} (진행 중)")

# ───────── (라) 72시간 −35% 붕괴 전수
P("\n== (라) 72시간 낙폭 −35% 이상인 시간봉 묶음 전부 (2012~) — 그 묶음의 저가 뒤")
m = h.loc["2012-01-01":]; hit = m[m.dd72 <= -0.35]
cl = [];
for t in hit.index:
    if cl and (t - cl[-1][-1]).total_seconds() <= 7 * 86400: cl[-1].append(t)
    else: cl.append([t])
for c_ in cl:
    seg = h.loc[c_[0]: c_[-1] + pd.Timedelta(hours=24)]; tl = seg.low.idxmin(); lo = seg.low.min(); i = h.index.get_loc(tl); r = h.loc[tl]
    f30 = h.low.iloc[i + 1: i + 721].min() / lo - 1; f365 = h.low.iloc[i + 1: i + 8761].min() / lo - 1
    P(f"  {al.kst(tl)} {lo:>9,.0f} 72h {r.dd72:+.0%} 시간 {r.vx:5.1f}배 24h {r.vx24:4.1f}배 꼬리 {r.wick:5.1%} +1h {h.high.iloc[i+1]/lo-1:+4.0%} 실현가比 {lo/r.rp:4.2f} → 30일 안 추가 {min(f30,0):+.0%} · 1년 안 추가 {min(f365,0):+.0%}")

# ───────── (마) 온체인 손익 (BGeometrics, 2022-11-15~)
P("\n== (마) 보유자별 손익 — 2022 최종 저점과 이번 사이클 (하루 값, 7일 늦게 공개)")
def bg(n, col=None):
    f = os.path.join(al.D, "bg", f"BG_{n}.csv")
    if not os.path.exists(f): return None
    x_ = pd.read_csv(f); x_["d"] = pd.to_datetime(x_["d"]); x_ = x_.drop_duplicates("d").set_index("d")
    c_ = col or [c for c in x_.columns if c != "unixTs"][0]
    return pd.to_numeric(x_[c_], errors="coerce")
S_ = {"LTH-SOPR": bg("lth_sopr"), "STH-SOPR": bg("sth_sopr"), "SOPR": bg("sopr"), "NUPL": bg("nupl"), "실현손실(억$)": bg("realized_loss") / 1e8 if bg("realized_loss") is not None else None,
      "손실물량(만BTC)": bg("supply_loss") / 1e4 if bg("supply_loss") is not None else None, "이익물량(만BTC)": bg("supply_profit") / 1e4 if bg("supply_profit") is not None else None,
      "STH단가": bg("sth_realized_price"), "LTH단가": bg("lth_realized_price"), "STH-MVRV": bg("sth_mvrv"), "LTH-MVRV": bg("lth_mvrv"), "퓨엘": bg("puell_multiple"), "리저브리스크": bg("reserve_risk"), "MVRV-Z": bg("mvrv_zscore")}
S_ = {k: v for k, v in S_.items() if v is not None}
days_ = ["2022-11-21", "2022-12-30", "2026-02-05", "2026-02-06", "2026-06-05", "2026-07-01", "2026-11-13", "2026-11-21", "2026-11-26", "2026-12-02"]
P("  날짜        | " + " | ".join(f"{k:>10s}" for k in S_))
for dy in days_:
    P(f"  {dy} | " + " | ".join((f"{v.get(pd.Timestamp(dy), np.nan):10.3f}" if v.get(pd.Timestamp(dy), np.nan) == v.get(pd.Timestamp(dy), np.nan) else f"{'-':>10s}") for v in S_.values()))
for k in ("LTH-SOPR", "STH-SOPR", "실현손실(억$)", "손실물량(만BTC)"):
    if k in S_:
        v = S_[k]; a = v.loc["2022-11-15":"2023-01-15"]; b = v.loc["2026-01-01":]
        P(f"  {k}: 2022-11-15~2023-01-15 최저 {a.min():.3f} / 최고 {a.max():.3f} | 2026년 최저 {b.min():.3f}({b.idxmin().date()}) / 최고 {b.max():.3f}({b.idxmax().date()}) | 최근 30일 평균 {b.iloc[-30:].mean():.3f}")
if "LTH-SOPR" in S_:
    v = S_["LTH-SOPR"]; P(f"  LTH-SOPR 1 미만 일수: 2022-11-15~2023-03-31 {int((v.loc['2022-11-15':'2023-03-31']<1).sum())}일 / 2026년 {int((v.loc['2026-01-01':]<1).sum())}일 (자료 끝 {v.index[-1].date()})")
if "STH단가" in S_ and "LTH단가" in S_:
    x_ = (S_["STH단가"] / S_["LTH단가"]).dropna(); P(f"  STH단가÷LTH단가: 2022-11-21 {x_.get(pd.Timestamp('2022-11-21'), np.nan):.2f} · 2023-01-01 {x_.get(pd.Timestamp('2023-01-01'), np.nan):.2f} · 최근 {x_.iloc[-1]:.2f} ({x_.index[-1].date()}) · 2026년 최저 {x_.loc['2026-01-01':].min():.2f}")
open(os.path.join(OUT, "anatomy_tests.txt"), "w").write("\n".join(L) + "\n")
