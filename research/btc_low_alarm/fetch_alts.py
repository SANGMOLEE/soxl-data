# -*- coding: utf-8 -*-
"""알트코인 시세를 받는다 (비트코인만 빠지고 알트는 버틴 날이 과거에 있었는지 보기 위한 자료).

  Binance 현물 일봉(상장일~) · 시간봉(2026-11-01~)       → data/alts_1d.csv.gz, data/alts_1h.csv.gz
  시가총액 지수(트레이딩뷰 공개 봉): 전체 · 비트코인 제외 · 비트코인과 이더리움 제외 · 비트코인 점유율 → data/tv/CAP_*.csv
  2017년 이전 알트: Bitfinex 라이트코인, Poloniex 이더리움÷비트코인 등                               → data/tv/OLD_*.csv
쓰는 법: python3 fetch_alts.py
"""
import json, os, sys, time, urllib.request
import pandas as pd

S = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(S, "data")
ALTS = ["BTC", "ETH", "BNB", "XRP", "SOL", "DOGE", "ADA", "TRX", "LINK", "AVAX", "LTC", "BCH", "DOT", "XLM", "SUI", "HBAR", "SHIB", "UNI", "NEAR", "APT",
        "ATOM", "ETC", "FIL", "AAVE", "TON", "ICP", "ARB", "OP", "INJ", "ALGO", "VET", "XMR", "ZEC", "EOS", "NEO", "IOTA", "QTUM", "ONT", "DASH", "QRL"]


def get(url, tries=4):
    last = None
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=40) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 400: return None                                   # 없는 종목
            last = e; time.sleep(2 + 3 * k)
        except Exception as e:
            last = e; time.sleep(2 + 3 * k)
    raise RuntimeError(f"{url} -> {last}")


def klines(sym, interval, start):
    out = []; st = int(pd.Timestamp(start).timestamp() * 1000)
    while True:
        j = get(f"https://data-api.binance.vision/api/v3/klines?symbol={sym}USDT&interval={interval}&limit=1000&startTime={st}")
        if not j: break
        out += j
        if len(j) < 1000: break
        st = j[-1][0] + 1; time.sleep(0.15)
    if not out: return None
    d = pd.DataFrame(out).iloc[:, :8]; d.columns = ["t", "open", "high", "low", "close", "volume", "ct", "quote"]
    d["date"] = pd.to_datetime(d.t, unit="ms"); d["sym"] = sym
    for c in ("open", "high", "low", "close", "volume", "quote"): d[c] = d[c].astype(float)
    return d[["date", "sym", "open", "high", "low", "close", "volume", "quote"]]


if __name__ == "__main__":
    for interval, start, fn in (("1d", "2017-08-01", "alts_1d.csv.gz"), ("1h", "2026-11-01", "alts_1h.csv.gz")):
        parts = []
        for s in ALTS:
            d = klines(s, interval, start)
            if d is None: print("  없음:", s); continue
            parts.append(d); print(f"  {interval} {s}: {len(d)}줄 {d.date.min():%Y-%m-%d} ~ {d.date.max():%Y-%m-%d %H:%M}")
        pd.concat(parts).to_csv(os.path.join(D, fn), index=False, compression="gzip")
    import fetch_tv as ft
    JOBS = [("CRYPTOCAP:TOTAL", "1D", "CAP_TOTAL_1D", 0), ("CRYPTOCAP:TOTAL2", "1D", "CAP_TOTAL2_1D", 0), ("CRYPTOCAP:TOTAL3", "1D", "CAP_TOTAL3_1D", 0),
            ("CRYPTOCAP:OTHERS", "1D", "CAP_OTHERS_1D", 0), ("CRYPTOCAP:BTC.D", "1D", "CAP_BTCD_1D", 0), ("CRYPTOCAP:BTC", "1D", "CAP_BTC_1D", 0), ("CRYPTOCAP:ETH", "1D", "CAP_ETH_1D", 0),
            ("CRYPTOCAP:TOTAL2", "60", "CAP_TOTAL2_1H", 1), ("CRYPTOCAP:TOTAL3", "60", "CAP_TOTAL3_1H", 1), ("CRYPTOCAP:BTC.D", "60", "CAP_BTCD_1H", 1), ("CRYPTOCAP:BTC", "60", "CAP_BTC_1H", 1),
            ("BITFINEX:LTCUSD", "1D", "OLD_BFX_LTCUSD_1D", 0), ("BITFINEX:LTCBTC", "1D", "OLD_BFX_LTCBTC_1D", 0), ("POLONIEX:ETHBTC", "1D", "OLD_POLO_ETHBTC_1D", 0),
            ("POLONIEX:XRPBTC", "1D", "OLD_POLO_XRPBTC_1D", 0), ("POLONIEX:XMRBTC", "1D", "OLD_POLO_XMRBTC_1D", 0), ("POLONIEX:DASHBTC", "1D", "OLD_POLO_DASHBTC_1D", 0),
            ("BITFINEX:ETHUSD", "1D", "OLD_BFX_ETHUSD_1D", 0), ("KRAKEN:ETHUSD", "1D", "OLD_KRAKEN_ETHUSD_1D", 0), ("BINANCE:ETHBTC", "1D", "BINANCE_ETHBTC_1D", 0),
            ("CRYPTOCAP:STABLE.C", "1D", "STABLE_1D", 0)]                     # 스테이블코인 시가총액 (알트 시가총액에서 빼기 위해)
    for sym, iv, name, more in JOBS:
        try: d, err = ft.fetch(sym, iv, 5000, more)
        except Exception as e: d, err = None, str(e)[:80]
        if d is None: print("  실패:", sym, err); continue
        d.to_csv(os.path.join(ft.OUT, name + ".csv"), index=False); print(f"  {name}: {len(d)}줄 {d.date.min():%Y-%m-%d} ~ {d.date.max():%Y-%m-%d %H:%M}")
        time.sleep(0.5)
