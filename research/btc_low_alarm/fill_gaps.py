# -*- coding: utf-8 -*-
"""빈칸 채우기.

 1) 하루 늦게 나오는 보관 자료와 끊긴 자료를, 공개 차트 자료(data/tv)와 BGeometrics 추가분으로 지금까지 잇는다.
    (공포지수 · 옵션 변동성 · 나스닥 · 선물 괴리 · 펀딩 · 미결제약정 · 롱숏비 · 선물 시간봉 · 현물 1분봉)
 2) 채운 자료로 표를 만든다 → output/gaps_filled.txt
    오늘 시간별 선물 / 청산 기록 / 저점별 선물(2018년 포함) / 전 사이클 보유자 손익 / 심리·다른 시장 / ETF와 거래소 유입

쓰는 법:  python3 fetch_tv.py && python3 fill_gaps.py            (BGeometrics 새로 받기: python3 fill_gaps.py --bg)
"""
import json, os, sys, time, urllib.request
import numpy as np, pandas as pd
import anatomy_lib as al

D = al.D; TV = os.path.join(D, "tv"); BG = os.path.join(D, "bg"); OUT = os.path.join(al.S, "output")
L = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); L.append(s)


def tv(name):
    d = pd.read_csv(os.path.join(TV, name + ".csv")); d["date"] = pd.to_datetime(d["date"]); return d.set_index("date").sort_index()


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=40) as r:
        return json.loads(r.read().decode())


# ───────────────────────── 0) BGeometrics 추가분 (무료: 시간당 10번, 최근 4년)
BG_EXTRA = [("fear-greed", "2026-11-01"), ("btc-liquidations-1d", "2022-12-01"), ("nupl-lth", "2022-11-01"), ("nupl-sth", "2022-11-01"),
            ("percent-lth-in-loss", "2022-11-01"), ("realized-loss-lth-usd", "2022-11-01"), ("coinbase-premium-index", "2022-11-01")]
if "--bg" in sys.argv:
    for n, st in BG_EXTRA:
        try:
            j = get(f"https://bitcoin-data.com/v1/{n}?startday={st}")
            pd.DataFrame(j).to_csv(os.path.join(BG, "BG_" + n.replace("-", "_") + ".csv"), index=False); print("BG", n, len(j))
        except Exception as e: print("BG", n, "실패", str(e)[:80])
        time.sleep(6)


def bg(name):
    fn = os.path.join(BG, "BG_" + name + ".csv")
    if not os.path.exists(fn): return None
    d = pd.read_csv(fn); d["date"] = pd.to_datetime(d["d"]); return d.set_index("date").sort_index()


# ───────────────────────── 1) 끊긴 자료 잇기
def extend(fname, new, cols, gz=False):
    """data/fname 의 마지막 시각 뒤에 new(DataFrame, 'date' 포함)를 이어 붙인다."""
    fn = os.path.join(D, fname); old = pd.read_csv(fn); last = pd.to_datetime(old["date"], format="mixed").max()
    add = new[new["date"] > last].copy()
    if len(add):
        for c in cols:
            if c not in add: add[c] = np.nan
        add["date"] = add["date"].dt.strftime("%Y-%m-%d %H:%M:%S" if (add["date"].dt.hour != 0).any() or gz else "%Y-%m-%d")
        pd.concat([old, add[cols]]).to_csv(fn, index=False, **({"compression": "gzip"} if gz else {}))
    return f"{fname}: {str(last)[:16]} → +{len(add)}줄"


done = []
f = bg("fear_greed")
if f is not None:
    n = f.reset_index()[["date", "fearGreed"]].rename(columns={"fearGreed": "value"})
    n["value_classification"] = pd.cut(n.value, [-1, 24, 46, 54, 74, 100], labels=["Extreme Fear", "Fear", "Neutral", "Greed", "Extreme Greed"]).astype(str)
    done.append(extend("FNG.csv", n, ["date", "value", "value_classification"]))
done.append(extend("DVOL.csv", tv("DVOL_1D").reset_index(), ["date", "open", "high", "low", "close"]))
n = tv("IXIC_1D").reset_index(); n["date"] = n.date.dt.normalize(); n["adj_close"] = n.close; n["source"] = "tradingview"
done.append(extend("Y_NASDAQ.csv", n, ["date", "open", "high", "low", "close", "adj_close", "volume", "source"]))
n = tv("DXY_1D").reset_index(); n["date"] = n.date.dt.normalize(); n["adj_close"] = n.close; n["volume"] = 0; n["source"] = "tradingview"
done.append(extend("Y_DXY.csv", n, ["date", "open", "high", "low", "close", "adj_close", "volume", "source"]))
n = tv("STABLE_1D").reset_index().rename(columns={"close": "usd"}); n = n[n.date < n.date.max()]
done.append(extend("STABLECOINS.csv", n, ["date", "usd"]))

# 선물: 공개 차트 자료가 보관분과 겹치는 시간에 같은 값인지 확인된 것만 잇는다 (괴리·펀딩·미결제약정·롱숏비·시간봉 모두 일치 확인)
pm = tv("BINANCE_PREMIUM_1H"); cut = pm.index.max()                                   # 마지막(진행 중) 봉은 뺀다
n = (pm[pm.index < cut] / 100).reset_index()
done.append(extend("fut_premium_1h.csv.gz", n, ["date", "open", "high", "low", "close"], gz=True))
fr = tv("BINANCE_FUNDING_1H"); n = fr[(fr.index.hour % 8 == 0) & (fr.index <= cut)].reset_index().rename(columns={"open": "rate"})   # 0·8·16시(UTC) 확정값 = 그 시각 봉의 시가
done.append(extend("fut_funding.csv", n, ["date", "rate"]))
oi = tv("BINANCE_OI_1H"); ls = tv("BINANCE_LSR_1H"); fp = tv("BINANCE_PERP_1H")
a = pd.DataFrame({"oi_btc": oi.open, "acct_ls": ls.open, "px": fp.open}).dropna(subset=["oi_btc"]); a = a[a.index <= cut]
b = pd.DataFrame({"oi_btc": oi.close, "acct_ls": ls.close, "px": fp.close}).dropna(subset=["oi_btc"]); b = b[b.index < cut]; b.index = b.index + pd.Timedelta(minutes=55)
n = pd.concat([a, b]).sort_index(); n["oi_usd"] = n.oi_btc * n.px; n = n.reset_index().rename(columns={"index": "date"})
done.append(extend("fut_metrics_1h.csv.gz", n, ["date", "oi_btc", "oi_usd", "top_acct_ls", "top_pos_ls", "acct_ls", "taker_ls"], gz=True))
n = fp[fp.index < cut].reset_index()
done.append(extend("fut_1h.csv.gz", n, ["date", "open", "high", "low", "close", "volume", "quote_vol", "trades", "taker_buy_base"], gz=True))

# 현물 1분봉·시간봉(체결 수·시장가 매수 포함): Binance 공개 시세로 지금까지
K = ["t", "open", "high", "low", "close", "volume", "ct", "quote_vol", "trades", "taker_buy_base", "tq", "x"]
def rest(interval, start):
    rows = []; st = int(start.timestamp() * 1000)
    while True:
        j = get(f"https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval={interval}&limit=1000&startTime={st}")
        if not j: break
        rows += j; st = j[-1][0] + 1
        if len(j) < 1000: break
    d = pd.DataFrame(rows, columns=K); d["date"] = pd.to_datetime(d.t, unit="ms")
    for c in K[1:6] + K[7:10]: d[c] = d[c].astype(float)
    return d[["date", "open", "high", "low", "close", "volume", "quote_vol", "trades", "taker_buy_base"]]
for fname, itv, back in (("m1_windows.csv.gz", "1m", pd.Timedelta(minutes=3)), ("hourly_full.csv.gz", "1h", pd.Timedelta(hours=3))):
    fn = os.path.join(D, fname); old = pd.read_csv(fn); old["date"] = pd.to_datetime(old["date"], format="mixed")
    new = rest(itv, old.date.max() - back)
    m = pd.concat([old, new]).drop_duplicates("date", keep="last").sort_values("date")
    m.to_csv(fn, index=False, compression="gzip", date_format="%Y-%m-%d %H:%M:%S"); done.append(f"{fname}: → {m.date.max()}")

P("== 0. 이어 붙인 자료"); [P("  " + x) for x in done]

# ───────────────────────── 공통 자료
h = al.load_hourly(); spot_d = h.close.resample("1D").last(); KST = al.KST
cm = al.rd("cm_daily.csv").set_index("date")
cm["in_z"] = (cm.FlowInExNtv - cm.FlowInExNtv.rolling(90).mean().shift(1)) / cm.FlowInExNtv.rolling(90).std().shift(1)
LOWS = {  # 사이클 저점과 그 앞 큰 투매일 (UTC 날짜)
    "2015": ["2015-01-13", "2015-01-14"],
    "2018": ["2018-11-14", "2018-11-20", "2018-11-25", "2018-12-07", "2018-12-15"],
    "2020": ["2020-03-12", "2020-03-13"],
    "2022": ["2022-05-12", "2022-06-13", "2022-06-18", "2022-11-09", "2022-11-21"],
    "2026": ["2026-02-05", "2026-06-05", "2026-07-01", "2026-11-13", "2026-11-21", "2026-12-03"],
}
FINAL = {"2015-01-14", "2018-12-15", "2020-03-13", "2022-11-21"}
def star(d): return d + ("★" if d in FINAL else " ")
def v(x, f="{:.2f}", na="   -"):
    return na if x is None or (isinstance(x, float) and x != x) else f.format(x)

# ───────────────────────── 2) 오늘 시간별 선물
P("\n== 1. 오늘(12월 3일) 시간별 — 현물 · 선물 괴리 · 펀딩 · 미결제약정 · 롱숏비 · 롱 강제 청산 (한국 시간)")
lq = {k: tv(n) for k, n in (("bn", "LQ_BINANCE_USDT_SELL_1H"), ("cm", "LQ_BINANCE_COINM_SELL_1H"), ("by", "LQ_BYBIT_USDT_SELL_1H"), ("ok", "LQ_OKX_USDT_SELL_1H"))}
lqb = tv("LQ_BINANCE_USDT_BUY_1H")
oi0 = oi.open.asof(pd.Timestamp("2026-12-03 00:00"))
P("  시각 |   저가    종가  거래량배수 | 괴리최저%  펀딩%   | 미결제(BTC)  0시대비 | 롱숏비 | 롱청산: Binance(BTC) 코인마진(백만$) Bybit(BTC) OKX(BTC) | 숏청산 Binance(BTC)")
for t in pd.date_range("2026-12-03 03:00", cut, freq="1h"):
    if t not in h.index: continue
    r = h.loc[t]; g = lambda s: (s.volume.get(t, 0.0) if t in s.index else 0.0)
    P(f"  {(t + KST).strftime('%H시')} | {r.low:>7,.0f} {r.close:>7,.0f}   {r.vx:>5.1f}배 | {pm.low.get(t, np.nan):>7.2f}  {fr.close.get(t, np.nan) * 100:>7.4f} | {oi.close.get(t, np.nan):>9,.0f}  {oi.close.get(t, np.nan) / oi0 - 1:>+6.1%} | {ls.close.get(t, np.nan):>5.2f} |"
      f" {g(lq['bn']):>8,.0f} {g(lq['cm']) * 100 / 1e6:>10.1f} {g(lq['by']):>9,.0f} {g(lq['ok']) * 0.01:>7,.0f} | {g(lqb):>6,.0f}")
d3 = slice("2026-12-03 00:00", cut)
P(f"  하루 요약: 괴리 최저 {pm.low.loc[d3].min():.2f}% ({(pm.low.loc[d3].idxmin() + KST).strftime('%H시')}) · 예상 펀딩 최저 {fr.low.loc[d3].min() * 100:.4f}% · 미결제약정 {oi0:,.0f} → {oi.close.loc[d3].iloc[-1]:,.0f} BTC ({oi.close.loc[d3].iloc[-1] / oi0 - 1:+.1%}), 최고 {oi.high.loc[d3].max():,.0f}")
o7 = oi.close.asof(cut) / oi.high.loc[cut - pd.Timedelta(days=7): cut].max() - 1
P(f"  미결제약정 7일 최고 대비 {o7:+.1%} · 롱숏비 {ls.open.asof(pd.Timestamp('2026-12-03 00:00')):.2f} → {ls.close.loc[d3].iloc[-1]:.2f} (최고 {ls.high.loc[d3].max():.2f})")
cb = tv("COINBASE_SPOT_1H"); bs = tv("BINANCE_SPOT_1H"); cp = (cb.close / bs.close - 1).dropna() * 100
P(f"  코인베이스 − 바이낸스 가격 차: 오늘 시간별 최저 {cp.loc[d3].min():+.2f}% · 최고 {cp.loc[d3].max():+.2f}% · 지금 {cp.loc[d3].iloc[-1]:+.2f}%  (올해 시간별 최저 {cp.min():+.2f}% {(cp.idxmin() + KST).strftime('%m-%d %H시')})")
cmeh = tv("CME_BTC1_1H"); cbz = (cmeh.close / cb.close.reindex(cmeh.index) - 1).dropna() * 100
P(f"  CME 선물 − 코인베이스 현물: 오늘 시간별 최저 {cbz.loc[d3].min():+.2f}% · 지금 {cbz.loc[d3].iloc[-1]:+.2f}%  (올해 최저 {cbz.min():+.2f}% {(cbz.idxmin() + KST).strftime('%m-%d %H시')}, 올해 중앙 {cbz.median():+.2f}%)")

# ───────────────────────── 3) 청산 기록
P("\n== 2. 롱 강제 청산 기록 — 거래소가 공개한 값 (Binance는 2021-04부터 1초에 1건만 공개해 폭락 때 실제보다 적게 잡힌다)")
LQ = {"Binance USDT(BTC)": (tv("LQ_BINANCE_USDT_SELL_1D").volume, 1, "btc"), "Binance 코인마진(백만$)": (tv("LQ_BINANCE_COINM_SELL_1D").volume * 100 / 1e6, 1, "usd"),
      "Bybit USDT(BTC)": (tv("LQ_BYBIT_USDT_SELL_1D").volume, 1, "btc"), "OKX USDT(BTC)": (tv("LQ_OKX_USDT_SELL_1D").volume * 0.01, 1, "btc")}
for nm, (s, _, unit) in LQ.items():
    s = s.dropna(); med = s.rolling(90, min_periods=30).median().shift(1); top = s.nlargest(8)
    rank = int((s > s.iloc[-1]).sum()) + 1
    P(f"  [{nm}] {str(s.index[0])[:10]}~ · 오늘 {s.iloc[-1]:,.0f} = 평소(90일 중앙)의 {s.iloc[-1] / med.iloc[-1]:.0f}배 · 기록 {len(s)}일 중 {rank}위")
    P("     역대 큰 날: " + " · ".join(f"{str(i)[:10]} {x:,.0f}" for i, x in top.items()))
# 달러 합계 (네 곳 모두 있는 2022-09-16 이후, 그리고 Binance 두 곳 + Bybit 만으로 2021-10-05 이후)
px = spot_d
usd = pd.DataFrame({"bn": LQ["Binance USDT(BTC)"][0] * px, "cmg": LQ["Binance 코인마진(백만$)"][0] * 1e6, "by": LQ["Bybit USDT(BTC)"][0] * px, "ok": LQ["OKX USDT(BTC)"][0] * px}) / 1e6
tot3 = usd[["bn", "cmg", "by"]].dropna().sum(axis=1)
P("  [세 곳 합계, 백만$ — Binance USDT + 코인마진 + Bybit, 2021-10-05~]")
P("     큰 날: " + " · ".join(f"{str(i)[:10]} {x:,.0f}" for i, x in tot3.nlargest(12).items()))
P(f"     오늘 {tot3.iloc[-1]:,.0f} → {len(tot3)}일 중 {int((tot3 > tot3.iloc[-1]).sum()) + 1}위")
P("     저점·투매일: " + " · ".join(f"{d} {tot3.get(pd.Timestamp(d), np.nan):,.0f}" for d in LOWS["2022"] + LOWS["2026"]))
bl = bg("btc_liquidations_1d")
if bl is not None:
    x = bl.longLiquidationsUsd / 1e6
    P(f"  [BGeometrics 일별 롱 청산, 백만$, {str(x.index[0])[:10]}~{str(x.index[-1])[:10]}] 큰 날: " + " · ".join(f"{str(i)[:10]} {q:,.0f}" for i, q in x.nlargest(6).items()))
# 시간 기준: 오늘 가장 컸던 시간과 올해 순위
hb = lq["bn"].volume; P(f"  Binance USDT 시간별 롱 청산: 오늘 최대 {hb.loc[d3].max():,.0f} BTC ({(hb.loc[d3].idxmax() + KST).strftime('%H시')}) · 올해 시간 기록 중 {int((hb > hb.loc[d3].max()).sum()) + 1}위"
                       f" (올해 최대 {hb.max():,.0f} BTC {(hb.idxmax() + KST).strftime('%m-%d %H시')})")

# ───────────────────────── 4) 저점별 선물
P("\n== 3. 저점·투매일의 선물 (★ = 사이클 최종 저점, 날짜는 UTC 하루)")
bmx = tv("BITMEX_PREMIUM_1D") * 100; bnp = tv("BINANCE_PREMIUM_1D"); bfd = tv("BINANCE_FUNDING_1D") * 100
fa = al.rd("fut_funding.csv").set_index("date").rate * 100                              # 확정 펀딩 (2019-09~)
oid = tv("BINANCE_OI_1D"); lsd = tv("BINANCE_LSR_1D"); bfl = tv("BFX_LONGS_1D").close; bfs = tv("BFX_SHORTS_1D").close
cme = tv("CME_BTC1_1D"); cme_oi = tv("CME_OI_1D").close
# CME 일봉 종가 = 정산가(시카고 시간 15시). 같은 시각의 달러 현물(코인베이스 시간봉 종가)과 비교한다.
# (Binance BTCUSDT 는 2018년 11월에 테더 값이 떨어져 달러 가격보다 1~5% 높았으므로 쓰지 않는다.)
def coinbase_1h(windows):
    fn = os.path.join(D, "coinbase_1h_windows.csv")
    old = pd.read_csv(fn, parse_dates=["date"]) if os.path.exists(fn) else pd.DataFrame(columns=["date", "low", "high", "open", "close", "volume"])
    parts = [old]
    for a_, b_ in windows:
        t0 = pd.Timestamp(a_)
        while t0 < pd.Timestamp(b_):
            t1 = min(t0 + pd.Timedelta(hours=299), pd.Timestamp(b_))
            if not ((old.date >= t0) & (old.date < t1)).sum() >= (t1 - t0).total_seconds() / 3600 * 0.9:
                j = get(f"https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=3600&start={t0.isoformat()}Z&end={t1.isoformat()}Z")
                x = pd.DataFrame(j, columns=["t", "low", "high", "open", "close", "volume"]); x["date"] = pd.to_datetime(x.t, unit="s"); parts.append(x.drop(columns="t")); time.sleep(0.4)
            t0 = t1
    d = pd.concat(parts).drop_duplicates("date").sort_values("date"); d.to_csv(fn, index=False); return d.set_index("date")
cbh = coinbase_1h([("2018-11-08", "2018-12-20"), ("2020-03-06", "2020-03-17"), ("2022-05-06", "2022-05-16"), ("2022-06-08", "2022-06-22"), ("2022-11-03", "2022-11-25")])
cbh = pd.concat([cbh, tv("COINBASE_SPOT_1H")[["low", "high", "open", "close", "volume"]]]); cbh = cbh[~cbh.index.duplicated()].sort_index()
cb_ = []
for t, r in cme.iterrows():
    td = (t + pd.Timedelta(hours=6)).normalize()                                            # 거래일
    ts = pd.Timestamp(td.date()).tz_localize("America/Chicago").replace(hour=15).tz_convert("UTC").tz_localize(None)   # 정산 시각(UTC)
    k = ts - pd.Timedelta(hours=1)
    if k in cbh.index: cb_.append((td, (r.close / cbh.close.loc[k] - 1) * 100, cbh.close.loc[k]))
cmeb = pd.DataFrame(cb_, columns=["date", "close_basis", "spot"]).set_index("date")
cmeb = cmeb.drop([pd.Timestamp(x) for x in ("2018-11-22", "2026-01-19") if pd.Timestamp(x) in cmeb.index])    # 미국 휴일: 정산 시각이 달라 비교 불가
cme_oi.index = (cme_oi.index + pd.Timedelta(hours=2)).normalize()
P("  날짜         | BitMEX 괴리최저 | Binance 괴리최저 | 확정 펀딩 최저 | CME−달러현물(정산) | CME 미결제 7일 | Binance 미결제 1일·7일 | 롱숏비(종가) | Bitfinex 롱 7일·숏 7일 (롱/숏 BTC)")
for cy, ds in LOWS.items():
    for d in ds:
        t = pd.Timestamp(d); t1 = t + pd.Timedelta(days=1)
        fmin = fa.loc[t: t1 + pd.Timedelta(hours=1)].min() if len(fa.loc[t: t1]) else np.nan
        if d == "2026-12-03": fmin = min(fmin, fr.low.loc[d3].min() * 100) if fmin == fmin else fr.low.loc[d3].min() * 100
        cb1 = cmeb.close_basis.loc[t - pd.Timedelta(days=3): t].iloc[-1] if len(cmeb.loc[t - pd.Timedelta(days=3): t]) else np.nan
        if d == "2026-12-03": cb1 = cbz.loc[d3].min()                                      # 오늘은 정산 전: 시간별 최저
        co = cme_oi.loc[:t]; co7 = co.iloc[-1] / co.iloc[-6] - 1 if len(co) > 6 else np.nan
        o1 = oid.close.get(t, np.nan) / oid.close.get(t - pd.Timedelta(days=1), np.nan) - 1 if t in oid.index else np.nan
        o7_ = oid.close.get(t, np.nan) / oid.high.loc[t - pd.Timedelta(days=7): t].max() - 1 if t in oid.index else np.nan
        l7 = bfl.get(t, np.nan) / bfl.get(t - pd.Timedelta(days=7), np.nan) - 1 if t in bfl.index else np.nan
        s7 = bfs.get(t, np.nan) / bfs.get(t - pd.Timedelta(days=7), np.nan) - 1 if t in bfs.index else np.nan
        P(f"  {star(d)} | {v(bmx.low.get(t, np.nan), '{:>+8.2f}%', '       - ')}      | {v(bnp.low.get(t, np.nan), '{:>+8.2f}%', '       - ')}       | {v(fmin, '{:>+8.4f}%', '       - ')}     |"
          f" {v(cb1, '{:>+7.2f}%', '      - ')}       | {v(co7, '{:>+7.0%}', '      -')}        | {v(o1, '{:>+6.1%}', '     -')} {v(o7_, '{:>+6.1%}', '     -')}       | {v(lsd.close.get(t, np.nan), '{:>5.2f}', '    -')}      |"
          f" {v(l7, '{:>+5.0%}', '    -')} {v(s7, '{:>+5.0%}', '    -')} ({v(bfl.get(t, np.nan), '{:,.0f}', '-')}/{v(bfs.get(t, np.nan), '{:,.0f}', '-')})")
# 2018년 11~12월 BitMEX 괴리, 날짜별
P("  [2018-11-13 ~ 12-17 BitMEX 괴리 일별 최저(%)] " + " ".join(f"{str(i)[5:10]}:{x:+.2f}" for i, x in bmx.low.loc["2018-11-13":"2018-12-17"].items() if x <= -0.7))
for nm, s, th in (("BitMEX", bmx.low, -1.0), ("Binance", bnp.low, -1.0)):
    P(f"  [{nm} 괴리 −1% 이하인 날 수] " + " · ".join(f"{y}년 {int((s.loc[str(y)] <= th).sum())}일" for y in range(s.index[0].year, 2027) if len(s.loc[str(y)])))
P("  [CME 정산가 − 달러 현물, 구간별 최저(%)] " + " · ".join(f"{a_[:7]}: {cmeb.close_basis.loc[a_:b_].min():+.2f}({str(cmeb.close_basis.loc[a_:b_].idxmin())[5:10]})" for a_, b_ in (("2018-11-08", "2018-12-20"), ("2020-03-06", "2020-03-17"), ("2022-05-06", "2022-05-16"), ("2022-06-08", "2022-06-22"), ("2022-11-03", "2022-11-25"), ("2026-01-01", "2026-12-31"))))
P("  [2018-11-13 ~ 12-17 CME 정산가 − 달러 현물(%)] " + " ".join(f"{str(i)[5:10]}:{x:+.1f}" for i, x in cmeb.close_basis.loc["2018-11-13":"2018-12-17"].items()))
x = (tv("BINANCE_SPOT_1H").close / cbh.close - 1).dropna() * 100
P(f"  [참고] 2018년 11~12월 Binance BTCUSDT 는 코인베이스 달러 가격보다 높았다: 사이클 저가 Binance 3,156 / 코인베이스 {cbh.low.loc['2018-12-14':'2018-12-16'].min():,.0f} · 11-25 저가 Binance 3,653 / 코인베이스 {cbh.low.loc['2018-11-24':'2018-11-26'].min():,.0f}")

# ───────────────────────── 5) 보유자 손익 — 전 사이클
P("\n== 4. 보유자 손익 — 전 사이클 (팔린 코인의 손익비 · 1년 넘게 안 움직인 물량 · 주소 기준 이익 비율)")
sopr = tv("GN_SOPR_1D").close; a1y = tv("GN_ACTIVE1Y_1D").close * 100
itb = pd.DataFrame({k: tv(n).close for k, n in (("in", "ITB_IN_1D"), ("out", "ITB_OUT_1D"), ("btw", "ITB_BETWEEN_1D"), ("hod", "ITB_HODLERS_BAL_1D"), ("cru", "ITB_CRUISERS_BAL_1D"), ("tra", "ITB_TRADERS_BAL_1D"))})
itb["in_pct"] = itb["in"] / (itb["in"] + itb["out"] + itb["btw"]) * 100; itb["tra_pct"] = itb.tra / (itb.hod + itb.cru + itb.tra) * 100
s7 = sopr.rolling(7).mean()
P("  날짜        | 손익비(그날) 7일평균 30일최저 | 1 미만 연속일 | 1년+ 물량% (90일 변화) | 이익 주소% | 1달 미만 보유 물량% | 시장 전체 평가손익")
for d in ["2015-01-14", "2018-11-20", "2018-12-15", "2020-03-13", "2022-06-18", "2022-11-09", "2022-11-21", "2026-02-05", "2026-11-21", str(sopr.index[-1])[:10]]:
    t = pd.Timestamp(d); below = (sopr.loc[:t] < 1)[::-1]; run = int(below.cumprod().sum())
    nupl = 1 - 1 / cm.CapMVRVCur.get(t, np.nan)
    P(f"  {star(d)} | {sopr.get(t, np.nan):>6.3f}   {s7.get(t, np.nan):>6.3f}  {sopr.loc[t - pd.Timedelta(days=30): t].min():>6.3f}  | {run:>5}일     | {a1y.get(t, np.nan):>6.1f} ({a1y.get(t, np.nan) - a1y.get(t - pd.Timedelta(days=90), np.nan):+.1f})      |"
      f" {v(itb.in_pct.get(t, np.nan), '{:>5.0f}', '    -')}     | {v(itb.tra_pct.get(t, np.nan), '{:>5.1f}', '    -')}             | {nupl:>+6.2f}")
yrs = {y: int((sopr.loc[str(y)] < 1).sum()) for y in (2014, 2015, 2018, 2019, 2022, 2023, 2026)}
P("  손익비 1 미만이었던 날 수: " + " · ".join(f"{y}년 {n}일" for y, n in yrs.items()) + f" (올해는 {str(sopr.index[-1])[:10]}까지)")
P("  손익비 연중 최저: " + " · ".join(f"{y}년 {sopr.loc[str(y)].min():.3f}({str(sopr.loc[str(y)].idxmin())[5:10]})" for y in (2015, 2018, 2020, 2022, 2026)))
# 장기·단기 보유자 (BGeometrics, 2022-11-15 또는 12-03 부터)
P("  [장기·단기 보유자 — 2022년 저점 직후와 지금]")
for nm, key, col, f_ in (("장기 보유자 평가손익", "nupl_lth", "nuplLth", "{:+.2f}"), ("단기 보유자 평가손익", "nupl_sth", "nuplSth", "{:+.2f}"),
                         ("장기 보유 물량 중 손실 비율(%)", "percent_lth_in_loss", "percentLthInLoss", "{:.1f}"), ("장기 보유자 실현 손실(백만$/일, 7일 평균)", "realized_loss_lth_usd", "realizedLossLthUsd", "{:,.0f}")):
    s = bg(key)
    if s is None: continue
    s = s[col].astype(float)
    if key.startswith("realized"):
        s = (-s / 1e6).rolling(7).mean(); rel = (s * 1e6 / cm.CapMrktCurUSD.reindex(s.index) * 100).dropna()
        P(f"    장기 보유자 실현 손실 ÷ 시가총액(%/일, 7일 평균): 2022-12 초 {rel.loc['2022-12-03':'2022-12-10'].iloc[-1]:.3f} · 2022-12~2023-01 범위 {rel.loc['2022-12-01':'2023-01-31'].min():.3f} ~ {rel.loc['2022-12-01':'2023-01-31'].max():.3f} · 올해 최고 {rel.loc['2026'].max():.3f}({str(rel.loc['2026'].idxmax())[5:10]}) · 최근 {rel.iloc[-1]:.3f}")
    w = s.loc["2022-12-01":"2023-01-31"]
    P(f"    {nm}: 2022-12-03 {f_.format(s.loc['2022-12-03':'2022-12-10'].iloc[0 if not key.startswith('realized') else -1])} · 2022-12~2023-01 범위 {f_.format(w.min())} ~ {f_.format(w.max())}"
      f" · 올해 범위 {f_.format(s.loc['2026'].min())} ~ {f_.format(s.loc['2026'].max())} · 최근 {f_.format(s.iloc[-1])} ({str(s.index[-1])[:10]})")
for nm, key, col in (("장기 보유자 매도 손익비", "lth_sopr", None), ("단기 보유자 매도 손익비", "sth_sopr", None), ("가격 ÷ 장기 보유자 평균 매입가", "lth_mvrv", None), ("가격 ÷ 단기 보유자 평균 매입가", "sth_mvrv", None)):
    s = bg(key)
    if s is None: continue
    s = s[[c for c in s.columns if c not in ("d", "unixTs")][0]].astype(float); w = s.loc["2022-11-15":"2023-01-31"]
    P(f"    {nm}: 2022-11-21 {s.asof(pd.Timestamp('2022-11-21')):.2f} · 2022-11-15~2023-01 최저 {w.min():.2f} · 올해 최저 {s.loc['2026'].min():.2f}({str(s.loc['2026'].idxmin())[5:10]}) · 최근 {s.iloc[-1]:.2f} ({str(s.index[-1])[:10]})")

# ───────────────────────── 6) 심리·다른 시장
P("\n== 5. 심리 · 다른 시장 (오늘까지)")
fng = al.rd("FNG.csv").set_index("date").value; dv = al.rd("DVOL.csv").set_index("date"); nq = tv("IXIC_1D"); nq.index = nq.index.normalize()
vix = tv("VIX_1D"); vix.index = vix.index.normalize(); dxy = tv("DXY_1D"); dxy.index = dxy.index.normalize(); ibit = tv("IBIT_1D"); ibit.index = ibit.index.normalize()
P(f"  공포지수: 오늘 {fng.iloc[-1]:.0f} ({str(fng.index[-1])[:10]}) · 최근 30일 최저 {fng.iloc[-30:].min():.0f} · 올해 10 이하 {int((fng.loc['2026'] <= 10).sum())}일 · 15 이하 {int((fng.loc['2026'] <= 15).sum())}일 · 11월 15일 이후: " + " ".join(f"{x:.0f}" for x in fng.loc["2026-11-15":]))
P("  날짜        | 공포지수(30일 최저) | 옵션변동성 종가(고가) | 나스닥 1년고점대비 · 5일 | VIX 종가(고가) | 달러지수")
for d in ["2015-01-14", "2018-11-20", "2018-12-15", "2020-03-12", "2020-03-13", "2022-06-18", "2022-11-09", "2022-11-21", "2026-02-05", "2026-11-13", "2026-11-21", "2026-12-03"]:
    t = pd.Timestamp(d); c_ = nq.close.loc[:t]; vx_ = vix.loc[:t].iloc[-1]
    P(f"  {star(d)} | {v(fng.get(t, np.nan), '{:>3.0f}', '  -')} ({v(fng.loc[t - pd.Timedelta(days=30): t].min() if len(fng.loc[t - pd.Timedelta(days=30): t]) else np.nan, '{:.0f}', '-')})            |"
      f" {v(dv.close.get(t, np.nan), '{:>5.0f}', '    -')} ({v(dv.high.get(t, np.nan), '{:.0f}', '-')})          | {c_.iloc[-1] / c_.iloc[-252:].max() - 1:>+6.1%} · {c_.iloc[-1] / c_.iloc[-6] - 1:>+6.1%}       | {vx_.close:>5.1f} ({vx_.high:.1f})   | {dxy.close.loc[:t].iloc[-1]:>6.1f}")
P(f"  나스닥 최근: " + " · ".join(f"{str(i)[5:10]} {x:,.0f}" for i, x in nq.close.iloc[-14:].items()) + f"  (역대 최고 {nq.close.max():,.0f} {str(nq.close.idxmax())[:10]})")
P(f"  IBIT(현물 ETF) 종가: " + " · ".join(f"{str(i)[5:10]} {x:.2f}" for i, x in ibit.close.iloc[-5:].items()) + f" · 거래량 {ibit.volume.iloc[-1] / ibit.volume.iloc[-61:-1].median():.1f}배(60일 중앙 대비, {str(ibit.index[-1])[:10]})")
cpi = bg("coinbase_premium_index")
if cpi is not None:
    c = cpi.coinbasePremiumIndex.astype(float)
    P(f"  코인베이스 프리미엄(일별, %): 최근 5일 " + " ".join(f"{x:+.2f}" for x in c.iloc[-5:]) + f" · 올해 최저 {c.loc['2026'].min():+.2f}({str(c.loc['2026'].idxmin())[5:10]}) · 음수였던 날 최근 30일 중 {int((c.iloc[-30:] < 0).sum())}일")

# ───────────────────────── 7) ETF와 거래소 유입
P("\n== 6. 현물 ETF와 거래소 유입 — 'ETF 시대에는 거래소 유입 급증이 약해졌는가'")
et = bg("etf_flow_btc").etfFlow.astype(float)
dd = pd.DataFrame({"ret": spot_d.pct_change(), "in_z": cm.in_z, "inflow": cm.FlowInExNtv, "etf": et}).loc["2017-01-01":]
dvol_ = h.volume.resample("1D").sum(); dd["volx"] = dvol_ / dvol_.rolling(30).median().shift(1)
for nm, a_, b_ in (("ETF 이전 2017~2023", "2017-01-01", "2024-01-10"), ("ETF 이후 2024-01-11~", "2024-01-11", "2026-12-31")):
    x = dd.loc[a_:b_]
    for lab, m in (("하루 −7% 이하", x.ret <= -0.07), ("하루 −5 ~ −7%", (x.ret <= -0.05) & (x.ret > -0.07)), ("거래량 3배 이상인 하락일", (x.volx >= 3) & (x.ret < 0))):
        q = x[m].in_z.dropna()
        P(f"  {nm} · {lab}: {len(q)}일 · 유입 급증 중앙 {q.median():+.1f} · +5 이상 {int((q >= 5).sum())}일 · +3 이상 {int((q >= 3).sum())}일 · 최고 {q.max():+.1f}")
x = dd.loc["2024-01-11":].dropna(subset=["etf", "in_z"])
P(f"  ETF 순유출입(BTC)과 같은 날 거래소 유입 급증의 상관: {x.etf.corr(x.in_z):+.2f} · 다음 날과: {x.etf.corr(x.in_z.shift(-1)):+.2f} · 거래일 {len(x)}일")
big = x[x.etf <= -5000]
P(f"  ETF 하루 5,000 BTC 이상 유출 {len(big)}일: 그날 거래소 유입 급증 중앙 {big.in_z.median():+.1f} (전체 중앙 {x.in_z.median():+.1f}) · +3 이상 {int((big.in_z >= 3).sum())}일 · 그날 수익률 중앙 {big.ret.median():+.1%}")
P(f"  크기 비교: 거래소 하루 유입 중앙 2021년 {cm.FlowInExNtv.loc['2021'].median():,.0f} · 2022년 {cm.FlowInExNtv.loc['2022'].median():,.0f} · 2026년 {cm.FlowInExNtv.loc['2026'].median():,.0f} BTC / ETF 유출 큰 날 " + " · ".join(f"{str(i)[:10]} {q:,.0f}" for i, q in et.nsmallest(5).items()))
m11 = et.loc["2026-11"]; P(f"  2026년 11월 ETF: {m11.sum():,.0f} BTC ({len(m11)}거래일 중 유출 {int((m11 < 0).sum())}일) · 같은 달 거래소 순유입 {(cm.FlowInExNtv - cm.FlowOutExNtv).loc['2026-11'].sum():,.0f} BTC · ETF 누적 보유 변화(2026년) {et.loc['2026'].sum():,.0f} BTC")
x26 = dd.loc["2026"]; P("  올해 큰 하락일의 유입 급증: " + " · ".join(f"{str(i)[5:10]} {r.ret:+.0%}/{r.in_z:+.1f}" for i, r in x26[x26.ret <= -0.05].iterrows() if r.in_z == r.in_z))

open(os.path.join(OUT, "gaps_filled.txt"), "w").write("\n".join(L) + "\n")

# ───────────────────────── 8) 2015년: 1분봉(Bitstamp) · 시장가 매수 비중(Bitfinex 체결) · 200주선
P("\n== 7. 2015년 저점의 분 단위 모습 (Bitstamp 1분봉) 과 시장가 매수 비중 (Bitfinex 체결) — python3 fetch_2015.py 로 받는다")
f1 = os.path.join(D, "bitstamp_1m_2015.csv.gz"); f2 = os.path.join(D, "bitfinex_1m_2015.csv.gz")
if os.path.exists(f1) and os.path.exists(f2):
    bs1 = pd.read_csv(f1, parse_dates=["date"]).set_index("date").sort_index(); bf1 = pd.read_csv(f2, parse_dates=["date"]).set_index("date").sort_index()
    W15 = [("2014-10-05 15:00", "첫 투매"), ("2015-01-04 15:00", "파동"), ("2015-01-13 12:00", "첫날 폭락"), ("2015-01-14 07:00", "최종 저점★")]
    P("  [Bitstamp] 저점 분(한국) | 저가 | −2%에 분 · −5%에 분 | +2%에 분 · +5%에 분 · +10%에 분 · +20%에 분 | 그 분 거래배 · ±3h 최대배 · 10분 몫 | +15분 · +60분 | 저가 5% 안에 있던 분(앞뒤 24h) · 10% 안")
    for t0, nm in W15:
        t = pd.Timestamp(t0); tm = bs1.low.loc[t: t + pd.Timedelta(minutes=59)].idxmin(); lm = bs1.low.loc[tm]
        bef = bs1.loc[tm - pd.Timedelta(hours=24): tm]; aft = bs1.loc[tm: tm + pd.Timedelta(hours=24)]
        def fall(pc):
            b = bef[bef.high >= lm * (1 + pc)]; return (tm - b.index[-1]).total_seconds() / 60 if len(b) else np.nan
        def rise(pc):
            a = aft[aft.high >= lm * (1 + pc)]; return (a.index[0] - tm).total_seconds() / 60 if len(a) else np.nan
        base = bs1.volume.loc[tm - pd.Timedelta(hours=72): tm - pd.Timedelta(hours=6)]; base = base[base > 0].median()
        w3 = bs1.loc[tm - pd.Timedelta(hours=3): tm + pd.Timedelta(hours=3)]
        v10 = bs1.volume.loc[tm - pd.Timedelta(minutes=5): tm + pd.Timedelta(minutes=5)].sum(); v120 = bs1.volume.loc[tm - pd.Timedelta(minutes=60): tm + pd.Timedelta(minutes=60)].sum()
        w48 = bs1.loc[tm - pd.Timedelta(hours=24): tm + pd.Timedelta(hours=24)]
        P(f"  {nm:<7} {(tm + KST).strftime('%Y-%m-%d %H:%M')} | {lm:>6.2f} | {v(fall(.02), '{:.0f}')} · {v(fall(.05), '{:.0f}')} | {v(rise(.02), '{:.0f}')} · {v(rise(.05), '{:.0f}')} · {v(rise(.10), '{:.0f}')} · {v(rise(.20), '{:.0f}')} |"
          f" {bs1.volume.loc[tm] / base:.0f}배 · {w3.volume.max() / base:.0f}배 · {v10 / v120:.0%} | {bs1.high.loc[tm: tm + pd.Timedelta(minutes=15)].max() / lm - 1:+.1%} · {bs1.high.loc[tm: tm + pd.Timedelta(minutes=60)].max() / lm - 1:+.1%} |"
          f" {int((w48.low <= lm * 1.05).sum())}분 · {int((w48.low <= lm * 1.10).sum())}분")
    P("  [Bitfinex] 그 시간 저가 | 그 시간 시장가 매수 비중 · 24시간 · 다음 3시간 | 저점 앞 10분 · 뒤 10분 | 그 시간 거래량(BTC) · 평균 체결 크기(BTC, 앞 24시간 대비 배)")
    hb = bf1.resample("1h").agg({"low": "min", "volume": "sum", "taker_buy_base": "sum", "trades": "sum"})
    for t0, nm in W15:
        t = pd.Timestamp(t0); r = hb.loc[t]; tm = bf1.low.loc[t: t + pd.Timedelta(minutes=59)].idxmin()
        d24 = hb.loc[t - pd.Timedelta(hours=23): t]; n3 = hb.loc[t + pd.Timedelta(hours=1): t + pd.Timedelta(hours=3)]
        b10 = bf1.loc[tm - pd.Timedelta(minutes=10): tm - pd.Timedelta(minutes=1)]; a10 = bf1.loc[tm + pd.Timedelta(minutes=1): tm + pd.Timedelta(minutes=10)]
        avg = r.volume / r.trades; avg24 = d24.volume.iloc[:-1].sum() / d24.trades.iloc[:-1].sum()
        P(f"  {nm:<7} {(t + KST).strftime('%Y-%m-%d %H시')} | {r.low:>6.2f} | {r.taker_buy_base / r.volume:.0%} · {d24.taker_buy_base.sum() / d24.volume.sum():.0%} · {n3.taker_buy_base.sum() / n3.volume.sum():.0%} |"
          f" {b10.taker_buy_base.sum() / b10.volume.sum():.0%} · {a10.taker_buy_base.sum() / a10.volume.sum():.0%} | {r.volume:,.0f} · {avg:.2f} ({avg / avg24:.1f}배)")
    x = bf1.loc["2015-01-14 05:00":"2015-01-14 10:00"].resample("1h").agg({"low": "min", "volume": "sum", "taker_buy_base": "sum"})
    P("  [Bitfinex 2015-01-14 시간별, 한국 시간] " + " · ".join(f"{(i + KST).strftime('%H시')} 저가 {r.low:.0f} 매수 {r.taker_buy_base / r.volume:.0%}" for i, r in x.iterrows()))
    y = bs1.loc["2015-01-14 07:00":"2015-01-14 07:59"]; tm = y.low.idxmin()
    P("  [Bitstamp 2015-01-14 저점 앞뒤 분봉 저가] " + " ".join(f"{(i + KST).strftime('%H:%M')}:{r.low:.0f}" for i, r in bs1.loc[tm - pd.Timedelta(minutes=6): tm + pd.Timedelta(minutes=8)].iterrows()))
    P(f"  거래소별 2015-01-14 저가: Bitstamp {bs1.low.loc['2015-01-14'].min():.2f} · Bitfinex {bf1.low.loc['2015-01-14'].min():.2f} / 하루 거래량: Bitstamp {bs1.volume.loc['2015-01-14'].sum():,.0f} · Bitfinex {bf1.volume.loc['2015-01-14'].sum():,.0f} BTC")
else:
    P("  (자료 없음 — python3 fetch_2015.py 먼저)")
# 200주선 (2015년): 시세 기록이 2011-08부터라 Coin Metrics 일별 가격(2010-07~)으로 계산
pc_ = cm.PriceUSD.dropna(); ma = pc_.rolling(1400).mean().shift(1)
P(f"  200주 평균(Coin Metrics 일별 가격): 2015-01-14 {ma.get(pd.Timestamp('2015-01-14'), np.nan):,.0f} → 저가 152.4는 {152.4 / ma.get(pd.Timestamp('2015-01-14')) - 1:+.0%} · 그 약세장에서 종가가 200주선 아래였던 날 {int((pc_.loc['2013-12-01':'2015-01-14'] < ma.loc['2013-12-01':'2015-01-14']).sum())}일"
  f" (첫날 {str((pc_.loc['2013-12-01':'2015-12-31'] < ma.loc['2013-12-01':'2015-12-31'])[lambda z: z].index.min())[:10]})")

open(os.path.join(OUT, "gaps_filled.txt"), "w").write("\n".join(L) + "\n")
