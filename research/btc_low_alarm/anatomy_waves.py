# -*- coding: utf-8 -*-
"""약세장 끝자락의 '파동 저점'마다 전 항목 특징표를 만든다.

파동 저점 = 시간봉 고가·저가 기준으로, 찍은 뒤 10% 이상 되오른 저점. 그중 '신저가(앞 파동 저점보다 낮음)'만 뽑는다.
항목: 가격·시간 / 그 시간의 매매(시간봉) / 1분봉 / 거래소 흐름·채굴(일별 온체인) / 선물 / 심리 / 다른 시장
출력: output/anatomy_waves.csv, output/anatomy_waves.txt
"""
import os
import numpy as np, pandas as pd
import anatomy_lib as al

OUT = os.path.join(al.S, "output"); os.makedirs(OUT, exist_ok=True)
L = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); L.append(s)

h = al.load_hourly()
# ── 일별 온체인(Coin Metrics)
cm = al.rd("cm_daily.csv").set_index("date")
cm["in_z"] = (cm.FlowInExNtv - cm.FlowInExNtv.rolling(90).mean().shift(1)) / cm.FlowInExNtv.rolling(90).std().shift(1)
cm["net"] = cm.FlowInExNtv - cm.FlowOutExNtv; cm["net7"] = cm.net.rolling(7).sum(); cm["net3"] = cm.net.rolling(3).sum()
cm["in3x"] = cm.FlowInExNtv.rolling(3).mean() / cm.FlowInExNtv.rolling(90).median().shift(3)
cm["exbal30"] = cm.SplyExNtv.pct_change(30)
cm["puell"] = cm.IssTotUSD.rolling(7).mean() / cm.IssTotUSD.rolling(365).mean()
cm["hr30"] = cm.HashRate.rolling(30).mean(); cm["hr60"] = cm.HashRate.rolling(60).mean(); cm["hash_cap"] = cm.hr30 < cm.hr60
cm["hr_dd"] = cm.hr30 / cm.hr30.cummax() - 1
cm["spotvx"] = cm.volume_reported_spot_usd_1d / cm.volume_reported_spot_usd_1d.rolling(30).median().shift(1)
cm["mvrv"] = cm.CapMVRVCur; cm["nupl"] = 1 - 1 / cm.CapMVRVCur
cm["adr_x"] = cm.AdrActCnt / cm.AdrActCnt.rolling(90).median().shift(1)
# ── 선물
fu = al.rd("fut_1h.csv.gz").set_index("date").sort_index(); fu["vx"] = fu.volume / fu.volume.rolling(720, min_periods=300).median().shift(1)
pr = al.rd("fut_premium_1h.csv.gz").set_index("date").sort_index()
fr = al.rd("fut_funding.csv").set_index("date").sort_index()
mt = al.rd("fut_metrics_1h.csv.gz").set_index("date").sort_index()
# ── 심리·다른 시장
fng = al.rd("FNG.csv").set_index("date").sort_index(); dvol = al.rd("DVOL.csv").set_index("date").sort_index()
nq = al.rd("Y_NASDAQ.csv").set_index("date").sort_index(); eth = al.rd("Y_ETHUSD.csv").set_index("date").sort_index()
stb = al.rd("STABLECOINS.csv").set_index("date").sort_index()
m1 = al.rd("m1_windows.csv.gz").set_index("date").sort_index()

# ── 파동 저점 고르기
EV = []
for cy, c in al.CYCLES.items():
    z = al.zigzag_lows(h, c["start"], c["end"], 0.10)
    prev = np.inf; wave = 0; first_t = None; hist = []
    for t, lo, conf, pt, ph in z:
        if lo >= prev: continue
        r = h.loc[t]
        ratio = lo / r.rp
        zone = ratio <= 1.15
        d = dict(cy=cy, t=t, low=lo, conf=conf, prev_low=prev if np.isfinite(prev) else np.nan, peak_t=pt, peak=ph, ratio=ratio, zone=zone)
        prev = lo
        if not zone: continue
        EV.append(d)
# 6시간 안에 붙은 것은 더 낮은 것만
EV2 = []
for d in EV:
    if EV2 and EV2[-1]["cy"] == d["cy"] and (d["t"] - EV2[-1]["t"]).total_seconds() <= 6 * 3600:
        d["prev_low"] = EV2[-1]["prev_low"]; EV2[-1] = d
    else: EV2.append(d)
EV = EV2

rows = []
for cy in al.CYCLES:
    evs = [d for d in EV if d["cy"] == cy]; c = al.CYCLES[cy]
    fin_t = pd.Timestamp(c["final"]) if c["final"] else None
    fin_low = h.low.loc[fin_t - pd.Timedelta(hours=3): fin_t + pd.Timedelta(hours=3)].min() if fin_t is not None else np.nan
    first_cap = None; hist = []
    ath_t = h.high.loc[:c["start"]].idxmax() if cy != "2020" else pd.Timestamp("2017-12-17")
    for k, d in enumerate(evs):
        t = d["t"]; r = h.loc[t]; i = h.index.get_loc(t); lo = d["low"]; day = t.normalize()
        f = dict(cy=cy, wave=k + 1, t=t, kst=al.kst(t), wd="월화수목금토일"[(t + al.KST).weekday()], low=lo, ratio=d["ratio"])
        f["final"] = bool(fin_t is not None and abs((t - fin_t).total_seconds()) <= 3 * 3600)
        f["to_final"] = fin_low / lo - 1 if fin_t is not None else np.nan
        f["days_to_final"] = (fin_t - t).total_seconds() / 86400 if fin_t is not None else np.nan
        # 가격·시간
        f["ath_dd"] = lo / r.ath - 1; f["days_ath"] = (t - ath_t).days
        f["vs200d"] = lo / r.ma200 - 1; f["vs200w"] = lo / r.ma200w - 1
        f["vs_prev"] = lo / d["prev_low"] - 1 if d["prev_low"] == d["prev_low"] else np.nan
        f["h_prev"] = (t - hist[-1]["t"]).total_seconds() / 3600 if hist else np.nan
        f["from_peak"] = lo / d["peak"] - 1; f["h_from_peak"] = (t - d["peak_t"]).total_seconds() / 3600
        f["days_wave1"] = (t - evs[0]["t"]).total_seconds() / 86400
        f["below_days"] = int((cm.mvrv.loc[ath_t:day - pd.Timedelta(days=1)] < 1).sum())
        # 그 시간
        for kcol in ("vx", "vx24", "vx72max", "dd24", "dd72", "dd7d", "dd30d", "sig24", "wick", "ret", "rsi_d", "rsi_h", "rsi_w", "sig60"): f[kcol] = r[kcol]
        w72 = h.iloc[max(0, i - 72): i + 1]; f["h_since_climax"] = (t - w72.vx.idxmax()).total_seconds() / 3600
        f["dd24s"] = r.dd24 / r.sig60; f["dd72s"] = r.dd72 / r.sig60
        for n, kcol in ((1, "up1h"), (4, "up4h"), (24, "up24h"), (168, "up7d")):
            f[kcol] = h.high.iloc[i + 1: i + 1 + n].max() / lo - 1 if i + 1 < len(h) else np.nan
        f["hour_kst"] = (t + al.KST).hour
        # 앞 파동 대비 강도
        if hist:
            f["vx_rel"] = r.vx72max / max(x["vx72max"] for x in hist); f["v24_rel"] = r.vx24 / max(x["vx24"] for x in hist)
            f["rsi_up"] = r.rsi_d - min(x["rsi_d"] for x in hist); f["rsi_min_prev"] = min(x["rsi_d"] for x in hist)
        # 시장가 매수 비중·평균 체결 크기 (Binance)
        if "tb" in h and r.get("tb") == r.get("tb"):
            f["tb"] = r.tb; f["tb24"] = r.tb24
            f["avgtr_x"] = r.avg_trade / h.avg_trade.iloc[max(0, i - 720): i].median()
            f["tb_next3"] = h.tbb.iloc[i + 1: i + 4].sum() / h.volume.iloc[i + 1: i + 4].sum() if i + 3 < len(h) else np.nan
        # 일별 온체인 (그날 값 — 다음 날 확인 가능)
        day0 = day                                                                                               # 심리·다른 시장은 그날 값 그대로
        if day not in cm.index and day - pd.Timedelta(days=1) in cm.index: day = day - pd.Timedelta(days=1)      # 온체인만: 오늘 값이 아직 없으면 어제 값
        if day in cm.index:
            q = cm.loc[day]
            for kcol in ("mvrv", "nupl", "in_z", "net3", "net7", "in3x", "exbal30", "puell", "hash_cap", "hr_dd", "spotvx", "adr_x"): f[kcol] = q[kcol]
            f["in_z_max3"] = cm.in_z.loc[day - pd.Timedelta(days=2): day].max()
            f["spotvx_max3"] = cm.spotvx.loc[day - pd.Timedelta(days=2): day].max()
            f["hash_cap_60d"] = bool(cm.hash_cap.loc[day - pd.Timedelta(days=60): day].any())
        # 선물
        if t in fu.index:
            f["fut_vx"] = fu.vx.loc[t]
            p24 = pr.loc[t - pd.Timedelta(hours=24): t]
            f["prem_min24"] = p24.low.min() * 1e4; f["prem_close"] = pr.close.asof(t) * 1e4          # bp
            f["prem_neg_h24"] = int((p24.close < 0).sum())
            f["fund24"] = fr.rate.loc[t - pd.Timedelta(hours=24): t].sum() * 1e4
            nxt = fr.rate.loc[t: t + pd.Timedelta(hours=9)]; f["fund_next"] = nxt.iloc[0] * 1e4 if len(nxt) else np.nan
            f["fund_min72"] = fr.rate.loc[t - pd.Timedelta(hours=72): t + pd.Timedelta(hours=9)].min() * 1e4
        if len(mt) and mt.index[0] <= t <= mt.index[-1] + pd.Timedelta(hours=1):
            o = mt.oi_btc; now_oi = o.asof(t + pd.Timedelta(minutes=55))
            for n, kcol in ((24, "oi24"), (72, "oi72"), (168, "oi7d")):
                f[kcol] = now_oi / o.loc[t - pd.Timedelta(hours=n): t].max() - 1
            f["oi_after24"] = o.asof(t + pd.Timedelta(hours=24)) / now_oi - 1 if t + pd.Timedelta(hours=24) <= mt.index[-1] else np.nan
            f["acct_ls"] = mt.acct_ls.asof(t); f["acct_ls_chg24"] = mt.acct_ls.asof(t) / mt.acct_ls.asof(t - pd.Timedelta(hours=24)) - 1
            f["top_pos_ls"] = mt.top_pos_ls.asof(t)
        # 심리
        if fng.index[0] <= day0 <= fng.index[-1]:
            f["fng"] = fng.value.asof(day0); f["fng_min30"] = fng.value.loc[day0 - pd.Timedelta(days=30): day0].min()
        if dvol.index[0] <= day0 <= dvol.index[-1]:
            f["dvol"] = dvol.close.asof(day0); f["dvol_max7"] = dvol.high.loc[day0 - pd.Timedelta(days=7): day0].max()
        # 다른 시장 (전일 종가까지)
        if nq.index[0] <= day0 <= nq.index[-1] + pd.Timedelta(days=4):
            c_ = nq.close.loc[:day0 - pd.Timedelta(days=1)]
            f["nq_dd"] = c_.iloc[-1] / c_.iloc[-252:].max() - 1; f["nq_5d"] = c_.iloc[-1] / c_.iloc[-6] - 1; f["nq_vs200"] = c_.iloc[-1] / c_.iloc[-200:].mean() - 1
        if eth.index[0] <= day0 <= eth.index[-1] + pd.Timedelta(days=2):
            eb = (eth.close / h.close.resample("1D").last().reindex(eth.index)).dropna(); eb = eb.loc[:day0]
            if len(eb) > 8: f["ethbtc_7d"] = eb.iloc[-1] / eb.iloc[-8] - 1
        if stb.index[0] <= day0 <= stb.index[-1] + pd.Timedelta(days=2) and len(stb.loc[:day0]) > 31:
            s_ = stb.usd.loc[:day0]; f["stable_30d"] = s_.iloc[-1] / s_.iloc[-31] - 1
        # 1분봉
        w = m1.loc[t - pd.Timedelta(hours=6): t + pd.Timedelta(hours=6)]
        if len(w) > 300:
            tm = m1.low.loc[t: t + pd.Timedelta(minutes=59)].idxmin(); lm = m1.low.loc[tm]
            f["min_kst"] = al.kst(tm, "%H:%M"); f["low_1m"] = lm
            bef = m1.loc[tm - pd.Timedelta(hours=24): tm]; aft = m1.loc[tm: tm + pd.Timedelta(hours=24)]
            for pc in (0.02, 0.05):
                b = bef[bef.high >= lm * (1 + pc)]; a = aft[aft.high >= lm * (1 + pc)]
                f[f"fall{int(pc*100)}_min"] = (tm - b.index[-1]).total_seconds() / 60 if len(b) else np.nan
                f[f"rise{int(pc*100)}_min"] = (a.index[0] - tm).total_seconds() / 60 if len(a) else np.nan
            base = m1.volume.loc[tm - pd.Timedelta(hours=72): tm - pd.Timedelta(hours=6)].median()
            w3 = m1.loc[tm - pd.Timedelta(hours=3): tm + pd.Timedelta(hours=3)]
            f["m_vx"] = m1.volume.loc[tm] / base; f["m_vx_max"] = w3.volume.max() / base
            f["m_climax_lag"] = (tm - w3.volume.idxmax()).total_seconds() / 60
            v10 = m1.volume.loc[tm - pd.Timedelta(minutes=5): tm + pd.Timedelta(minutes=5)].sum(); v120 = m1.volume.loc[tm - pd.Timedelta(minutes=60): tm + pd.Timedelta(minutes=60)].sum()
            f["m_share10"] = v10 / v120
            b10 = m1.loc[tm - pd.Timedelta(minutes=10): tm - pd.Timedelta(minutes=1)]; a10 = m1.loc[tm + pd.Timedelta(minutes=1): tm + pd.Timedelta(minutes=10)]
            f["m_tb_before"] = b10.taker_buy_base.sum() / b10.volume.sum(); f["m_tb_after"] = a10.taker_buy_base.sum() / a10.volume.sum()
            f["m_range_max"] = ((w3.high - w3.low) / w3.low).max()
            f["m_newlows_3h"] = int((bef.low.iloc[-180:] <= bef.low.cummin().iloc[-180:]).sum())
            f["m_up15"] = m1.high.loc[tm: tm + pd.Timedelta(minutes=15)].max() / lm - 1; f["m_up60"] = m1.high.loc[tm: tm + pd.Timedelta(minutes=60)].max() / lm - 1
        hist.append(dict(t=t, vx72max=r.vx72max, vx24=r.vx24, rsi_d=r.rsi_d))
        rows.append(f)

T = pd.DataFrame(rows)
T.to_csv(os.path.join(OUT, "anatomy_waves.csv"), index=False)

def tab(title, cols, fmt):
    P(f"\n== {title}")
    P("  사이클 파동 저점시각(한국)       저가 | " + " | ".join(c for c, _ in fmt))
    for r in T.itertuples():
        d = r._asdict(); cells = []
        for (nm, f_), c in zip(fmt, cols):
            v = d.get(c)
            cells.append("   -  " if v is None or (isinstance(v, float) and v != v) else (f_.format(v) if not isinstance(v, (bool, np.bool_)) else ("예" if v else "아니오")))
        P(f"  {r.cy} #{r.wave} {r.kst}({r.wd}) {r.low:>9,.0f}{'★' if r.final else ' '}| " + " | ".join(cells))

tab("1. 가격·시간 (★ = 사이클 최종 저점)", ["ratio", "ath_dd", "days_ath", "vs200d", "vs200w", "vs_prev", "h_prev", "days_wave1", "below_days", "to_final", "days_to_final"],
    [("저가÷실현가", "{:5.2f}"), ("고점대비", "{:+5.0%}"), ("고점후일", "{:4.0f}"), ("200일선", "{:+5.0%}"), ("200주선", "{:+5.0%}"), ("앞파동比", "{:+5.0%}"), ("앞파동뒤h", "{:6.0f}"), ("1파뒤일", "{:5.1f}"), ("실현가아래일", "{:4.0f}"), ("최종저점까지", "{:+5.0%}"), ("일", "{:5.1f}")])
tab("2. 그 시간의 매매 — 강도", ["vx", "vx24", "vx72max", "h_since_climax", "dd24", "dd72", "dd7d", "dd24s", "dd72s", "sig24", "vx_rel", "v24_rel"],
    [("시간거래량배", "{:5.1f}"), ("24h배", "{:4.1f}"), ("72h최대배", "{:5.1f}"), ("절정뒤h", "{:3.0f}"), ("24h낙폭", "{:+4.0%}"), ("72h", "{:+4.0%}"), ("7일", "{:+4.0%}"), ("24hσ", "{:5.1f}"), ("72hσ", "{:5.1f}"), ("종가σ", "{:+5.1f}"), ("앞파동比 거래", "{:4.2f}"), ("24h比", "{:4.2f}")])
tab("3. 그 시간의 매매 — 과매도·되오름", ["rsi_d", "rsi_h", "rsi_w", "rsi_up", "wick", "up1h", "up4h", "up24h", "up7d", "hour_kst"],
    [("RSI일", "{:3.0f}"), ("시간", "{:3.0f}"), ("주", "{:3.0f}"), ("앞파동최저比", "{:+4.0f}"), ("아래꼬리", "{:5.1%}"), ("+1h", "{:+4.0%}"), ("+4h", "{:+4.0%}"), ("+24h", "{:+4.0%}"), ("+7일", "{:+4.0%}"), ("한국시", "{:2.0f}")])
tab("4. 1분봉 (Binance, 2017-08~)", ["min_kst", "fall2_min", "fall5_min", "rise2_min", "rise5_min", "m_vx", "m_vx_max", "m_climax_lag", "m_share10", "m_tb_before", "m_tb_after", "m_up15", "m_up60", "m_newlows_3h"],
    [("저점 분", "{}"), ("−2%에 분", "{:5.0f}"), ("−5%에 분", "{:5.0f}"), ("+2%에 분", "{:5.0f}"), ("+5%에 분", "{:5.0f}"), ("그분 거래배", "{:5.0f}"), ("±3h최대", "{:5.0f}"), ("절정뒤분", "{:4.0f}"), ("10분몫", "{:4.0%}"), ("앞10분 시장가매수", "{:4.0%}"), ("뒤10분", "{:4.0%}"), ("+15분", "{:+5.1%}"), ("+60분", "{:+5.1%}"), ("3h신저가분", "{:3.0f}")])
tab("5. 시장가 매수 비중·체결 크기 (Binance 현물)", ["tb", "tb24", "tb_next3", "avgtr_x"],
    [("그시간 매수비중", "{:4.0%}"), ("24h", "{:4.0%}"), ("다음3h", "{:4.0%}"), ("평균체결크기배", "{:4.1f}")])
tab("6. 거래소 흐름·채굴·가치 (일별, 그날 값)", ["mvrv", "nupl", "in_z", "in_z_max3", "in3x", "net3", "net7", "exbal30", "spotvx_max3", "puell", "hash_cap", "hash_cap_60d", "hr_dd", "adr_x"],
    [("MVRV", "{:4.2f}"), ("NUPL", "{:+5.2f}"), ("유입z", "{:+5.1f}"), ("3일최대z", "{:+5.1f}"), ("3일유입배", "{:4.1f}"), ("3일순유입", "{:+8,.0f}"), ("7일순유입", "{:+8,.0f}"), ("거래소잔고30일", "{:+5.1%}"), ("현물거래배", "{:4.1f}"), ("퓨엘", "{:4.2f}"), ("해시항복", "{}"), ("60일안", "{}"), ("해시낙폭", "{:+4.0%}"), ("활성주소배", "{:4.2f}")])
tab("7. 선물 (Binance 무기한, 2020~ / 미결제약정 2021-12~)", ["fut_vx", "prem_min24", "prem_close", "prem_neg_h24", "fund24", "fund_next", "fund_min72", "oi24", "oi72", "oi7d", "oi_after24", "acct_ls", "acct_ls_chg24", "top_pos_ls"],
    [("선물거래배", "{:5.1f}"), ("괴리최저bp", "{:+6.0f}"), ("그시간bp", "{:+5.0f}"), ("24h중음수h", "{:3.0f}"), ("펀딩24hbp", "{:+5.1f}"), ("다음펀딩", "{:+5.1f}"), ("72h최저", "{:+5.1f}"), ("미결제24h", "{:+4.0%}"), ("72h", "{:+4.0%}"), ("7일", "{:+4.0%}"), ("뒤24h", "{:+4.0%}"), ("계정롱숏", "{:4.2f}"), ("24h변화", "{:+4.0%}"), ("큰손롱숏", "{:4.2f}")])
tab("8. 심리·다른 시장", ["fng", "fng_min30", "dvol", "dvol_max7", "nq_dd", "nq_5d", "nq_vs200", "ethbtc_7d", "stable_30d"],
    [("공포지수", "{:3.0f}"), ("30일최저", "{:3.0f}"), ("DVOL", "{:4.0f}"), ("7일최고", "{:4.0f}"), ("나스닥 고점比", "{:+4.0%}"), ("5일", "{:+4.0%}"), ("200일선比", "{:+4.0%}"), ("ETH/BTC 7일", "{:+4.0%}"), ("스테이블 30일", "{:+5.1%}")])
open(os.path.join(OUT, "anatomy_waves.txt"), "w").write("\n".join(L) + "\n")
