# -*- coding: utf-8 -*-
"""BTC 자료 조립·갱신: 일봉·시간봉(2011-08 ~ 지금), 온체인(MVRV·실현가격).

  python3 build_data.py            → data/ 안의 기존 파일에 최근분만 이어 붙인다 (평소 쓰는 방식)
  python3 build_data.py <폴더>     → 처음부터 다시 조립한다. <폴더> 안에 앞선 연구 가지 두 개가
                                     b178 (ccr-b178db42-c7x4uo), d4b3 (ccr-d4b3886b-gvci67) 이름으로 풀려 있어야 한다.

출처
  일봉/시간봉: ~2017-08-16 Bitstamp(앞선 연구 보관분), 그 뒤 Binance BTCUSDT (data-api.binance.vision)
  온체인: Coin Metrics 커뮤니티 (PriceUSD, CapMVRVCur) → 실현가격 = 가격 ÷ MVRV
"""
import os, sys, json, time, urllib.request
import pandas as pd

S = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(S, "data"); os.makedirs(OUT, exist_ok=True)
COLS = ["date", "open", "high", "low", "close", "volume", "quote_vol"]


def get(url, tries=4):
    last = None
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=40) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            last = e; time.sleep(2 + 2 * k)
    raise RuntimeError(f"{url} -> {last}")


def binance(interval, start_ms):
    rows = []
    while True:
        j = get(f"https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval={interval}&limit=1000&startTime={start_ms}")
        if not j: break
        rows += j
        if len(j) < 1000: break
        start_ms = j[-1][0] + 1
    d = pd.DataFrame(rows, columns=["t", "open", "high", "low", "close", "volume", "ct", "quote_vol", "trades", "tb", "tq", "x"])
    d["date"] = pd.to_datetime(d["t"], unit="ms")
    for c in COLS[1:]: d[c] = d[c].astype(float)
    return d[COLS]


def ms(s): return int(pd.Timestamp(s).timestamp() * 1000)


def read(path):
    d = pd.read_csv(path); d["date"] = pd.to_datetime(d["date"], format="mixed"); return d


def onchain_new(start):
    j = get(f"https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc&metrics=PriceUSD,CapMVRVCur&frequency=1d&start_time={start}&page_size=1000")
    n = pd.DataFrame(j["data"]); n["date"] = pd.to_datetime(n["time"]).dt.tz_localize(None).dt.normalize()
    n["price"] = n["PriceUSD"].astype(float); n["mvrv"] = n["CapMVRVCur"].astype(float); n["realized_price"] = n["price"] / n["mvrv"]
    return n[["date", "mvrv", "price", "realized_price"]]


def merge(old, new, src="binance"):
    new = new.copy(); new["src"] = src
    return pd.concat([old, new], ignore_index=True).drop_duplicates("date", keep="last").sort_values("date")


if len(sys.argv) > 1:      # ── 처음부터 조립
    SRC = sys.argv[1]
    D4 = os.path.join(SRC, "d4b3", "data", "crypto"); B1 = os.path.join(SRC, "b178", "data", "crypto")
    bs = read(os.path.join(D4, "extra", "BTC_BITSTAMP_1D.csv"))
    bs = bs[bs.date < "2017-08-17"].copy(); bs["quote_vol"] = bs["volume"] * bs["close"]; bs["src"] = "bitstamp"
    daily = merge(bs[COLS + ["src"]], binance("1d", ms("2017-08-17")))
    bnh = read(os.path.join(D4, "extra", "BTC_BINANCE_1H.csv.gz"))[COLS]; bnh["src"] = "binance"
    bsh = read(os.path.join(D4, "extra", "BTC_BITSTAMP_1H.csv.gz"))
    bsh = bsh[bsh.date < bnh.date.min()].copy(); bsh["quote_vol"] = bsh["volume"] * bsh["close"]; bsh["src"] = "bitstamp"
    hourly = merge(pd.concat([bsh[COLS + ["src"]], bnh], ignore_index=True), binance("1h", ms(bnh.date.max() - pd.Timedelta(hours=2))))
    oc = read(os.path.join(B1, "BTC_ONCHAIN.csv"))[["date", "mvrv", "price", "realized_price"]]
    oc = pd.concat([oc, onchain_new("2026-11-01")], ignore_index=True).drop_duplicates("date", keep="last").sort_values("date")
else:                      # ── 최근분만 이어 붙이기
    daily = read(os.path.join(OUT, "daily.csv"))
    daily = merge(daily, binance("1d", ms(daily.date.max() - pd.Timedelta(days=3))))
    hourly = read(os.path.join(OUT, "hourly.csv.gz"))
    hourly = merge(hourly, binance("1h", ms(hourly.date.max() - pd.Timedelta(hours=3))))
    oc = read(os.path.join(OUT, "onchain.csv"))
    oc = pd.concat([oc, onchain_new(str((oc.date.max() - pd.Timedelta(days=5)).date()))], ignore_index=True).drop_duplicates("date", keep="last").sort_values("date")

daily.to_csv(os.path.join(OUT, "daily.csv"), index=False, date_format="%Y-%m-%d")
hourly.to_csv(os.path.join(OUT, "hourly.csv.gz"), index=False, compression="gzip", date_format="%Y-%m-%d %H:%M:%S")
oc.to_csv(os.path.join(OUT, "onchain.csv"), index=False, date_format="%Y-%m-%d")
print("daily ", len(daily), daily.date.min().date(), "~", daily.date.max().date(), daily.tail(1)[["open", "high", "low", "close"]].values.tolist())
print("hourly", len(hourly), hourly.date.min(), "~", hourly.date.max())
print("onchain", len(oc), oc.date.min().date(), "~", oc.date.max().date(), oc.tail(1)[["mvrv", "realized_price"]].round(3).values.tolist())
