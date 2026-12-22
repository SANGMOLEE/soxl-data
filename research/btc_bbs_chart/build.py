#!/usr/bin/env python3
"""BTCUSD · BBS v1.0 저점 스코어 차트의 내장 자료를 최신 일봉으로 갱신한다.

사용: python3 build.py            (같은 폴더의 HTML 을 읽어 그 자리에서 갱신)
자료: 2014-09-17 이후는 Yahoo BTC-USD 일봉을 새로 받고, 그 이전은 HTML 에 든 값을 그대로 둔다.

BBS v1.0 = (p(스토캐스틱730) + p(DEV730) + p(365일 로그수익)) / 3
  스토캐스틱730 = (종가 - 730일 최저) / (730일 최고 - 730일 최저)
  DEV730        = ln(종가 / 730일 중앙값)
  p(x)          = 직전 1,460일·1,825일 창(오늘 포함) 백분위의 평균. 동점 0.5 가중, 최소 365일.
모든 창은 달력 기준이고, 빠진 날은 전일 종가로 채운다.
"""
import datetime as dt
import json
import pathlib
import sys
import urllib.request

import numpy as np
import pandas as pd

HTML = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).with_name("BTC_BBS_full_history_chart.html")
TAG = "const RAW = "
YAHOO_FROM = "2014-09-17"


def yahoo():
    p1 = int(dt.datetime(2014, 9, 1, tzinfo=dt.timezone.utc).timestamp())
    p2 = int(dt.datetime.now(dt.timezone.utc).timestamp()) + 86400
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/BTC-USD?period1={p1}&period2={p2}&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    r = json.load(urllib.request.urlopen(req, timeout=60))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    df = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close")},
                      index=pd.to_datetime(r["timestamp"], unit="s").normalize())
    asof = dt.datetime.fromtimestamp(r["meta"]["regularMarketTime"], dt.timezone.utc)
    return df[~df.index.duplicated(keep="last")].dropna()[YAHOO_FROM:], asof


def pct(x, w, minn=365):
    out = np.full(len(x), np.nan)
    for i in range(len(x)):
        if np.isnan(x[i]):
            continue
        a = x[max(0, i - w + 1):i + 1]
        a = a[~np.isnan(a)]
        if len(a) >= minn:
            out[i] = 100 * ((a < x[i]).sum() + 0.5 * (a == x[i]).sum()) / len(a)
    return out


def bbs(c):
    lo, hi, md = c.rolling(730).min(), c.rolling(730).max(), c.rolling(730).median()
    parts = [(c - lo) / (hi - lo), np.log(c / md), np.log(c / c.shift(365))]
    p = [(pct(v.values, 1460) + pct(v.values, 1825)) / 2 for v in parts]
    return pd.DataFrame({"b": sum(p) / 3, "s": p[0], "d": p[1], "r": p[2]}, index=c.index)


def main():
    text = HTML.read_text(encoding="utf-8")
    i = text.index(TAG) + len(TAG)
    raw, n = json.JSONDecoder().raw_decode(text[i:])
    old = pd.DataFrame(raw["btc"], columns=["t", "open", "high", "low", "close", "co"])
    old.index = pd.to_datetime(old.t)
    yh, asof = yahoo()
    yh["co"] = 0
    df = pd.concat([old.loc[:"2014-09-16", ["open", "high", "low", "close", "co"]], yh])
    c = df.close.reindex(pd.date_range(df.index[0], df.index[-1])).ffill()
    sc = bbs(c)
    ma100, ma200 = c.rolling(100).mean(), c.rolling(200).mean()

    # 검산: 이미 끝난 날의 옛 점수와 새 점수가 같아야 한다
    prev = pd.Series([z[0] if z else np.nan for z in raw["bbs"]], index=old.index)[:-1]
    diff = (sc.b.reindex(prev.index) - prev).abs().max()
    if not diff < 0.1:
        sys.exit(f"옛 점수와 {diff:.3f}점 차이 - 갱신 중단")

    # 확인 신호는 마감된 날만 센다
    today = pd.Timestamp(dt.datetime.now(dt.timezone.utc).date())
    on = (sc.b < 15) & (c > ma100)
    first = on & ~on.shift(1, fill_value=False)
    r1 = lambda v: None if pd.isna(v) else round(float(v), 1)
    raw["btc"] = [[str(t)[:10], *(round(float(v), 1) for v in (o, h, l, cl)), int(co)]
                  for t, o, h, l, cl, co in df.itertuples()]
    raw["ma100"] = [r1(ma100[t]) for t in df.index]
    raw["ma200"] = [r1(ma200[t]) for t in df.index]
    raw["bbs"] = [None if pd.isna(sc.b[t]) else [round(float(sc.b[t]), 2), *(r1(sc.at[t, k]) for k in "sdr")] for t in df.index]
    raw["conf"] = [str(t)[:10] for t in first[first].index if t < today]
    raw["asof"] = asof.isoformat()
    HTML.write_text(text[:i] + json.dumps(raw, ensure_ascii=False, separators=(",", ":")) + text[i + n:], encoding="utf-8")
    last = df.index[-1]
    print(f"검산 최대차 {diff:.3f} | {str(last)[:10]} 종가 {c[last]:,.0f} | BBS {sc.b[last]:.2f} | 100일선 {ma100[last]:,.0f} | 자료 시각 {asof:%F %T} UTC")


if __name__ == "__main__":
    main()
