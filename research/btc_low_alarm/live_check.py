# -*- coding: utf-8 -*-
"""지금 이 순간 비트코인에 '바닥 투매'가 나왔는지 점검표대로 확인한다 (저점해부 보고서 8장의 단계).

  ① 자리      일봉 종가가 실현가격 아래
  ② 본 투매   실현가격 아래에서 · 24시간 거래량 평소의 4.4배 이상 · 72시간 낙폭 −25% 이상
  ③ 그 뒤     본 투매 뒤 두 번째 이후 신저가
  ④ 저점 순간 붕괴형(72시간 −35% 이상 + 시간봉이 저가보다 15% 넘게 되올라 마감) 또는
              조용형(본 투매 7일 이상 뒤, 평소 거래량으로 1~2%만 깨는 신저가)
지표 정의는 anatomy_lib.load_hourly 와 같다 (평소 = 직전 720시간의 가운데 값).
쓰는 법: python3 live_check.py
"""
import json, os, sys, time, urllib.request
import numpy as np, pandas as pd

S = os.path.dirname(os.path.abspath(__file__)); KST = pd.Timedelta(hours=9)
WAVE_LOW = 50855.0; WAVE_T = pd.Timestamp("2026-12-03 12:00")        # 지금까지의 사이클 저가 (UTC 12시 봉 = 한국 시간 21시대)
PRE = pd.Timestamp("2026-12-03 03:00")                               # 급락 직전 (한국 시간 12월 3일 12시 봉)
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
def get(url):
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=40) as r: return json.loads(r.read().decode())
        except Exception as e: last = e; time.sleep(2 + 2 * k)
    raise RuntimeError(f"{url} -> {last}")
def k(t): return (pd.Timestamp(t) + KST).strftime("%m-%d %H시")

# ---------- 현물 시간봉 (Binance) · 실현가격 (코인메트릭스, 하루 늦음)
rows = []; st = int((pd.Timestamp.now("UTC") - pd.Timedelta(days=70)).timestamp() * 1000)
while True:
    j = get(f"https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1h&limit=1000&startTime={st}")
    rows += j
    if len(j) < 1000: break
    st = j[-1][0] + 1
h = pd.DataFrame(rows).iloc[:, :6]; h.columns = ["t", "open", "high", "low", "close", "volume"]; h = h.astype(float)
h["date"] = pd.to_datetime(h.t, unit="ms"); h = h.drop_duplicates("date").set_index("date").sort_index()
now_utc = pd.Timestamp.now("UTC").tz_localize(None); live = h.index[-1]; frac = (now_utc - live).total_seconds() / 3600
j = get("https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc&metrics=PriceUSD,CapMVRVCur&frequency=1d&start_time=2026-11-20&page_size=100")
oc = pd.DataFrame(j["data"]); oc["date"] = pd.to_datetime(oc.time).dt.tz_localize(None).dt.normalize()
oc["rp"] = oc.PriceUSD.astype(float) / oc.CapMVRVCur.astype(float); RP = float(oc.rp.iloc[-1]); RPd = oc.date.iloc[-1]

med = h.volume.rolling(720, min_periods=300).median().shift(1); h["vx"] = h.volume / med
v24 = h.volume.rolling(24).sum(); h["vx24"] = v24 / v24.rolling(720, min_periods=300).median().shift(24)
h["dd72"] = h.low / h.high.rolling(72, min_periods=1).max() - 1; h["dd24"] = h.low / h.high.rolling(24, min_periods=1).max() - 1
h["up"] = h.close / h.low - 1
px = h.close.iloc[-1]; d24 = h.iloc[-25:]; done = h.iloc[:-1]                      # done = 마감된 봉만
P(f"== 지금: 한국 시간 {(now_utc + KST):%m-%d %H:%M} · 비트코인 {px:,.0f} · 실현가격 {RP:,.0f} ({RPd:%m-%d} 값) · 가격 ÷ 실현가격 {px / RP:.3f}")

# ---------- 사이클 저가가 깨졌나
aft = h[WAVE_T + pd.Timedelta(hours=1):]
lo = aft.low.min(); lod = aft.low.idxmin(); hi = aft.high.max(); hid = aft.high.idxmax()
P(f"\n== 1. 12월 3일 저가 {WAVE_LOW:,.0f} 뒤")
P(f"  그 뒤 최저 {lo:,.0f} ({k(lod)}) → " + (f"★ 신저가 ({lo / WAVE_LOW - 1:+.1%})" if lo < WAVE_LOW else f"안 깨짐 (저가보다 {lo / WAVE_LOW - 1:+.1%})") + f" · 그 뒤 최고 {hi:,.0f} ({k(hid)}, 저가 대비 {hi / WAVE_LOW - 1:+.1%})")
P(f"  지금 값은 저가보다 {px / WAVE_LOW - 1:+.1%} · 급락 직전({h.close.get(PRE, np.nan):,.0f})보다 {px / h.close.get(PRE, np.nan) - 1:+.1%}")
P(f"  최근 24시간: 고가 {d24.high.max():,.0f} · 저가 {d24.low.min():,.0f} ({k(d24.low.idxmin())}) · 등락 {px / h.close.iloc[-25] - 1:+.1%}")

# ---------- 거래량 · 낙폭
c24 = done.iloc[-24:]
P(f"\n== 2. 투매 크기 (마감된 시간봉 기준, 진행 중인 봉은 {frac:.0%} 지남)")
P(f"  한 시간 거래량: 최근 24시간 최고 평소의 {c24.vx.max():.1f}배 ({k(c24.vx.idxmax())}) · 직전 봉 {done.vx.iloc[-1]:.1f}배 · 진행 중인 봉 {h.vx.iloc[-1]:.1f}배(같은 속도면 {h.vx.iloc[-1] / max(frac, 0.05):.1f}배)")
P(f"  24시간 거래량: 지금 평소의 {done.vx24.iloc[-1]:.1f}배 · 최근 24시간 최고 {c24.vx24.max():.1f}배 · 12월 3일 뒤 최고 {done.vx24[WAVE_T:].max():.1f}배 ({k(done.vx24[WAVE_T:].idxmax())})  [기준 4.4배]")
P(f"  72시간 낙폭: 지금 {h.dd72.iloc[-1]:+.1%} · 최근 24시간 가장 깊은 값 {d24.dd72.min():+.1%} · 12월 3일 뒤 가장 깊은 값 {h.dd72[WAVE_T - pd.Timedelta(hours=1):].min():+.1%}  [본 투매 −25% · 붕괴형 −35%]")
h72 = h.high.iloc[-72:].max(); P(f"  72시간 고가 {h72:,.0f} ({k(h.high.iloc[-72:].idxmax())}) → −25%는 {h72 * 0.75:,.0f} · −35%는 {h72 * 0.65:,.0f}")
P("  최근 12시간:")
for t, r in h.iloc[-12:].iterrows():
    P(f"    {k(t)} 저가 {r.low:,.0f} 종가 {r.close:,.0f} · 거래량 {r.vx:4.1f}배 · 24시간 {r.vx24:3.1f}배 · 72시간 낙폭 {r.dd72:+.1%}" + ("  (진행 중)" if t == live else ""))

# ---------- 일봉 종가와 실현가격
dly = h.resample("1D").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).iloc[-6:]
P("\n== 3. 일봉(한국 시간 09:00 마감) 종가 ↔ 실현가격")
for t, r in dly.iterrows():
    rp_t = oc.set_index("date").rp.reindex([t], method="ffill").iloc[0]
    tag = "(진행 중)" if t == dly.index[-1] else ("★ 아래 마감" if r.close < rp_t else "위 마감")
    P(f"  {t:%m-%d} 저가 {r.low:,.0f} 종가 {r.close:,.0f} · 실현가격 {rp_t:,.0f} → {r.close / rp_t - 1:+.1%} {tag}")

# ---------- 선물 (트레이딩뷰 공개 봉)
P("\n== 4. 선물 (Binance 무기한)")
try:
    import fetch_tv as ft
    def tv(sym, n=400):
        d, err = ft.fetch(sym, "60", n, 0)
        if d is None: raise RuntimeError(f"{sym}: {err}")
        return d.set_index("date").sort_index()
    oi = tv("BINANCE:BTCUSDT.P_OI").close; o7 = oi[oi.index >= oi.index[-1] - pd.Timedelta(days=7)]
    P(f"  미결제약정 {oi.iloc[-1]:,.0f} BTC · 7일 최고 대비 {oi.iloc[-1] / o7.max() - 1:+.1%} · 급락 직전 대비 {oi.iloc[-1] / oi.asof(PRE) - 1:+.1%} · 24시간 {oi.iloc[-1] / oi.iloc[-25] - 1:+.1%}  [본 투매 때 7일 최고 대비 −12% 이상]")
    pm = tv("BINANCE:BTCUSDT_PREMIUM"); p24 = pm.iloc[-24:]
    P(f"  선물 − 현물 괴리(값이 이미 % 단위): 지금 {pm.close.iloc[-1]:+.2f}% · 24시간 최저 {p24.low.min():+.2f}% ({k(p24.low.idxmin())}) · 12월 3일 최저 {pm.low['2026-12-03 03:00':'2026-12-04 03:00'].min():+.2f}%  [본 투매 때 −1.0% 이하]")
    fr = tv("BINANCE:BTCUSDT.P_FR"); st_ = fr[fr.index.hour % 8 == 0].open.iloc[-3:]
    P("  확정 펀딩: " + " · ".join(f"{k(t)} {v * 100:+.4f}%" for t, v in st_.items()))
    ls = tv("BINANCE:BTCUSDT.P_LSR").close; P(f"  개인 계정 롱÷숏 {ls.iloc[-1]:.2f} (24시간 전 {ls.iloc[-25]:.2f})")
    lq = 0                                                  # 청산량은 volume 칸(BTC, OKX 는 0.01 BTC 단위) · 달러로 바꿔 세 거래소를 더한다
    for sym, mult in (("BINANCE:BTCUSDT.P_LQSELL", 1), ("BYBIT:BTCUSDT.P_LQSELL", 1), ("OKX:BTCUSDT.P_LQSELL", 0.01)):
        q = tv(sym); lq = lq + (q.volume * mult * q.close).rename(sym)
    lq = lq.dropna(); d3 = lq["2026-12-03 03:00":"2026-12-04 02:00"]
    P(f"  롱 강제 청산(Binance·Bybit·OKX 합): 최근 24시간 {lq.iloc[-24:].sum() / 1e6:,.0f}백만 달러 · 가장 큰 한 시간 {lq.iloc[-24:].max() / 1e6:,.0f}백만 ({k(lq.iloc[-24:].idxmax())}) | 12월 3일 급락 24시간 {d3.sum() / 1e6:,.0f}백만 · 가장 큰 한 시간 {d3.max() / 1e6:,.0f}백만")
except Exception as e:
    P(f"  받지 못함: {str(e)[:120]}")

# ---------- 판정
below_close = bool((dly.close.iloc[:-1] < [oc.set_index('date').rp.reindex([t], method='ffill').iloc[0] for t in dly.index[:-1]]).any())
w = done[WAVE_T - pd.Timedelta(hours=12):]; under = w[w.low < RP]
vol_ok = bool((under.vx24 >= 4.4).any()); dd_ok = bool((under.dd72 <= -0.25).any()); crash = bool(((w.dd72 <= -0.35) & (w.up >= 0.15)).any())
P("\n== 5. 판정")
P(f"  ① 일봉 종가가 실현가격 아래: {'충족' if below_close else '아직 아님'}")
P(f"  ② 본 투매: 거래량 4.4배 {'충족' if vol_ok else '미달'} · 72시간 −25% {'충족' if dd_ok else '미달'} → {'본 투매 나옴' if vol_ok and dd_ok else '본 투매 아님'}")
P(f"  ③ 12월 3일 저가 뒤 신저가: {'있음' if lo < WAVE_LOW else '없음'}")
P(f"  ④ 저점 순간(붕괴형): {'나옴' if crash else '안 나옴'} · 조용형: {'②가 먼저 있어야 함' if not (vol_ok and dd_ok) else '본 투매 뒤 7일 이상 지나야 함'}")
open(os.path.join(S, "output", "live_check.txt"), "w").write("\n".join(out) + "\n")
