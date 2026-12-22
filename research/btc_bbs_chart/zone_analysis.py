#!/usr/bin/env python3
"""극저점권(BBS < 5) 진입 뒤 사이클별 경과를 잰다. 보고서: 극저점권_분석_2026-12-23.md

차트의 점수는 2015-01-30 부터라 2015년 사이클 저점이 빠진다.
그래서 2012-02-01 이전 가격을 Coin Metrics(2010-07-18~)로 이어 붙여 점수를 2013-07 부터 복원해 쓴다.
"""
import json
import pathlib
import urllib.request

import pandas as pd

from build import TAG, bbs

HERE = pathlib.Path(__file__).parent
CYCLES = {"2015": ("2013-12-01", "2016-06-30"), "2018": ("2017-12-01", "2019-12-31"),
          "2022": ("2021-11-01", "2024-01-31"), "2026": ("2025-10-01", None)}


def prices():
    t = (HERE / "BTC_BBS_full_history_chart.html").read_text(encoding="utf-8")
    raw = json.JSONDecoder().raw_decode(t[t.index(TAG) + len(TAG):])[0]["btc"]
    c = pd.Series([r[4] for r in raw], index=pd.to_datetime([r[0] for r in raw]))
    u = ("https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc&metrics=PriceUSD"
         "&frequency=1d&page_size=1000&start_time=2010-07-18&end_time=2012-02-01")
    d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60))["data"]
    old = pd.Series([float(x["PriceUSD"]) for x in d], index=pd.to_datetime([x["time"][:10] for x in d]))
    c = pd.concat([old[old.index < c.index[0]], c])
    return c.reindex(pd.date_range(c.index[0], c.index[-1])).ffill()


def main():
    c = prices()
    n = bbs(c).b
    ma100, ma200 = c.rolling(100).mean(), c.rolling(200).mean()
    rows = {}
    for name, (s, e) in CYCLES.items():
        top = c[s:e].idxmax()
        low = c[top:e].idxmin()
        z = n[top:e][n[top:e] < 5].index
        f = z[0]
        after = lambda m: next((f"{(t - f).days}일 / {(t - low).days}일" for t in m[low:e][m[low:e]].index), "-")
        rows[name] = {
            "첫 진입": f"{f:%F} {c[f]:,.0f}", "종가 저점": f"{low:%F} {c[low]:,.0f}",
            "진입→저점": f"{(low - f).days}일 {c[low] / c[f] - 1:+.0%}",
            "극저점권 폭": f"{(z[-1] - f).days + 1}일 중 {len(z)}일",
            "덩어리 수": sum((b - a).days > 1 for a, b in zip(z[:-1], z[1:])) + 1,
            "100일선 회복(진입후/저점후)": after(c > ma100),
            "200일선 회복(진입후/저점후)": after(c > ma200),
            "점수 30 회복(진입후/저점후)": after(n > 30),
            "고점→저점": f"{(low - top).days}일 {c[low] / c[top] - 1:.0%}",
        }
    print(pd.DataFrame(rows).to_string())
    r = c.shift(-365) / c - 1
    m = (n < 5) & r.notna()
    print(f"\n5점 미만에 산 날 {m.sum()}일의 1년 뒤: 최저 {r[m].min():+.0%} 중앙 {r[m].median():+.0%} 최고 {r[m].max():+.0%}, 손실 {(r[m] < 0).sum()}일")


if __name__ == "__main__":
    main()
