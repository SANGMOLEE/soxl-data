# -*- coding: utf-8 -*-
"""2015년 사이클 저점 전후의 1분봉(Bitstamp)과 체결별 매수·매도(Bitfinex)를 받는다.

  Bitstamp  : 1분봉 시세 (이 연구의 2015년 시간봉과 같은 거래소)            → data/bitstamp_1m_2015.csv.gz
  Bitfinex  : 체결 기록. 수량이 +면 시장가 매수, −면 시장가 매도. 1분 단위로 묶는다 → data/bitfinex_1m_2015.csv.gz
구간: 2014-10-04~08 (실현가격 아래 첫 투매), 2015-01-03~06, 2015-01-12~16 (최종 저점). Bitstamp은 각 구간 이틀 전부터.
  ※ BitMEX(2018년 펀딩)는 그쪽 서버가 이 지역 접속을 막아 받지 못한다.
"""
import json, os, time, urllib.request
import pandas as pd

S = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(S, "data")
WIN = [("2014-10-04", "2014-10-09"), ("2015-01-03", "2015-01-07"), ("2015-01-12", "2015-01-17")]          # Bitfinex 체결
WIN_BS = [("2014-10-02", "2014-10-09"), ("2015-01-01", "2015-01-07"), ("2015-01-10", "2015-01-17")]       # Bitstamp 1분봉 (평소 거래량 계산용으로 이틀 더)


def get(url, tries=5):
    last = None
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=40) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            last = e; time.sleep(3 + 4 * k)
    raise RuntimeError(f"{url} -> {last}")


def bitstamp(a, b):
    out = []; t = int(pd.Timestamp(a).timestamp()); end = int(pd.Timestamp(b).timestamp())
    while t < end:
        j = get(f"https://www.bitstamp.net/api/v2/ohlc/btcusd/?step=60&limit=1000&start={t}")["data"]["ohlc"]
        if not j: break
        out += j; t = int(j[-1]["timestamp"]) + 60; time.sleep(0.3)
    d = pd.DataFrame(out); d["date"] = pd.to_datetime(d.timestamp.astype("int64"), unit="s")
    for c in ("open", "high", "low", "close", "volume"): d[c] = d[c].astype(float)
    return d[(d.date >= a) & (d.date < b)][["date", "open", "high", "low", "close", "volume"]]


def bitfinex(a, b):
    rows = {}; t = int(pd.Timestamp(a).timestamp() * 1000); end = int(pd.Timestamp(b).timestamp() * 1000)
    while t < end:
        j = get(f"https://api-pub.bitfinex.com/v2/trades/tBTCUSD/hist?start={t}&end={end}&limit=10000&sort=1")
        if not j: break
        for i, mts, amt, px in j: rows[i] = (mts, amt, px)
        if len(j) < 10000: break
        t = j[-1][1]; time.sleep(2.2)                       # 같은 밀리초 체결이 잘리지 않게 마지막 시각부터 다시 (체결 번호로 중복 제거)
    d = pd.DataFrame(list(rows.values()), columns=["mts", "amt", "px"]); d["date"] = pd.to_datetime(d.mts, unit="ms").dt.floor("min")
    d["vol"] = d.amt.abs(); d["buy"] = d.amt.clip(lower=0)
    g = d.groupby("date").agg(open=("px", "first"), high=("px", "max"), low=("px", "min"), close=("px", "last"), volume=("vol", "sum"), taker_buy_base=("buy", "sum"), trades=("px", "size")).reset_index()
    return g, len(d)


if __name__ == "__main__":
    bs = pd.concat([bitstamp(a, b) for a, b in WIN_BS]).drop_duplicates("date").sort_values("date")
    bs.to_csv(os.path.join(D, "bitstamp_1m_2015.csv.gz"), index=False, compression="gzip"); print("Bitstamp 1분봉", len(bs), bs.date.min(), "~", bs.date.max())
    parts = []
    for a, b in WIN:
        g, n = bitfinex(a, b); parts.append(g); print("Bitfinex 체결", a, "~", b, n, "건 →", len(g), "분")
    bf = pd.concat(parts).drop_duplicates("date").sort_values("date")
    bf.to_csv(os.path.join(D, "bitfinex_1m_2015.csv.gz"), index=False, compression="gzip"); print("Bitfinex 1분 묶음", len(bf), bf.date.min(), "~", bf.date.max())
