# -*- coding: utf-8 -*-
"""저점 해부용 추가 자료 받기.

  python3 fetch_anatomy.py <임시폴더> [앞선연구폴더]

받는 것 (모두 공개 자료)
  1) Binance 현물 1분봉 — 주요 저점이 든 달(월 파일) + 최근 며칠(일 파일·REST)  → data/m1_windows.csv.gz (저점 전후만 잘라 보관)
  2) Binance 현물 시간봉(체결 수·시장가 매수량 포함)                              → data/hourly_full.csv.gz
  3) Binance 무기한 선물: 펀딩비, 시간봉, 프리미엄 지수(선물−현물 괴리), 미결제약정·롱숏비(5분)
                                                                                 → data/fut_*.csv(.gz)
  4) Coin Metrics 커뮤니티 일별 지표(거래소 유입·유출·잔고, 해시레이트, 발행액 등) → data/cm_daily.csv
  5) BGeometrics 온체인(최근 4년만 무료, 7일 늦음)                                → data/bg/*.csv
"""
import os, sys, io, json, time, zipfile, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
import pandas as pd

S = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(S, "data"); os.makedirs(os.path.join(OUT, "bg"), exist_ok=True)
TMP = sys.argv[1] if len(sys.argv) > 1 else os.path.join(S, "_tmp"); os.makedirs(TMP, exist_ok=True)
PRIOR = sys.argv[2] if len(sys.argv) > 2 else None
BV = "https://data.binance.vision/data/"
K = ["t", "open", "high", "low", "close", "volume", "ct", "quote_vol", "trades", "taker_buy_base", "taker_buy_quote", "x"]


def fetch(url, tries=4, timeout=90):
    last = None
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            last = e; time.sleep(3 + 4 * k)
        except Exception as e:
            last = e; time.sleep(3 + 4 * k)
    print("  실패:", url, last); return None


def zcsv(url, cache=True):
    """압축 파일 하나 → DataFrame(머리글 유무 자동 처리). 없으면 None."""
    fn = os.path.join(TMP, url.split("/data/")[-1].replace("/", "__"))
    if cache and os.path.exists(fn): raw = open(fn, "rb").read()
    else:
        raw = fetch(url)
        if raw is None: return None
        open(fn, "wb").write(raw)
    try:
        z = zipfile.ZipFile(io.BytesIO(raw)); txt = z.read(z.namelist()[0]).decode()
    except Exception as e:
        print("  압축 오류:", url, e); return None
    head = txt[:60].split(",")[0]
    return pd.read_csv(io.StringIO(txt), header=0 if not head.replace(".", "").replace("-", "").isdigit() else None)


def klines(df):
    df = df.iloc[:, :12].copy(); df.columns = K
    t = df.t.astype("int64"); t = t.where(t < 10 ** 14, t // 1000)          # 2025년부터 마이크로초
    df["date"] = pd.to_datetime(t, unit="ms")
    for c in K[1:6] + K[7:11]: df[c] = df[c].astype(float)
    return df[["date", "open", "high", "low", "close", "volume", "quote_vol", "trades", "taker_buy_base"]]


def pmap(fn, items, n=8):
    with ThreadPoolExecutor(n) as ex: return list(ex.map(fn, items))


def months(a, b): return [str(p) for p in pd.period_range(a, b, freq="M")]
def days(a, b): return [str(d.date()) for d in pd.date_range(a, b)]


TODAY = pd.Timestamp.now(tz="UTC").tz_localize(None).normalize()
LASTM = str((TODAY.to_period("M") - 1))            # 지난달까지 월 파일
THISM0 = TODAY.replace(day=1)

# ── 1) 현물 1분봉: 저점 전후 구간
WIN = [("2018-11-13", "2018-11-27"), ("2018-12-05", "2018-12-18"), ("2020-03-10", "2020-03-15"), ("2021-05-17", "2021-05-21"),
       ("2022-05-08", "2022-05-14"), ("2022-06-11", "2022-06-20"), ("2022-11-06", "2022-11-12"), ("2022-11-19", "2022-11-24"),
       ("2024-08-03", "2024-08-07"), ("2025-04-05", "2025-04-09"), ("2026-02-03", "2026-02-08"), ("2026-06-01", "2026-06-07"),
       ("2026-06-28", "2026-07-03"), ("2026-11-18", "2026-11-23"), ("2026-11-30", str(TODAY.date()))]
need_m = sorted({m for a, b in WIN for m in months(a, b)})
parts = []
def m1_month(m):
    if pd.Period(m) <= pd.Period(LASTM):
        d = zcsv(f"{BV}spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-{m}.zip")
        if d is not None: return klines(d)
    out = []
    for dd in days(m + "-01", min(pd.Timestamp(m + "-01") + pd.offsets.MonthEnd(0), TODAY - pd.Timedelta(days=1))):
        d = zcsv(f"{BV}spot/daily/klines/BTCUSDT/1m/BTCUSDT-1m-{dd}.zip")
        if d is not None: out.append(klines(d))
    return pd.concat(out) if out else None
for m, d in zip(need_m, pmap(m1_month, need_m, 6)):
    print("1분봉", m, None if d is None else len(d))
    if d is not None: parts.append(d)
m1 = pd.concat(parts).drop_duplicates("date").sort_values("date")
# 오늘치: REST
rows = []; st = int((m1.date.max() + pd.Timedelta(minutes=1)).timestamp() * 1000)
while True:
    raw = fetch(f"https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1m&limit=1000&startTime={st}")
    j = json.loads(raw) if raw else []
    if not j: break
    rows += j; st = j[-1][0] + 1
    if len(j) < 1000: break
if rows: m1 = pd.concat([m1, klines(pd.DataFrame(rows))]).drop_duplicates("date").sort_values("date")
keep = pd.concat([m1[(m1.date >= a) & (m1.date < pd.Timestamp(b) + pd.Timedelta(days=1))] for a, b in WIN]).drop_duplicates("date")
keep.to_csv(os.path.join(OUT, "m1_windows.csv.gz"), index=False, compression="gzip")
print("m1_windows", len(keep), keep.date.min(), "~", keep.date.max())

# ── 2) 현물 시간봉 전체(체결 수·시장가 매수 포함)
hf = None
if PRIOR and os.path.exists(os.path.join(PRIOR, "BTC_BINANCE_1H.csv.gz")):
    hf = pd.read_csv(os.path.join(PRIOR, "BTC_BINANCE_1H.csv.gz")); hf["date"] = pd.to_datetime(hf["date"], format="mixed")
elif os.path.exists(os.path.join(OUT, "hourly_full.csv.gz")):
    hf = pd.read_csv(os.path.join(OUT, "hourly_full.csv.gz")); hf["date"] = pd.to_datetime(hf["date"], format="mixed")
rows = []; st = int((hf.date.max() - pd.Timedelta(hours=3)).timestamp() * 1000)
while True:
    raw = fetch(f"https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1h&limit=1000&startTime={st}")
    j = json.loads(raw) if raw else []
    if not j: break
    rows += j; st = j[-1][0] + 1
    if len(j) < 1000: break
hf = pd.concat([hf[["date", "open", "high", "low", "close", "volume", "quote_vol", "trades", "taker_buy_base"]], klines(pd.DataFrame(rows))]).drop_duplicates("date", keep="last").sort_values("date")
hf.to_csv(os.path.join(OUT, "hourly_full.csv.gz"), index=False, compression="gzip", date_format="%Y-%m-%d %H:%M:%S")
print("hourly_full", len(hf), hf.date.min(), "~", hf.date.max())

# ── 3) 선물
ms_all = months("2020-01", LASTM)
def fund(m): return zcsv(f"{BV}futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-{m}.zip")
fr = pd.concat([d for d in pmap(fund, ms_all) if d is not None]); fr.columns = ["t", "interval_h", "rate"][:len(fr.columns)]
fr["date"] = pd.to_datetime(fr.t.astype("int64"), unit="ms").dt.floor("h"); fr["rate"] = fr.rate.astype(float)
fr[["date", "rate"]].drop_duplicates("date").sort_values("date").to_csv(os.path.join(OUT, "fut_funding.csv"), index=False)
print("fut_funding", len(fr), fr.date.min(), "~", fr.date.max())

def f1h(m): return zcsv(f"{BV}futures/um/monthly/klines/BTCUSDT/1h/BTCUSDT-1h-{m}.zip")
def p1h(m): return zcsv(f"{BV}futures/um/monthly/premiumIndexKlines/BTCUSDT/1h/BTCUSDT-1h-{m}.zip")
def f1h_d(dd): return zcsv(f"{BV}futures/um/daily/klines/BTCUSDT/1h/BTCUSDT-1h-{dd}.zip")
def p1h_d(dd): return zcsv(f"{BV}futures/um/daily/premiumIndexKlines/BTCUSDT/1h/BTCUSDT-1h-{dd}.zip")
recent = days(THISM0, TODAY - pd.Timedelta(days=1))
fk = pd.concat([klines(d) for d in pmap(f1h, ms_all) + pmap(f1h_d, recent) if d is not None]).drop_duplicates("date").sort_values("date")
fk.to_csv(os.path.join(OUT, "fut_1h.csv.gz"), index=False, compression="gzip")
pk = pd.concat([klines(d) for d in pmap(p1h, ms_all) + pmap(p1h_d, recent) if d is not None]).drop_duplicates("date").sort_values("date")
pk[["date", "open", "high", "low", "close"]].to_csv(os.path.join(OUT, "fut_premium_1h.csv.gz"), index=False, compression="gzip")
print("fut_1h", len(fk), fk.date.min(), "~", fk.date.max(), "| premium", len(pk), pk.date.min(), "~", pk.date.max())

# 미결제약정·롱숏비(5분): 2021-12부터 전 기간 → 시간 단위로 줄여 보관
def met(dd): return zcsv(f"{BV}futures/um/daily/metrics/BTCUSDT/BTCUSDT-metrics-{dd}.zip")
md = [d for d in pmap(met, days("2021-12-01", TODAY - pd.Timedelta(days=1)), 12) if d is not None]
mt = pd.concat(md); mt["date"] = pd.to_datetime(mt["create_time"])
mt = mt.rename(columns={"sum_open_interest": "oi_btc", "sum_open_interest_value": "oi_usd", "count_toptrader_long_short_ratio": "top_acct_ls",
                        "sum_toptrader_long_short_ratio": "top_pos_ls", "count_long_short_ratio": "acct_ls", "sum_taker_long_short_vol_ratio": "taker_ls"})
cols = [c for c in ["oi_btc", "oi_usd", "top_acct_ls", "top_pos_ls", "acct_ls", "taker_ls"] if c in mt.columns]
for c in cols: mt[c] = pd.to_numeric(mt[c], errors="coerce")
mt = mt[["date"] + cols].drop_duplicates("date").sort_values("date")
mt = mt[mt.date.dt.minute.isin([0, 55])].copy()                                   # 매시 0분·55분 값만 보관(파일 크기 1/6)
if "oi_usd" in mt: mt["oi_usd"] = mt.oi_usd.round(0)
for c in ("top_acct_ls", "top_pos_ls", "acct_ls", "taker_ls"):
    if c in mt: mt[c] = mt[c].round(4)
mt.to_csv(os.path.join(OUT, "fut_metrics_1h.csv.gz"), index=False, compression="gzip")
print("fut_metrics_1h", len(mt), mt.date.min(), "~", mt.date.max())

# ── 4) Coin Metrics
MET = "PriceUSD,CapMVRVCur,CapMrktCurUSD,FlowInExNtv,FlowOutExNtv,FlowInExUSD,FlowOutExUSD,SplyExNtv,HashRate,IssTotNtv,IssTotUSD,AdrActCnt,TxCnt,TxTfrCnt,FeeTotNtv,SplyCur,volume_reported_spot_usd_1d"
rows = []; url = f"https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc&metrics={MET}&frequency=1d&start_time=2010-07-18&page_size=10000"
while url:
    raw = fetch(url); j = json.loads(raw); rows += j["data"]; url = j.get("next_page_url")
cm = pd.DataFrame(rows); cm["date"] = pd.to_datetime(cm["time"]).dt.tz_localize(None).dt.normalize()
for c in MET.split(","): cm[c] = pd.to_numeric(cm.get(c), errors="coerce")
cm[["date"] + MET.split(",")].to_csv(os.path.join(OUT, "cm_daily.csv"), index=False)
print("cm_daily", len(cm), cm.date.min().date(), "~", cm.date.max().date())

# ── 5) BGeometrics (있던 파일에 이어 붙임. 요청 제한이 빡빡해 천천히)
BG = ["sth-sopr", "lth-sopr", "sopr", "realized-loss", "nupl", "supply-loss", "supply-profit", "sth-realized-price", "lth-realized-price",
      "realized-price", "sth-mvrv", "lth-mvrv", "puell-multiple", "hashribbons", "etf-flow-btc", "open-interest-futures", "funding-rate", "nrpl-usd",
      "asopr", "reserve-risk", "rhodl-ratio", "vdd-multiple", "mvrv-zscore", "true-market-mean", "balanced-price", "cvdd", "terminal-price", "etf-btc-total"]
ok = []
for n in BG:
    fn = os.path.join(OUT, "bg", "BG_" + n.replace("-", "_") + ".csv")
    old = None
    if os.path.exists(fn): old = pd.read_csv(fn)
    elif PRIOR:
        pf = os.path.join(PRIOR, "..", "extra2", "BG_" + n.replace("-", "_") + ".csv")
        if os.path.exists(pf): old = pd.read_csv(pf)
    start = "2022-11-15" if old is None else str(old["d"].iloc[-1])[:10]
    raw = fetch(f"https://bitcoin-data.com/v1/{n}?startday={start}", tries=2)
    try:
        new = pd.DataFrame(json.loads(raw)) if raw else None
    except Exception:
        new = None
    if new is not None and len(new) and "d" in new.columns:
        new = new[[c for c in new.columns if c not in ("delayed", "message")]]
        d = new if old is None else pd.concat([old, new], ignore_index=True).drop_duplicates("d", keep="last")
        d.to_csv(fn, index=False); ok.append(f"{n}({str(d['d'].iloc[-1])[:10]})")
    elif old is not None:
        old.to_csv(fn, index=False); ok.append(f"{n}(옛것 {str(old['d'].iloc[-1])[:10]})")
    time.sleep(5)
print("bg:", ok)
