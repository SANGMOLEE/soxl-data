# -*- coding: utf-8 -*-
"""저점 해부 공용 도구: 자료 읽기, 지표 계산, 파동(지그재그) 저점 찾기.
모든 지표는 '그 시각까지의 자료'만 쓴다(뒤늦은 정보 없음). 시각은 UTC, 보고서에서 한국 시간으로 바꾼다.
"""
import os
import numpy as np, pandas as pd

S = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(S, "data")


def rd(name, datecol="date"):
    d = pd.read_csv(os.path.join(D, name)); d[datecol] = pd.to_datetime(d[datecol], format="mixed"); return d


def rsi_wilder(close, n=14):
    dlt = close.diff(); up = dlt.clip(lower=0); dn = -dlt.clip(upper=0)
    ag = up.ewm(alpha=1 / n, adjust=False).mean(); al = dn.ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + ag / al), ag, al


def load_hourly():
    """시간봉 + 그 시각에 알 수 있는 지표들."""
    h = rd("hourly.csv.gz").drop_duplicates("date").set_index("date").sort_index()
    if os.path.exists(os.path.join(D, "hourly_full.csv.gz")):                       # Binance 구간: 체결 수·시장가 매수량
        f = rd("hourly_full.csv.gz").drop_duplicates("date").set_index("date")
        h["trades"] = f["trades"].reindex(h.index); h["tbb"] = f["taker_buy_base"].reindex(h.index)
        h.loc[h.src != "binance", ["trades", "tbb"]] = np.nan
    oc = rd("onchain.csv").set_index("date")
    h["rp"] = oc["realized_price"].shift(1).reindex(h.index, method="ffill")       # 하루 늦게 아는 값
    h["ath"] = h.high.cummax()
    # 거래량 배수
    med = h.volume.rolling(720, min_periods=300).median().shift(1)
    h["vx"] = h.volume / med
    v24 = h.volume.rolling(24).sum(); h["vx24"] = v24 / v24.rolling(720, min_periods=300).median().shift(24)
    h["vx72max"] = h.vx.rolling(72, min_periods=1).max()
    # 낙폭
    for n, k in ((24, "dd24"), (72, "dd72"), (168, "dd7d"), (720, "dd30d")):
        h[k] = h.low / h.high.rolling(n, min_periods=1).max() - 1
    h["wick"] = (np.minimum(h.open, h.close) - h.low) / h.low
    h["ret"] = h.close / h.open - 1
    # 시간봉 RSI
    h["rsi_h"] = rsi_wilder(h.close)[0]
    # 살아 있는 일봉 RSI·주봉 RSI (어제/지난주까지 + 지금 가격)
    for rule, key in (("1D", "rsi_d"), ("W-SUN", "rsi_w")):
        c = h.close.resample(rule).last().dropna(); dlt = c.diff()
        ag = dlt.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(); al = (-dlt.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
        idx = c.index.searchsorted(h.index, side="left")                           # 지금 봉이 속한 기간의 위치
        idx = np.clip(idx, 1, len(c) - 1); prev = idx - 1
        pc = c.values[prev]; pag = ag.values[prev]; pal = al.values[prev]
        chg = h.close.values - pc
        lag = (pag * 13 + np.clip(chg, 0, None)) / 14; lal = (pal * 13 + np.clip(-chg, 0, None)) / 14
        h[key] = 100 - 100 / (1 + lag / lal)
    # 일봉 변동성 대비 24시간 수익(σ)
    dc = h.close.resample("1D").last().dropna(); sig = dc.pct_change().rolling(60).std().shift(1)
    h["sig60"] = sig.reindex(h.index.normalize()).values
    h["ret24"] = h.close / h.close.shift(24) - 1
    h["sig24"] = h.ret24 / h.sig60
    # 장기 이동평균(일봉 종가 기준, 어제까지)
    h["ma200"] = dc.rolling(200).mean().shift(1).reindex(h.index.normalize()).values
    h["ma200w"] = dc.rolling(1400).mean().shift(1).reindex(h.index.normalize()).values
    # 시장가 매수 비중
    if "tbb" in h: h["tb"] = h.tbb / h.volume; h["tb24"] = h.tbb.rolling(24).sum() / h.volume.rolling(24).sum(); h["avg_trade"] = h.quote_vol / h.trades
    return h


def zigzag_lows(h, start, end, pct=0.10):
    """고가·저가 기준 지그재그. 저점에서 pct 이상 되오르면 '파동 저점'으로 확정.
    반환: [(저점 시각, 저가, 확정 시각 또는 None, 직전 파동 고점 시각, 직전 파동 고가)]"""
    seg = h.loc[start:end]
    hi = seg.high.values; lo = seg.low.values; idx = seg.index
    out = []; mode = "down"; mn = lo[0]; mn_i = 0; mx = hi[0]; mx_i = 0; last_hi = (idx[0], hi[0])
    for i in range(1, len(seg)):
        if mode == "down":
            if lo[i] < mn: mn = lo[i]; mn_i = i
            if hi[i] >= mn * (1 + pct) and i > mn_i:
                out.append((idx[mn_i], mn, idx[i], last_hi[0], last_hi[1])); mode = "up"; mx = hi[i]; mx_i = i
            elif hi[i] >= mn * (1 + pct) and i == mn_i and seg.close.values[i] >= mn * (1 + pct):
                out.append((idx[mn_i], mn, idx[i], last_hi[0], last_hi[1])); mode = "up"; mx = hi[i]; mx_i = i
        else:
            if hi[i] > mx: mx = hi[i]; mx_i = i
            if lo[i] <= mx * (1 - pct) and i > mx_i:
                last_hi = (idx[mx_i], mx); mode = "down"; mn = lo[i]; mn_i = i
    if mode == "down": out.append((idx[mn_i], mn, None, last_hi[0], last_hi[1]))
    return out


CYCLES = {  # 끝자락 구간과 최종 저점 시각(UTC)
    "2015": dict(start="2014-08-01", end="2015-02-15", final="2015-01-14 07:00", peak="2013-11-30"),
    "2018": dict(start="2018-10-01", end="2019-01-31", final="2018-12-15 15:00", peak="2017-12-17"),
    "2020": dict(start="2020-02-13", end="2020-04-15", final="2020-03-13 02:00", peak="2019-06-26"),
    "2022": dict(start="2022-04-01", end="2022-12-31", final="2022-11-21 21:00", peak="2021-11-10"),
    "2026": dict(start="2026-01-01", end="2026-12-31", final=None, peak="2025-10-06"),
}
KST = pd.Timedelta(hours=9)
def kst(t, fmt="%Y-%m-%d %H시"): return (pd.Timestamp(t) + KST).strftime(fmt)
