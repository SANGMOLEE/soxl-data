"""규칙 검증 공용 함수 (2026-12-22). 일봉은 fetch.py 가 받은 Yahoo 자료. 배당·분할 조정 시고저종 사용."""
import os, functools
import numpy as np, pandas as pd
D = os.environ.get("RULELAB_DAILY", "/tmp/w/daily/")
END = pd.Timestamp("2026-12-21")
U = {"SOXL":"SOXX","TQQQ":"QQQ","UPRO":"SPY","TNA":"IWM","TECL":"XLK","FAS":"XLF","KORU":"EWY","YINN":"FXI","EDC":"EEM","ERX":"XLE",
     "NUGT":"GDX","DRN":"IYR","CURE":"XLV","TMF":"TLT","BRZU":"EWZ","UCO":"USO","AGQ":"SLV"}
CORE = list(U)
LATE = ["LABU","NAIL","DPST","GDXU","HIBL","WEBL","DFEN","RETL","GUSH"]

def raw(t):
    return pd.read_csv(D + t.replace("^","_").replace("=","_") + ".csv", parse_dates=["date"]).set_index("date").loc[:END]

@functools.lru_cache(None)
def load(t):
    d = raw(t); f = (d.adj / d.close).fillna(1.0)
    x = pd.DataFrame({k: d[k] * f for k in ("open","high","low","close")}); x["vol"] = d.volume
    x["ok"] = (d.volume > 0) & (d.high > d.low) if not t.startswith("^") else True
    p = x.close.shift(1)
    x["r"] = x.close / p - 1; x["gap"] = x.open / p - 1; x["oc"] = x.close / x.open - 1
    x["ibs"] = ((x.close - x.low) / (x.high - x.low).replace(0, np.nan)).clip(0, 1)
    x["s20"] = x.r.rolling(20).std().shift(1)            # 전일까지의 20일 변동성
    x["ma200"] = x.close.rolling(200).mean(); x["ma5"] = x.close.rolling(5).mean()
    up = x.close.diff().clip(lower=0); dn = (-x.close.diff()).clip(lower=0)
    x["rsi2"] = 100 - 100 / (1 + up.ewm(alpha=.5, adjust=False).mean() / dn.ewm(alpha=.5, adjust=False).mean().replace(0, np.nan))
    x["t"] = t
    return x

CAL = raw("SPY").index
def bucket(dates): return CAL.searchsorted(pd.DatetimeIndex(dates)) // 10      # 10거래일 묶음

def fwd(x, k):  return x.close.shift(-k) / x.close - 1      # 종가 → k일 뒤 종가
def overnight(x): return x.open.shift(-1) / x.close - 1     # 종가 → 다음 시가
def next_oc(x): return x.close.shift(-1) / x.open.shift(-1) - 1

def cl_t(v, dates):
    v = np.asarray(v, float); n = len(v)
    if n < 3: return np.nan
    g = pd.Series(v - v.mean()).groupby(bucket(dates)).sum()
    se = np.sqrt((g ** 2).sum()) / n
    return v.mean() / se if se > 0 else np.nan

def summ(v, dates=None):
    v = np.asarray(v, float); m = ~np.isnan(v); v = v[m]
    if len(v) == 0: return dict(n=0)
    s = np.sort(v); w = v[v > 0].sum(); l = -v[v <= 0].sum()
    o = dict(n=len(v), win=(v > 0).mean(), med=np.median(v), ex3=s[:-3].mean() if len(v) > 3 else np.nan, mean=v.mean(), worst=v.min(), pf=w / l if l > 0 else np.inf)
    if dates is not None: o["t"] = cl_t(v, pd.DatetimeIndex(dates)[m])
    return o
def line(nm, o, w=34):
    if o["n"] == 0: return f"{nm:{w}s}    0건"
    return (f"{nm:{w}s} {o['n']:5d}건 이익 {o['win']*100:3.0f}% 중앙 {o['med']*100:+6.2f} 상위3뺀 {o['ex3']*100:+6.2f} 평균 {o['mean']*100:+6.2f} 최악 {o['worst']*100:+6.1f} 손익비합 {o['pf']:4.2f}"
            + (f" t {o['t']:+.1f}" if "t" in o else ""))

def placebo(x, sig, ret, n=10000, seed=1):
    """같은 종목·같은 변동성 5분위에서 같은 수를 무작위로 뽑은 평균과 비교 (단측 p)."""
    rng = np.random.default_rng(seed); r = ret.values; ok = ~np.isnan(r) & x.ok.values & ~np.isnan(x.s20.values)
    q = np.full(len(x), -1); q[ok] = pd.qcut(x.s20.values[ok], 5, labels=False)
    s = sig.values & ok; m = r[s].mean(); tot = np.zeros(n)
    for k in range(5):
        c = (s & (q == k)).sum()
        if c: tot += rng.choice(r[ok & (q == k)], (n, c)).sum(axis=1)
    pl = tot / s.sum()
    return m, pl.mean(), (np.sum(pl >= m) + 1) / (n + 1)
