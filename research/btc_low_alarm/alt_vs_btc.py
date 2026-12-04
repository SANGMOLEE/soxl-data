# -*- coding: utf-8 -*-
"""비트코인만 크게 빠지고 알트는 덜 빠진(또는 되오른) 날이 과거에 있었나, 그 뒤 알트는 어떻게 됐나.

  1. 이번 급락(12월 3일)에서 비트코인과 알트의 차이
  2. 2014년 이후 비트코인 급락일에 알트가 비트코인보다 덜 빠진 날 — 얼마나 드문가, 그 뒤 경로
  3. 사이클 저점에서 알트와 비트코인 중 누가 먼저 바닥을 찍었나
  4. 지금 알트의 자리
자료: python3 fetch_alts.py  →  결과: output/alt_vs_btc.txt   (날짜는 UTC 하루 = 한국 시간 09:00~다음 날 09:00)
"""
import os
import numpy as np, pandas as pd

S = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(S, "data"); OUT = os.path.join(S, "output")
ASOF = "2026-12-03"                                     # 이 날(UTC 하루, 한국 시간 12월 4일 09:00 마감)까지의 일봉으로 계산
L = []


def P(*a):
    s = " ".join(str(x) for x in a); print(s); L.append(s)


def tv(name):
    d = pd.read_csv(os.path.join(D, "tv", name + ".csv"), parse_dates=["date"]).set_index("date").sort_index(); return d[~d.index.duplicated()].loc[:ASOF]


# ── 자료
a1 = pd.read_csv(os.path.join(D, "alts_1d.csv.gz"), parse_dates=["date"]); a1 = a1[a1.date <= ASOF]
C = a1.pivot(index="date", columns="sym", values="close"); LO = a1.pivot(index="date", columns="sym", values="low"); HI = a1.pivot(index="date", columns="sym", values="high")
OP = a1.pivot(index="date", columns="sym", values="open")
LO = LO.where(LO >= 0.5 * np.minimum(OP, C), 0.5 * np.minimum(OP, C))          # 거래소 한 곳의 순간 체결 오류(예: 2020-03-13 LINK 0.0001달러)를 잘라 낸다
bst = tv("BITSTAMP_BTCUSD_1D")
btc = pd.concat([bst.close.loc[:"2017-08-16"], C.BTC.dropna()]).sort_index(); btc_lo = pd.concat([bst.low.loc[:"2017-08-16"], LO.BTC.dropna()]).sort_index()
# 2017-08 이전 알트: 달러 가격 직접(라이트코인·이더리움) 또는 비트코인 대비 값 × 비트코인
old = {"LTC": tv("OLD_BFX_LTCUSD_1D").close, "ETH": tv("OLD_KRAKEN_ETHUSD_1D").close}
for k, f in (("XRP", "OLD_POLO_XRPBTC_1D"), ("XMR", "OLD_POLO_XMRBTC_1D"), ("DASH", "OLD_POLO_DASHBTC_1D")):
    old[k] = (tv(f).close * btc).dropna()
OLD = pd.DataFrame(old)
ALT = C.drop(columns="BTC").copy()
for k in OLD.columns:                                   # Binance 상장 전 구간을 옛 자료로 메운다
    first = ALT[k].first_valid_index() if k in ALT else None
    s = OLD[k].loc[: (first - pd.Timedelta(days=1)) if first is not None else None]
    ALT = ALT.reindex(ALT.index.union(s.index)); ALT[k] = ALT[k].combine_first(s) if k in ALT else s
ALT = ALT.sort_index(); btc = btc.reindex(ALT.index.union(btc.index)).sort_index().dropna()
RA = ALT.pct_change(fill_method=None); rb = btc.pct_change()
n_alt = RA.notna().sum(axis=1); med = RA.median(axis=1).where(n_alt >= 3)             # 알트 하루 수익률의 중앙값 (3종 이상일 때)
t2 = tv("CAP_TOTAL2_1D").close; t3 = tv("CAP_TOTAL3_1D").close; bd = tv("CAP_BTCD_1D").close; bc = tv("CAP_BTC_1D").close
r2 = t2.pct_change(); r3 = t3.pct_change(); rbc = bc.pct_change(); dbd = bd.diff()
ethbtc = tv("BINANCE_ETHBTC_1D").close
dly = pd.read_csv(os.path.join(D, "daily.csv"), parse_dates=["date"]).set_index("date")
rp = dly["rp"] if "rp" in dly else None
if rp is None:
    oc = [f for f in os.listdir(D) if f.startswith("onchain")]; rp = None
ath = btc.cummax()
idx = (1 + med.fillna(0)).cumprod().where(med.notna())                                # 알트 중앙값 지수 (같은 비중으로 매일 다시 맞춘 바구니에 가까움)
LAST = btc.index[-1]
P(f"자료: 비트코인 {btc.index[0]:%Y-%m-%d}~{LAST:%Y-%m-%d} · 알트 {ALT.shape[1]}종(중앙값 계산 가능 {med.first_valid_index():%Y-%m-%d}~) · 비트코인 제외 시가총액 {t2.index[0]:%Y-%m-%d}~")

# ── 1. 이번
P("\n== 1. 이번 급락 — 12월 3일 하루 (한국 시간 3일 09:00 ~ 4일 09:00)")
d0 = LAST
P(f"  비트코인 {rb.loc[d0]:+.1%} · 알트 중앙값 {med.loc[d0]:+.1%} ({int(n_alt.loc[d0])}종) · 차이 {med.loc[d0] - rb.loc[d0]:+.1%}p · 비트코인보다 덜 빠진 알트 {int((RA.loc[d0] > rb.loc[d0]).sum())}/{int(n_alt.loc[d0])} · 오른 알트 {int((RA.loc[d0] > 0).sum())}")
if d0 in r2.index:
    P(f"  시가총액: 비트코인 {rbc.loc[d0]:+.1%} · 비트코인 제외 {r2.loc[d0]:+.1%} · 비트코인과 이더리움 제외 {r3.loc[d0]:+.1%} · 비트코인 점유율 {bd.loc[d0]:.1f}% ({dbd.loc[d0]:+.2f}p)")
    P(f"  비트코인 점유율 하루 변화 순위: 하락 폭 {int((dbd.dropna() <= dbd.loc[d0]).sum())}위 / {dbd.notna().sum()}일 · 2019년 이후로는 {int((dbd.loc['2019':] <= dbd.loc[d0]).sum())}위 / {dbd.loc['2019':].notna().sum()}일")
P(f"  이더리움÷비트코인: {ethbtc.iloc[-1]:.5f} (하루 {ethbtc.pct_change().iloc[-1]:+.1%}, 7일 {ethbtc.iloc[-1] / ethbtc.iloc[-8] - 1:+.1%}, 30일 {ethbtc.iloc[-1] / ethbtc.iloc[-31] - 1:+.1%})")

# ── 2. 과거
P("\n== 2. 비트코인 급락일에 알트는 — 2014-05 이후 (알트 = 그날 알트 수익률의 중앙값)")
sp = (med - rb)
for th in (-0.05, -0.07, -0.10):
    e = rb[(rb <= th) & med.notna()]
    s_ = sp.loc[e.index]
    P(f"  비트코인 하루 {th:.0%} 이하: {len(e)}일 · 알트가 더 빠진 날 {int((s_ < 0).sum())}일 · 덜 빠진 날 {int((s_ > 0).sum())}일 · 3%p 이상 덜 빠진 날 {int((s_ >= .03).sum())}일 · 5%p 이상 {int((s_ >= .05).sum())}일 · 차이 중앙 {s_.median():+.1%}p")
    for a, b in (("2014", "2016"), ("2017", "2018"), ("2019", "2026")):
        s2 = s_.loc[a:b]
        P(f"     └ {a}~{b}: {len(s2)}일 중 덜 빠진 날 {int((s2 > 0).sum())}일 · 5%p 이상 덜 빠진 날 {int((s2 >= .05).sum())}일")
P(f"  이번: 비트코인 {rb.loc[d0]:+.1%}, 차이 {sp.loc[d0]:+.1%}p")


def fwd(s, d, n):
    w = s.loc[d:].iloc[1:n + 1]
    return (w.min() / s.loc[d] - 1, w.iloc[-1] / s.loc[d] - 1) if len(w) >= min(n, 5) else (np.nan, np.nan)


def lowfwd(lo, cl, d, n):
    w = lo.loc[d:].iloc[1:n + 1]
    return w.min() / cl.loc[d] - 1 if len(w) else np.nan


ALO = LO.drop(columns="BTC").reindex(ALT.index).combine_first(ALT)                # 옛 자료는 저가가 없어 종가로 대신


def coinfwd(d, n):
    """사건일 종가 대비, 그 뒤 n일 안 종목별 최저와 n일 뒤 값 → (최저의 중앙값, n일 뒤의 중앙값, 10% 넘게 더 빠진 종목 수, 종목 수)."""
    c0 = ALT.loc[d].dropna(); w = ALO.loc[d:].iloc[1:n + 1][c0.index]; e = ALT.loc[d:].iloc[1:n + 1][c0.index]
    if len(w) < min(n, 5): return np.nan, np.nan, 0, 0
    mn = (w.min() / c0 - 1).dropna(); en = (e.ffill().iloc[-1] / c0 - 1).dropna()
    return mn.median(), en.median(), int((mn <= -.10).sum()), len(mn)


P("\n  [닮은 날] 비트코인 하루 −5% 이하 · 알트 중앙값이 5%p 이상 덜 빠짐 (날짜순). 알트의 그 뒤 값은 종목별로 계산한 중앙값")
P("  날짜        | 비트코인 | 알트 중앙 | 차이   | 제외시총 | 점유율 변화 | 고점 대비 | 그 뒤 알트 지수 최저 30일·90일·1년 | 알트 30일 뒤·90일 뒤 | 그 뒤 비트코인 최저 30일·90일·1년 | 알트÷비트코인 30일 뒤·90일 뒤")
ev = rb[(rb <= -0.05) & (sp >= 0.05)].index
rel = idx / btc
rows = []
for d in ev:
    if d == d0: continue
    a30, a30e, _, _ = coinfwd(d, 30); a90, a90e, _, _ = coinfwd(d, 90); a365, _, _, _ = coinfwd(d, 365)
    b30 = lowfwd(btc_lo, btc, d, 30); b90 = lowfwd(btc_lo, btc, d, 90); b365 = lowfwd(btc_lo, btc, d, 365)
    def ratio(n):                                       # 종목별 (알트÷비트코인)의 n일 뒤 변화 → 중앙값
        c0 = ALT.loc[d].dropna(); e = ALT.loc[d:].iloc[1:n + 1][c0.index]; bb = btc.loc[d:].iloc[1:n + 1]
        return ((e.ffill().iloc[-1] / c0) / (bb.iloc[-1] / btc.loc[d]) - 1).median() if len(e) >= n else np.nan
    r30 = ratio(30); r90 = ratio(90)
    rows.append(dict(d=d, rb=rb.loc[d], med=med.loc[d], sp=sp.loc[d], a30=a30, a90=a90, a365=a365, a30e=a30e, a90e=a90e, b30=b30, b90=b90, b365=b365, r30=r30, r90=r90))
    f = lambda x, w=5: (f"{x:+.0%}" if pd.notna(x) else "-").rjust(w)
    P(f"  {d:%Y-%m-%d}  | {rb.loc[d]:+6.1%}  | {med.loc[d]:+6.1%}   | {sp.loc[d]:+5.1%}p | {f(r2.get(d, np.nan), 6)}  | {(f'{dbd.get(d, np.nan):+.2f}p' if pd.notna(dbd.get(d, np.nan)) else '-'):>8}   | {btc.loc[d] / ath.loc[d] - 1:+5.0%}    | {f(a30)} {f(a90)} {f(a365)}           | {f(a30e)} {f(a90e)}        | {f(b30)} {f(b90)} {f(b365)}          | {f(r30)} {f(r90)}")
E = pd.DataFrame(rows)
if len(E):
    P(f"  합계 {len(E)}일. 그 뒤 90일 안 알트 지수 최저: 중앙 {E.a90.median():+.0%} · 가장 나빴던 날 {E.a90.min():+.0%} · 10% 넘게 더 빠진 날 {int((E.a90 <= -.10).sum())}일 · 30% 넘게 {int((E.a90 <= -.30).sum())}일")
    P(f"          그 뒤 90일 뒤 알트 지수: 오른 날 {int((E.a90e > 0).sum())}일 / {E.a90e.notna().sum()}일 · 중앙 {E.a90e.median():+.0%}")
    P(f"          그 뒤 90일 안 비트코인 최저: 중앙 {E.b90.median():+.0%} · 가장 나빴던 날 {E.b90.min():+.0%}")
    P(f"          알트÷비트코인 90일 뒤: 오른 날(알트가 더 강했던 날) {int((E.r90 > 0).sum())}일 / {E.r90.notna().sum()}일")
    for a, b in (("2014", "2016"), ("2017", "2018"), ("2019", "2026")):
        e2 = E[(E.d >= a) & (E.d <= b + "-12-31")]
        if len(e2): P(f"     └ {a}~{b}: {len(e2)}일 · 90일 안 알트 최저 중앙 {e2.a90.median():+.0%} (가장 나빴던 날 {e2.a90.min():+.0%}) · 90일 뒤 알트 오른 날 {int((e2.a90e > 0).sum())}/{e2.a90e.notna().sum()}")

e19 = rb[(rb <= -0.05) & med.notna()].loc["2019":]
P(f"\n  2019년 이후 비트코인 하루 −5% 이하 {len(e19)}일: 알트 중앙값이 비트코인보다 덜 빠진 날 {int((sp.loc[e19.index] > 0).sum())}일 · 알트 중앙값이 플러스였던 날 {int((med.loc[e19.index] > 0).sum())}일 · 차이가 이번({sp.loc[d0]:+.1%}p) 이상이던 날 {int((sp.loc[e19.index].drop(d0, errors='ignore') >= sp.loc[d0]).sum())}일")
top = sp.loc[e19.index].sort_values(ascending=False).head(8)
P("     차이가 컸던 날: " + " · ".join(f"{k:%Y-%m-%d} 비트코인 {rb.loc[k]:+.1%}/알트 {med.loc[k]:+.1%}" for k in top.index))
e7 = rb[(rb <= -0.07) & med.notna()]
P(f"  전 기간 비트코인 하루 −7% 이하 {len(e7)}일: 알트 중앙값이 −3%보다 덜 빠진 날 {int((med.loc[e7.index] > -.03).sum())}일 ({' · '.join(f'{k:%Y-%m-%d}' for k in e7.index[med.loc[e7.index] > -.03])})")

# 약세장(고점 대비 −40% 이하)에서만
P("\n  [약세장에서만] 위 닮은 날 중 비트코인이 고점 대비 −40% 이하였던 날")
for r in rows:
    d = r["d"]
    if btc.loc[d] / ath.loc[d] - 1 <= -0.40:
        P(f"    {d:%Y-%m-%d} 비트코인 {r['rb']:+.1%} 알트 {r['med']:+.1%} | 고점 대비 {btc.loc[d] / ath.loc[d] - 1:+.0%} | 알트 최저 30일 {r['a30']:+.0%} · 90일 {r['a90']:+.0%} · 1년 {r['a365']:+.0%} | 비트코인 최저 90일 {r['b90']:+.0%} · 1년 {r['b365']:+.0%}")

# 3일 창
P("\n  [3일 창] 비트코인 3일 −10% 이하 · 알트 중앙값(3일)이 7%p 이상 덜 빠짐 — 겹치는 날은 첫날만")
rb3 = btc / btc.shift(3) - 1; m3 = (idx / idx.shift(3) - 1); s3 = m3 - rb3
e3 = rb3[(rb3 <= -0.10) & (s3 >= 0.07)].index; last = None
for d in e3:
    if last is not None and (d - last).days <= 5: last = d; continue
    last = d
    a90, a90e, _, _ = coinfwd(d, 90); b90 = lowfwd(btc_lo, btc, d, 90)
    P(f"    {d:%Y-%m-%d} 비트코인 3일 {rb3.loc[d]:+.1%} · 알트 {m3.loc[d]:+.1%} | 고점 대비 {btc.loc[d] / ath.loc[d] - 1:+.0%} | 90일 안 알트 최저 {a90:+.0%} · 90일 뒤 {a90e:+.0%} | 90일 안 비트코인 최저 {b90:+.0%}" if pd.notna(a90) else f"    {d:%Y-%m-%d} 비트코인 3일 {rb3.loc[d]:+.1%} · 알트 {m3.loc[d]:+.1%} (이번)")

# 점유율 급락일
P("\n  [비트코인 점유율이 하루 1.0%p 넘게 떨어진 날 중 비트코인이 −3% 이하였던 날]")
e4 = dbd[(dbd <= -1.0) & (rbc <= -0.03)].index.difference([pd.Timestamp("2017-07-14")])      # 2017-07-14는 지수 산출 방식이 바뀐 날
for d in e4:
    a90, a90e = fwd(t2, d, 90)
    P(f"    {d:%Y-%m-%d} 점유율 {dbd.loc[d]:+.2f}p · 비트코인 {rbc.loc[d]:+.1%} · 비트코인 제외 {r2.loc[d]:+.1%} | 90일 안 제외시총 최저 {a90:+.0%} · 90일 뒤 {a90e:+.0%}" if pd.notna(a90) else f"    {d:%Y-%m-%d} 점유율 {dbd.loc[d]:+.2f}p · 비트코인 {rbc.loc[d]:+.1%} · 비트코인 제외 {r2.loc[d]:+.1%} (이번)")

# ── 3. 사이클 저점의 순서
P("\n== 3. 사이클 저점에서 누가 먼저 바닥을 찍었나 (약세장 구간 안의 최저일)")
CY = [("2015", "2014-06-01", "2015-12-31", "2015-01-14", "2014-10-05"), ("2018", "2018-01-01", "2019-12-31", "2018-12-15", "2018-11-20"),
      ("2020", "2020-02-15", "2020-06-30", "2020-03-13", "2020-03-12"), ("2022", "2021-11-10", "2023-12-31", "2022-11-21", "2022-06-14")]
for cy, a, b, fl, first in CY:
    fl = pd.Timestamp(fl); first = pd.Timestamp(first)
    w2 = t2.loc[a:b]; w3 = t3.loc[a:b] if len(t3.loc[a:b]) > 30 else None; wi = idx.loc[a:b]
    P(f"  [{cy}] 비트코인 최종 저점 {fl:%Y-%m-%d}")
    P(f"     비트코인 제외 시가총액 최저일 {w2.idxmin():%Y-%m-%d} ({(w2.idxmin() - fl).days:+d}일) · " + (f"비트코인·이더리움 제외 {w3.idxmin():%Y-%m-%d} ({(w3.idxmin() - fl).days:+d}일) · " if w3 is not None else "") + f"알트 중앙값 지수 {wi.idxmin():%Y-%m-%d} ({(wi.idxmin() - fl).days:+d}일)")
    # 종목별
    lw = LO.drop(columns="BTC").loc[a:b]; ok = [c for c in lw.columns if lw[c].loc[:fl].notna().sum() >= 150 or (cy == "2020" and lw[c].notna().sum() > 60)]
    if cy == "2015":
        lw = OLD.loc[a:b]; ok = [c for c in lw.columns if lw[c].loc[:fl].notna().sum() >= 100]
        ok = [c for c in ok if (lw[c].idxmin() - lw[c].first_valid_index()).days > 7]          # 시세 기록 첫 주가 최저로 잡히는 종목(리플)은 뺀다
    if ok:
        dd = (lw[ok].idxmin() - fl).dt.days
        bef = dd[dd < -7]; same = dd[(dd >= -7) & (dd <= 7)]; aft = dd[dd > 7]
        P(f"     종목별({len(ok)}종) 최저일: 비트코인보다 7일 넘게 먼저 {len(bef)}종 · 앞뒤 7일 안 {len(same)}종 · 7일 넘게 나중 {len(aft)}종")
        if len(bef): P("       먼저: " + " · ".join(f"{k}({v:+d}일)" for k, v in bef.sort_values().items()))
        if len(aft): P("       나중: " + " · ".join(f"{k}({v:+d}일)" for k, v in aft.sort_values().items()))
    # 첫 투매 → 최종 저점
    if first in btc.index and cy != "2020":
        bl0 = btc_lo.loc[first:first + pd.Timedelta(days=1)].min(); blf = btc_lo.loc[fl - pd.Timedelta(days=1):fl + pd.Timedelta(days=1)].min()
        srcL = OLD if cy == "2015" else LO.drop(columns="BTC")
        cols = [c for c in srcL.columns if pd.notna(srcL[c].get(first, np.nan))]
        l0 = srcL[cols].loc[first:first + pd.Timedelta(days=1)].min(); lf = srcL[cols].loc[first + pd.Timedelta(days=2):fl + pd.Timedelta(days=1)].min()
        ch = (lf / l0 - 1).dropna()
        if len(ch):
            P(f"     실현가격 아래 첫 투매({first:%Y-%m-%d}) 저가 → 최종 저점까지: 비트코인 {blf / bl0 - 1:+.0%} · 알트({len(ch)}종) 그 사이 최저 중앙 {ch.median():+.0%} · 첫 투매 저가를 지킨 알트 {int((ch >= 0).sum())}종 · 비트코인보다 덜 빠진 알트 {int((ch > blf / bl0 - 1).sum())}종")
            P("       " + " · ".join(f"{k} {v:+.0%}" for k, v in ch.sort_values(ascending=False).items()))
        P(f"     비트코인 제외 시가총액(종가): 첫 투매일 → 최종 저점일 {t2.asof(fl) / t2.asof(first) - 1:+.0%} · 그 사이 최저 {t2.loc[first:fl].min() / t2.asof(first) - 1:+.0%} · 이더리움÷비트코인 {ethbtc.asof(fl) / ethbtc.asof(first) - 1:+.0%}" if first >= ethbtc.index[0] else f"     비트코인 제외 시가총액(종가): 첫 투매일 → 최종 저점일 {t2.asof(fl) / t2.asof(first) - 1:+.0%} · 그 사이 최저 {t2.loc[first:fl].min() / t2.asof(first) - 1:+.0%}")
    # 비트코인 최종 저점 뒤 알트가 더 내려갔나
    aft2 = t2.loc[fl:fl + pd.Timedelta(days=365)]
    P(f"     비트코인 최종 저점 뒤 1년: 비트코인 제외 시가총액 최저 {aft2.min() / t2.asof(fl) - 1:+.0%} ({aft2.idxmin():%Y-%m-%d}) · 알트 중앙값 지수 최저 {idx.loc[fl:fl + pd.Timedelta(days=365)].min() / idx.asof(fl) - 1:+.0%}")

# ── 4. 지금 알트의 자리
P("\n== 4. 지금 알트의 자리")
cur = C.iloc[-1].drop("BTC").dropna(); athA = HI.drop(columns="BTC").max()
fa = (cur / athA[cur.index] - 1)
P(f"  알트 {len(cur)}종 고점 대비: 중앙 {fa.median():+.0%} · −90% 이하 {int((fa <= -.9).sum())}종 · −80% 이하 {int((fa <= -.8).sum())}종 / 비트코인 {btc.iloc[-1] / btc.max() - 1:+.0%}")
for nm, s in (("비트코인 제외 시가총액", t2), ("비트코인·이더리움 제외", t3), ("비트코인 시가총액", bc)):
    pk = s.loc["2021":].max(); pkd = s.loc["2021":].idxmax(); y = s.loc["2026"]
    P(f"  {nm}: 고점({pkd:%Y-%m-%d}) 대비 {s.iloc[-1] / pk - 1:+.0%} · 올해 종가 최저 {y.min() / pk - 1:+.0%} ({y.idxmin():%m-%d}) · 지금은 올해 최저보다 {s.iloc[-1] / y.min() - 1:+.1%}")
for cy, pk0, lowd in (("2018", "2018-01-07", "2018-12-15"), ("2022", "2021-11-10", "2022-11-21")):
    P(f"  (비교) {cy} 약세장 비트코인 제외 시가총액 고점 대비 최저: {t2.loc[pk0:pd.Timestamp(lowd) + pd.Timedelta(days=60)].min() / t2.loc[pd.Timestamp(pk0) - pd.Timedelta(days=200):pk0].max() - 1:+.0%} · 비트코인·이더리움 제외 {t3.loc[pk0:pd.Timestamp(lowd) + pd.Timedelta(days=60)].min() / t3.loc[pd.Timestamp(pk0) - pd.Timedelta(days=200):pk0].max() - 1:+.0%}")
P(f"  비트코인 점유율: 지금 {bd.iloc[-1]:.1f}% · 올해 최고 {bd.loc['2026'].max():.1f}% ({bd.loc['2026'].idxmax():%m-%d}) · 30일 전 {bd.iloc[-31]:.1f}% · 1년 전 {bd.iloc[-366]:.1f}%")
P(f"  이더리움÷비트코인: 지금 {ethbtc.iloc[-1]:.5f} · 올해 최저 {ethbtc.loc['2026'].min():.5f} ({ethbtc.loc['2026'].idxmin():%m-%d}) · 올해 최고 {ethbtc.loc['2026'].max():.5f} ({ethbtc.loc['2026'].idxmax():%m-%d})")
# 올해 저점 날짜 분포
y = LO.drop(columns="BTC").loc["2026"].dropna(axis=1, how="all"); y = y[[c for c in y.columns if pd.notna(C[c].iloc[-1])]]; yl = y.idxmin().dropna()
vc = yl.dt.strftime("%m-%d").value_counts().head(8)
P("  알트 올해 최저일 분포: " + " · ".join(f"{k} {v}종" for k, v in vc.items()))
nowlow = (C.iloc[-1][y.columns] / y.min() - 1).dropna()
P(f"  지금 값이 올해 최저보다: 중앙 {nowlow.median():+.0%} · 5% 안 {int((nowlow <= .05).sum())}종 · 10% 안 {int((nowlow <= .10).sum())}종 / {len(nowlow)}종 · 비트코인 {btc.iloc[-1] / btc_lo.loc['2026'].min() - 1:+.1%}")

# 스테이블코인을 뺀 알트 시가총액 (시가총액 지수에는 달러 스테이블코인이 들어 있어 하락이 작게 보인다)
try:
    st = tv("STABLE_1D").close; x2 = (t2 - st).dropna(); x2 = x2[x2 > 0]
    pk = x2.loc["2021":].max(); y = x2.loc["2026"]
    P(f"  스테이블코인을 뺀 알트 시가총액: 12월 3일 하루 {x2.pct_change().iloc[-1]:+.1%} · 고점({x2.loc['2021':].idxmax():%Y-%m-%d}) 대비 {x2.iloc[-1] / pk - 1:+.0%} · 올해 종가 최저 {y.idxmin():%m-%d} · 지금은 그보다 {x2.iloc[-1] / y.min() - 1:+.1%} · 스테이블코인 비중 {st.iloc[-1] / t2.iloc[-1]:.0%}")
except Exception as e:
    P("  스테이블코인 자료 없음", e)

# ── 5. 비트코인이 더 빠진 달에 알트는
P("\n== 5. 비트코인이 한 달(30일)에 −15% 이하로 빠진 구간에서 알트는 — 2018년 이후, 겹치지 않게")
r30b = btc.shift(-30) / btc - 1; d = pd.Timestamp("2018-01-01"); n = up = less = 0; meds = []
while d <= btc.index[-31]:
    if d in r30b.index and r30b.loc[d] <= -0.15:
        c0 = ALT.loc[d].dropna(); e = ALT.loc[d:].iloc[30][c0.index]; ra = (e / c0 - 1).dropna()
        n += 1; meds.append(ra.median()); up += int(ra.median() > 0); less += int(ra.median() > r30b.loc[d])
        P(f"    {d:%Y-%m-%d}~ 비트코인 {r30b.loc[d]:+.0%} · 알트 중앙 {ra.median():+.0%} · 오른 알트 {int((ra > 0).sum())}/{len(ra)} · 비트코인보다 덜 빠진 알트 {int((ra > r30b.loc[d]).sum())}/{len(ra)}")
        d += pd.Timedelta(days=30)
    else:
        d += pd.Timedelta(days=1)
P(f"  합계 {n}구간: 알트 중앙값이 오른 구간 {up} · 비트코인보다 덜 빠진 구간 {less} · 알트 중앙값의 중앙 {np.median(meds):+.0%} · 가장 나빴던 구간 {min(meds):+.0%} · 가장 좋았던 구간 {max(meds):+.0%}")

# ── 6. 이번 급락의 시간별 모습 (시간봉)
P("\n== 6. 이번 급락 — 급락 직전(12월 3일 12시 봉 종가) 대비, 한국 시간")
h1 = pd.read_csv(os.path.join(D, "alts_1h.csv.gz"), parse_dates=["date"]); h1 = h1[h1.date <= pd.Timestamp(ASOF) + pd.Timedelta(hours=23)]
pre = pd.Timestamp("2026-12-03 03:00"); KST = pd.Timedelta(hours=9); rows6 = []
for sy, g in h1.groupby("sym"):
    g = g.set_index("date").sort_index()
    if pre not in g.index: continue
    p0 = g.close.loc[pre]; w = g.loc[pre + pd.Timedelta(hours=1):]; lo = w.low.min(); now = g.close.iloc[-1]
    prev = LO[sy].loc["2026-01-01":"2026-12-02"].min() if sy in LO else np.nan
    rows6.append(dict(sym=sy, drop=lo / p0 - 1, tlo=(w.low.idxmin() + KST).strftime("%d일 %H시"), now=now / p0 - 1, rec=(now - lo) / (p0 - lo), frlow=now / lo - 1, newlow=bool(lo < prev), vsprev=lo / prev - 1, m30=now / g.close.iloc[0] - 1))
T6 = pd.DataFrame(rows6).set_index("sym"); b6 = T6.loc["BTC"]; A6 = T6.drop("BTC")
P(f"  시간봉 마지막: {(h1.date.max() + KST + pd.Timedelta(hours=1)):%m-%d %H:%M} 마감")
P("  종목 | 저점까지 | 저점 시각 | 지금 | 낙폭 중 되찾은 몫 | 저점 대비 | 12월 3일에 올해 신저가 | 11월 1일 대비")
for sy in ["BTC", "ETH", "BNB", "XRP", "SOL", "DOGE", "ADA", "TRX", "LINK", "AVAX", "LTC", "BCH", "DOT", "SUI", "ZEC", "ALGO", "NEAR", "HBAR"]:
    if sy in T6.index:
        r = T6.loc[sy]; P(f"  {sy:<5}| {r['drop']:+6.1%} | {r.tlo} | {r.now:+6.1%} | {r.rec:5.0%} | {r.frlow:+6.1%} | {'예 (' + format(r.vsprev, '+.1%') + ')' if r.newlow else '아니오'} | {r.m30:+.0%}")
P(f"  알트 {len(A6)}종: 저점까지 중앙 {A6['drop'].median():+.1%} (비트코인 {b6['drop']:+.1%}) · 지금 중앙 {A6.now.median():+.1%} (비트코인 {b6.now:+.1%}) · 되찾은 몫 중앙 {A6.rec.median():.0%} (비트코인 {b6.rec:.0%})")
P(f"    급락 전 값을 되찾은 알트 {int((A6.now >= 0).sum())}종 · −3% 안 {int((A6.now >= -.03).sum())}종 · 비트코인보다 덜 빠진 알트 {int((A6['drop'] > b6['drop']).sum())}종 · 12월 3일에 올해 신저가를 찍은 알트 {int(A6.newlow.sum())}종 · 지금 값이 그 저점의 5% 안 {int((A6.frlow <= .05).sum())}종 · 10% 안 {int((A6.frlow <= .10).sum())}종")
P(f"    11월 1일 대비: 알트 중앙 {A6.m30.median():+.0%} · 비트코인 {b6.m30:+.0%}")

# ── 7. 비트코인의 실현가격 아래 첫 투매보다 먼저 바닥을 찍은 알트가 있었나 / 비트코인 파동 저점마다 알트 몇 종이 함께 신저가였나
P("\n== 7. 알트의 바닥 시점 — 종목별  (2015년은 2014-06 이후만: 그 앞은 갓 나온 코인의 첫 시세가 최저로 잡힌다)")
A7 = LO.drop(columns="BTC"); tot = early = kept = keptn = 0
for cy, a, first, fl, src in (("2015", "2014-06-01", "2014-10-05", "2015-01-14", OLD), ("2018", "2018-01-01", "2018-11-20", "2018-12-15", A7),
                              ("2020", "2020-02-13", "2020-03-12", "2020-03-13", A7), ("2022", "2021-11-10", "2022-06-13", "2022-11-21", A7)):
    first = pd.Timestamp(first); fl = pd.Timestamp(fl); w = src.loc[a:fl + pd.Timedelta(days=7)]
    ok = [c for c in w.columns if w[c].loc[:first].notna().sum() >= (20 if cy == "2020" else 90)]
    dmin = w[ok].idxmin()
    e = dmin[dmin < first - pd.Timedelta(days=3)]; mid = dmin[(dmin >= first - pd.Timedelta(days=3)) & (dmin < fl - pd.Timedelta(days=7))]; same = dmin[dmin >= fl - pd.Timedelta(days=7)]
    after = src.loc[fl + pd.Timedelta(days=8):fl + pd.Timedelta(days=372)][ok].min(); lower = int((after < w[ok].min()).sum())
    tot += len(ok); early += len(e)
    P(f"  [{cy}] 알트 {len(ok)}종 — 비트코인 최종 저점까지의 최저일: 첫 투매({first:%m-%d})보다 먼저 {len(e)}종{' (' + ' · '.join(e.index) + ')' if len(e) else ''} · 첫 투매와 최종 저점 사이 {len(mid)}종 · 최종 저점 앞뒤 7일 {len(same)}종 | 그 뒤 1년 안에 더 낮은 값을 찍은 알트 {lower}종")
    if len(mid): P("      사이: " + " · ".join(f"{k} {v:%m-%d}" for k, v in mid.sort_values().items()))
P(f"  합계 {tot}개(종목 × 사이클) 중 비트코인의 첫 투매보다 먼저 바닥을 찍은 것 {early}개")
P("  [비트코인 파동 저점일(앞뒤 1일)에 알트 몇 종이 함께 그 약세장 신저가를 찍었나]  ★ = 사이클 최종 저점")
for cy, (st0, ds) in {"2018": ("2018-01-07", ["2018-11-20", "2018-11-25", "2018-12-07", "2018-12-15★"]),
                      "2022": ("2021-11-10", ["2022-05-12", "2022-06-13", "2022-06-18", "2022-11-09", "2022-11-21★"]),
                      "2026": ("2025-10-07", ["2026-02-05", "2026-06-05", "2026-07-01", "2026-11-21", "2026-12-03"])}.items():
    for d_ in ds:
        d = pd.Timestamp(d_.rstrip("★")); win = A7.loc[d - pd.Timedelta(days=1):d + pd.Timedelta(days=1)]; prev = A7.loc[st0:d - pd.Timedelta(days=2)]
        ok = [c for c in A7.columns if prev[c].notna().sum() >= 60 and win[c].notna().any()]
        new = win[ok].min() < prev[ok].min(); gap = win[ok].min() / prev[ok].min() - 1
        bb = LO.BTC.loc[d - pd.Timedelta(days=1):d + pd.Timedelta(days=1)].min() / LO.BTC.loc[st0:d - pd.Timedelta(days=2)].min() - 1
        P(f"    {cy} {d_:<11} 비트코인이 앞 저가를 {bb:+.0%} · 함께 신저가인 알트 {int(new.sum())}/{len(ok)} ({new.mean():.0%}) · 알트의 앞 저가 대비 중앙 {gap.median():+.0%}")

open(os.path.join(OUT, "alt_vs_btc.txt"), "w").write("\n".join(L) + "\n")
