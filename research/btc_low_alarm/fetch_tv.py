# -*- coding: utf-8 -*-
"""트레이딩뷰 차트 자료(로그인 없이 공개되는 봉 자료)에서 일봉·시간봉을 받는다.
쓰는 법:  python3 fetch_tv.py            # 아래 JOBS 전부 받아 data/tv/ 에 저장
          python3 fetch_tv.py 심볼 주기   # 한 개만 시험 (예: NASDAQ:IXIC 1D)
필요: pip install websocket-client
일봉은 최대 5,000개, 시간봉은 올해 1월부터, 1분봉은 최근 사흘치만 준다. 값은 Binance 보관 자료와 겹치는 시간에 같은 것을 확인했다.
"""
import json, os, random, re, string, sys, time
import pandas as pd
from websocket import create_connection

S = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(S, "data", "tv")


def _rs(n=12): return "".join(random.choice(string.ascii_lowercase) for _ in range(n))
def _msg(f, p): s = json.dumps({"m": f, "p": p}, separators=(",", ":")); return f"~m~{len(s)}~m~{s}"


def fetch(symbol, interval="1D", n_bars=5000, more=0, timeout=40):
    """봉 자료. more>0 이면 과거로 more 번 더 당겨 받는다. 반환 (DataFrame 또는 None, 오류)."""
    ws = create_connection("wss://data.tradingview.com/socket.io/websocket", header=["Origin: https://www.tradingview.com"], timeout=timeout)
    cs = "cs_" + _rs()
    for f, p in [("set_auth_token", ["unauthorized_user_token"]), ("chart_create_session", [cs, ""]),
                 ("resolve_symbol", [cs, "sym1", "=" + json.dumps({"symbol": symbol, "adjustment": "splits", "session": "extended"})]),
                 ("create_series", [cs, "s1", "s1", "sym1", interval, n_bars])]:
        ws.send(_msg(f, p))
    rows = {}; err = None; done = 0; t0 = time.time()
    while time.time() - t0 < timeout * (1 + more):
        try: r = ws.recv()
        except Exception as e: err = str(e)[:80]; break
        if re.match(r"~m~\d+~m~~h~\d+", r): ws.send(r); continue
        for m in re.finditer(r'"v":\[([-0-9.eE+,]+)\]', r):
            v = [float(x) for x in m.group(1).split(",")]
            if len(v) >= 5: rows[v[0]] = v[:6]
        if "symbol_error" in r or "critical_error" in r or "series_error" in r:
            e = re.search(r'(symbol_error|critical_error|series_error)[^~]{0,160}', r); err = e.group(0) if e else "error"; break
        if "series_completed" in r:
            if done >= more: break
            done += 1; ws.send(_msg("request_more_data", [cs, "s1", n_bars]))
    ws.close()
    if not rows: return None, err or "no data"
    d = pd.DataFrame(sorted(rows.values()), columns=["t", "open", "high", "low", "close", "volume"][:len(next(iter(rows.values())))])
    d["date"] = pd.to_datetime(d.t, unit="s"); return d.drop(columns="t"), err


D = "1D"; H = "60"
JOBS = [  # (심볼, 주기, 파일 이름, 과거로 더 당길 횟수)
    # 다른 시장·심리
    ("NASDAQ:IXIC", D, "IXIC_1D", 0), ("TVC:DXY", D, "DXY_1D", 0), ("TVC:VIX", D, "VIX_1D", 0), ("NASDAQ:IBIT", D, "IBIT_1D", 0),
    ("DERIBIT:DVOL", D, "DVOL_1D", 0), ("DERIBIT:DVOL", H, "DVOL_1H", 1),
    ("CRYPTOCAP:STABLE.C", D, "STABLE_1D", 0), ("CRYPTOCAP:USDT", D, "USDT_1D", 0),
    # 현물
    ("BITSTAMP:BTCUSD", D, "BITSTAMP_BTCUSD_1D", 0), ("BINANCE:BTCUSDT", H, "BINANCE_SPOT_1H", 1), ("COINBASE:BTCUSD", H, "COINBASE_SPOT_1H", 1),
    # 선물 가격·괴리
    ("CME:BTC1!", D, "CME_BTC1_1D", 0), ("CME:BTC1!", H, "CME_BTC1_1H", 1), ("CME:BTC1!_OI", D, "CME_OI_1D", 0),
    ("BITMEX:XBTUSD", D, "BITMEX_XBTUSD_1D", 0), ("BITMEX:XBT", D, "BITMEX_INDEX_1D", 0), ("BITMEX:XBTUSDPI", D, "BITMEX_PREMIUM_1D", 0),
    ("DERIBIT:BTCUSD.P", D, "DERIBIT_PERP_1D", 0), ("DERIBIT:BTCUSD.P_OI", D, "DERIBIT_OI_1D", 0),
    ("BINANCE:BTCUSDT.P", H, "BINANCE_PERP_1H", 1),
    ("BINANCE:BTCUSDT_PREMIUM", D, "BINANCE_PREMIUM_1D", 0), ("BINANCE:BTCUSDT_PREMIUM", H, "BINANCE_PREMIUM_1H", 1),
    ("BINANCE:BTCUSDT.P_FR", D, "BINANCE_FUNDING_1D", 0), ("BINANCE:BTCUSDT.P_FR", H, "BINANCE_FUNDING_1H", 1),
    # 미결제약정·롱숏
    ("BINANCE:BTCUSDT.P_OI", D, "BINANCE_OI_1D", 0), ("BINANCE:BTCUSDT.P_OI", H, "BINANCE_OI_1H", 1),
    ("BINANCE:BTCUSD.P_OI", D, "BINANCE_COINM_OI_1D", 0), ("BYBIT:BTCUSDT.P_OI", D, "BYBIT_OI_1D", 0), ("OKX:BTCUSDT.P_OI", D, "OKX_OI_1D", 0),
    ("BINANCE:BTCUSDT.P_LSR", D, "BINANCE_LSR_1D", 0), ("BINANCE:BTCUSDT.P_LSR", H, "BINANCE_LSR_1H", 1),
    ("BITFINEX:BTCUSDLONGS", D, "BFX_LONGS_1D", 0), ("BITFINEX:BTCUSDSHORTS", D, "BFX_SHORTS_1D", 0),
    # 청산 (SELL = 롱 강제 청산, BUY = 숏 강제 청산)
    ("BINANCE:BTCUSDT.P_LQSELL", D, "LQ_BINANCE_USDT_SELL_1D", 0), ("BINANCE:BTCUSDT.P_LQBUY", D, "LQ_BINANCE_USDT_BUY_1D", 0),
    ("BINANCE:BTCUSDT.P_LQSELL", H, "LQ_BINANCE_USDT_SELL_1H", 1), ("BINANCE:BTCUSDT.P_LQBUY", H, "LQ_BINANCE_USDT_BUY_1H", 1),
    ("BINANCE:BTCUSD.P_LQSELL", D, "LQ_BINANCE_COINM_SELL_1D", 0), ("BINANCE:BTCUSD.P_LQBUY", D, "LQ_BINANCE_COINM_BUY_1D", 0),
    ("BINANCE:BTCUSD.P_LQSELL", H, "LQ_BINANCE_COINM_SELL_1H", 1),
    ("BYBIT:BTCUSDT.P_LQSELL", D, "LQ_BYBIT_USDT_SELL_1D", 0), ("BYBIT:BTCUSDT.P_LQBUY", D, "LQ_BYBIT_USDT_BUY_1D", 0), ("BYBIT:BTCUSDT.P_LQSELL", H, "LQ_BYBIT_USDT_SELL_1H", 1),
    ("OKX:BTCUSDT.P_LQSELL", D, "LQ_OKX_USDT_SELL_1D", 0), ("OKX:BTCUSDT.P_LQBUY", D, "LQ_OKX_USDT_BUY_1D", 0), ("OKX:BTCUSDT.P_LQSELL", H, "LQ_OKX_USDT_SELL_1H", 1),
    # 온체인 (전 기간)
    ("GLASSNODE:BTC_SOPR", D, "GN_SOPR_1D", 0), ("GLASSNODE:BTC_ACTIVE1Y", D, "GN_ACTIVE1Y_1D", 0),
    ("INTOTHEBLOCK:BTC_INOUTMONEYIN", D, "ITB_IN_1D", 0), ("INTOTHEBLOCK:BTC_INOUTMONEYOUT", D, "ITB_OUT_1D", 0), ("INTOTHEBLOCK:BTC_INOUTMONEYBETWEEN", D, "ITB_BETWEEN_1D", 0),
    ("INTOTHEBLOCK:BTC_HODLERSBALANCE", D, "ITB_HODLERS_BAL_1D", 0), ("INTOTHEBLOCK:BTC_CRUISERSBALANCE", D, "ITB_CRUISERS_BAL_1D", 0), ("INTOTHEBLOCK:BTC_TRADERSBALANCE", D, "ITB_TRADERS_BAL_1D", 0),
]

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if len(sys.argv) >= 3:
        d, e = fetch(sys.argv[1], sys.argv[2], 5000, int(sys.argv[3]) if len(sys.argv) > 3 else 0)
        print(sys.argv[1], sys.argv[2], "실패 " + str(e) if d is None else f"{len(d)}개 {d.date.iloc[0]} ~ {d.date.iloc[-1]} 끝값 {d.close.iloc[-1]}")
        sys.exit()
    for sym, itv, name, more in JOBS:
        d, e = fetch(sym, itv, 5000, more)
        if d is None: print(f"{sym} {itv}: 실패 {e}"); continue
        d.to_csv(os.path.join(OUT, name + ".csv"), index=False)
        print(f"{sym} {itv}: {len(d)}개 {d.date.iloc[0]} ~ {d.date.iloc[-1]} 끝값 {d.close.iloc[-1]}", flush=True)
        time.sleep(1)
