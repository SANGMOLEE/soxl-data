# -*- coding: utf-8 -*-
"""SOXL 분봉 RSI 역추세 매매 전체 실험. 결과를 results.json 과 표준 출력으로 낸다.
실행: python scripts/rsi_intraday_20261203/run_all.py
"""
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab

pd.set_option("display.width", 250)
RNG = np.random.default_rng(20261203)
HI, LO = 75, 25           # 숏 기준, 롱 기준('20 근처')
OUT = {}

RULES = {
    "A_rsi50":     ("RSI 50 복귀 때 청산, 손절 없음",          dict(rsi_exit=50)),
    "B_opposite":  ("반대 극단(75↔25)까지 보유, 손절 없음",    dict(rsi_exit="opp")),
    "C_tp3":       ("+3% 익절만, 손절 없음(물릴 때 버티기)",    dict(tp=0.03)),
    "D_tp3_sl3":   ("+3% 익절 / −3% 손절",                     dict(tp=0.03, sl=0.03)),
    "E_tp3_sl6":   ("+3% 익절 / −6% 손절",                     dict(tp=0.03, sl=0.06)),
    "F_tp5_sl5":   ("+5% 익절 / −5% 손절",                     dict(tp=0.05, sl=0.05)),
    "G_rsi50_sl5": ("RSI 50 복귀 청산 + −5% 손절",             dict(rsi_exit=50, sl=0.05)),
    "H_8bars":     ("8봉 뒤 무조건 청산",                      dict(max_bars=8)),
}


def run(df, rsi, side, thr, kw, hi=HI, lo=LO, **more):
    kw = dict(kw)
    if kw.get("rsi_exit") == "opp":
        kw["rsi_exit"] = lo if side == "short" else hi
    return lab.simulate(df, rsi, side, thr, **kw, **more)


def clean(s):
    return {k: (None if isinstance(v, float) and not np.isfinite(v) else (float(v) if isinstance(v, (np.floating, float)) else (int(v) if isinstance(v, (np.integer,)) else v))) for k, v in s.items()}


def boot_ci(x, n=5000):
    x = np.asarray(x)
    if len(x) < 5:
        return (np.nan, np.nan)
    m = RNG.choice(x, (n, len(x)), replace=True).mean(axis=1)
    return (float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5)))


# ───────────────────────── 1. 신호 빈도 ─────────────────────────
print("=" * 30, "1. 신호 빈도")
freq = []
for itv in ["60m", "30m", "15m"]:
    for ses in ["ext", "rth"]:
        df = lab.load(itv, ses); r = lab.rsi_wilder(df.Close)
        days = len(set(df.index.date))
        row = dict(itv=itv, ses=ses, start=str(df.index[0].date()), end=str(df.index[-1].date()), bars=len(df), days=days,
                   bh=float(df.Close.iloc[-1] / df.Close.iloc[0] - 1),
                   pct_ge75=float((r >= 75).mean()), pct_le25=float((r <= 25).mean()), pct_le20=float((r <= 20).mean()),
                   n75=len(lab.entries(r, "short", 75)), n25=len(lab.entries(r, "long", 25)), n20=len(lab.entries(r, "long", 20)))
        freq.append(row); print(row)
OUT["freq"] = freq

# ───────────────────────── 2. 사건 연구 ─────────────────────────
print("=" * 30, "2. 사건 연구 (신호봉 종가 → h봉 뒤 종가, 유리한 방향이 +)")
ev = []
for itv, ses in [("60m", "ext"), ("60m", "rth"), ("30m", "ext"), ("15m", "ext")]:
    df = lab.load(itv, ses); r = lab.rsi_wilder(df.Close); c = df.Close.values; n = len(c)
    for side, thr in [("short", 75), ("short", 80), ("long", 25), ("long", 20)]:
        idx = lab.entries(r, side, thr); sgn = 1 if side == "long" else -1
        for h in (1, 4, 8, 16, 32):
            ii = idx[idx + h < n]; fr = sgn * (c[ii + h] / c[ii] - 1); base = sgn * (c[h:] / c[:-h] - 1)
            lo_, hi_ = boot_ci(fr)
            ev.append(dict(itv=itv, ses=ses, side=side, thr=thr, h=h, n=int(len(ii)), mean=float(fr.mean()), med=float(np.median(fr)),
                           win=float((fr > 0).mean()), ci_lo=lo_, ci_hi=hi_, base_mean=float(base.mean()), base_win=float((base > 0).mean()),
                           p10=float(np.percentile(fr, 10)), worst=float(fr.min())))
e = pd.DataFrame(ev); OUT["event"] = ev
print(e[(e.itv == "60m") & (e.ses == "ext")].assign(**{k: lambda d, k=k: (d[k] * 100).round(2) for k in ["mean", "med", "win", "ci_lo", "ci_hi", "base_mean", "base_win", "p10", "worst"]}).to_string(index=False))

# ───────────────────────── 3. 신호 뒤 추가 진행폭(에피소드) ─────────────────────────
print("=" * 30, "3. 에피소드: 신호가 뜬 뒤 값이 얼마나 더 갔나")
def episodes(df, r, side, thr):
    """신호봉 종가에서 시작, RSI가 50으로 되돌아오는 봉에서 끝."""
    c, h, l = df.Close.values, df.High.values, df.Low.values; rv = r.values; n = len(c)
    out = []; nxt = 0
    for i in lab.entries(r, side, thr):
        if i < nxt: continue
        j = i + 1
        while j < n and ((rv[j] > 50) if side == "short" else (rv[j] < 50)): j += 1
        if j >= n: break
        seg_ext = (h[i + 1:j + 1].max() if side == "short" else l[i + 1:j + 1].min()) if j > i else c[i]
        k = int(np.argmax(h[i + 1:j + 1]) if side == "short" else np.argmin(l[i + 1:j + 1]))
        out.append(dict(t=df.index[i], extra=(seg_ext / c[i] - 1) * (1 if side == "short" else -1),   # 불리한 방향 추가 진행
                        bars_to_extreme=k + 1, bars=j - i, final=(c[j] / c[i] - 1) * (-1 if side == "short" else 1),
                        in_zone=int(((rv[i:j] >= thr) if side == "short" else (rv[i:j] <= thr)).sum())))
        nxt = j
    return pd.DataFrame(out)
epi = {}
for itv, ses in [("60m", "ext"), ("15m", "ext"), ("30m", "ext")]:
    df = lab.load(itv, ses); r = lab.rsi_wilder(df.Close)
    for side, thr in [("short", HI), ("long", LO)]:
        ep = episodes(df, r, side, thr)
        d = dict(n=len(ep), extra_med=float(ep.extra.median()), extra_p75=float(ep.extra.quantile(.75)), extra_p90=float(ep.extra.quantile(.9)), extra_max=float(ep.extra.max()),
                 bars_to_ext_med=float(ep.bars_to_extreme.median()), bars_med=float(ep.bars.median()),
                 final_win=float((ep.final > 0).mean()), final_mean=float(ep.final.mean()), final_med=float(ep.final.median()), final_worst=float(ep.final.min()),
                 share_extra_ge3=float((ep.extra >= 0.03).mean()), share_extra_ge5=float((ep.extra >= 0.05).mean()), share_extra_ge10=float((ep.extra >= 0.10).mean()),
                 zone_bars_med=float(ep.in_zone.median()), zone_bars_max=int(ep.in_zone.max()))
        epi[f"{itv}_{ses}_{side}"] = d; print(itv, ses, side, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in d.items()})
        if itv == "60m":
            ep.assign(t=ep.t.astype(str)).to_csv(lab.OUTDIR / f"episodes_60m_{side}.csv", index=False)
OUT["episodes"] = epi

# ───────────────────────── 4. 청산 규칙별 백테스트 ─────────────────────────
print("=" * 30, "4. 청산 규칙별 (왕복 비용 0.25% 차감)")
bt = []
for itv, ses in [("60m", "ext"), ("60m", "rth"), ("30m", "ext"), ("15m", "ext"), ("15m", "rth")]:
    df = lab.load(itv, ses); r = lab.rsi_wilder(df.Close)
    print(f"--- {itv} {ses}")
    for key, (name, kw) in RULES.items():
        for side, thr in [("short", HI), ("long", LO)]:
            t = run(df, r, side, thr, kw); s = lab.stats(t); g = lab.stats(t, "gross")
            bt.append(dict(itv=itv, ses=ses, rule=key, name=name, side=side, thr=thr, gross_exp=g.get("exp"), **clean(s)))
            print(f"  {key:12s} {side:5s}", lab.fmt(s))
            if itv == "60m" and ses == "ext":
                t.assign(sig_time=t.sig_time.astype(str), entry_time=t.entry_time.astype(str), exit_time=t.exit_time.astype(str)).to_csv(lab.OUTDIR / f"trades_60m_ext_{key}_{side}.csv", index=False)
OUT["backtest"] = bt

# ───────────────────────── 5. 진입 방식·기준값 변형 (60분봉) ─────────────────────────
print("=" * 30, "5. 진입 변형 (60m ext): 첫 진입 / 꺾임 확인 / 더 깊은 기준")
var = []
df = lab.load("60m", "ext"); r = lab.rsi_wilder(df.Close)
for mode in ["cross", "zone_exit"]:
    for side, thr in [("short", 75), ("short", 80), ("short", 85), ("long", 30), ("long", 25), ("long", 20), ("long", 15)]:
        for key in ["A_rsi50", "D_tp3_sl3", "F_tp5_sl5", "H_8bars"]:
            t = run(df, r, side, thr, RULES[key][1], mode=mode); s = lab.stats(t)
            var.append(dict(mode=mode, side=side, thr=thr, rule=key, **clean(s)))
v = pd.DataFrame(var)
print(v.assign(win=(v.win * 100).round(1), exp=(v.exp * 100).round(3), total=(v.total * 100).round(1), mdd=(v.mdd * 100).round(1))[["mode", "side", "thr", "rule", "n", "win", "exp", "total", "mdd"]].to_string(index=False))
OUT["variants"] = var

# ───────────────────────── 6. 국면별 (전일 일봉 종가 vs 20일선) ─────────────────────────
print("=" * 30, "6. 국면별 (60m ext)")
up = lab.daily_regime(20)
reg = []
for key in ["A_rsi50", "D_tp3_sl3", "F_tp5_sl5", "H_8bars"]:
    for side, thr in [("short", HI), ("long", LO)]:
        t = run(df, r, side, thr, RULES[key][1])
        d = pd.to_datetime([x.date() for x in t.entry_time])
        t["up"] = up.reindex(d).values
        for lab_, m in [("상승 추세(종가>20일선)", t.up == True), ("하락 추세(종가<20일선)", t.up == False)]:
            s = lab.stats(t[m]) if m.sum() else dict(n=0)
            reg.append(dict(rule=key, side=side, regime=lab_, **clean(s)))
            print(f"  {key:12s} {side:5s} {lab_:22s}", lab.fmt(s))
OUT["regime"] = reg

# ───────────────────────── 7. 연도별 ─────────────────────────
print("=" * 30, "7. 반기별 (60m ext)")
yr = []
for key in ["A_rsi50", "D_tp3_sl3", "H_8bars"]:
    for side, thr in [("short", HI), ("long", LO)]:
        t = run(df, r, side, thr, RULES[key][1])
        t["half"] = [f"{x.year}H{1 if x.month <= 6 else 2}" for x in t.entry_time]
        for hf, g in t.groupby("half"):
            s = lab.stats(g); yr.append(dict(rule=key, side=side, half=hf, **clean(s)))
y = pd.DataFrame(yr)
print(y.assign(win=(y.win * 100).round(0), exp=(y.exp * 100).round(2), total=(y.total * 100).round(1))[["rule", "side", "half", "n", "win", "exp", "total"]].to_string(index=False))
OUT["halfyear"] = yr
# 반기별 단순 보유 수익률
c = df.Close; hb = c.groupby([f"{x.year}H{1 if x.month <= 6 else 2}" for x in c.index]).agg(["first", "last"])
OUT["halfyear_bh"] = {k: float(v["last"] / v["first"] - 1) for k, v in hb.iterrows()}; print(OUT["halfyear_bh"])

# ───────────────────────── 8. 매개변수 격자 ─────────────────────────
print("=" * 30, "8. 매개변수 격자 (60m ext, 기대값 %)")
grid = []
for n_ in [7, 9, 14, 21]:
    rr = lab.rsi_wilder(df.Close, n_)
    for key in ["A_rsi50", "D_tp3_sl3", "F_tp5_sl5", "H_8bars"]:
        for thr in [70, 75, 80, 85]:
            s = lab.stats(run(df, rr, "short", thr, RULES[key][1])); grid.append(dict(n_rsi=n_, rule=key, side="short", thr=thr, n=s.get("n", 0), exp=s.get("exp"), win=s.get("win"), total=s.get("total")))
        for thr in [15, 20, 25, 30]:
            s = lab.stats(run(df, rr, "long", thr, RULES[key][1])); grid.append(dict(n_rsi=n_, rule=key, side="long", thr=thr, n=s.get("n", 0), exp=s.get("exp"), win=s.get("win"), total=s.get("total")))
g = pd.DataFrame(grid); g = g[g.n >= 10]
for side in ["short", "long"]:
    gs = g[g.side == side]
    print(side, "조합 수", len(gs), "기대값>0:", int((gs.exp > 0).sum()), "누적수익>0:", int((gs.total > 0).sum()), "기대값 중앙 %.3f%%" % (gs.exp.median() * 100), "최고 %.3f%% 최저 %.3f%%" % (gs.exp.max() * 100, gs.exp.min() * 100))
    print((gs.pivot_table(index=["rule", "n_rsi"], columns="thr", values="exp") * 100).round(2).to_string())
OUT["grid"] = [clean(x) for x in grid]

# ───────────────────────── 9. 무작위 진입과 비교 ─────────────────────────
print("=" * 30, "9. 무작위 진입 비교 (60m ext, 같은 청산 규칙·같은 횟수, 2,000회)")
rnd = []
valid = np.arange(20, len(df) - 2)
for key in ["D_tp3_sl3", "F_tp5_sl5", "H_8bars"]:
    for side, thr in [("short", HI), ("long", LO)]:
        t = run(df, r, side, thr, RULES[key][1]); real = t.net.mean(); nn = len(t)
        # 무작위 진입 시점 전체에 대해 한 번씩 거래를 미리 계산해 두고 뽑는다(겹침 허용)
        pool = lab.simulate_each(df, side, valid, **RULES[key][1])
        sims = RNG.choice(pool, (2000, nn), replace=True).mean(axis=1) - lab.COST_RT
        pct = float((sims < real).mean())
        rnd.append(dict(rule=key, side=side, n=nn, real=float(real), rand_mean=float(sims.mean()), rand_p5=float(np.percentile(sims, 5)), rand_p95=float(np.percentile(sims, 95)), pctile=pct))
        print(f"  {key:12s} {side:5s} n={nn:3d} RSI 진입 {real*100:+.3f}%  무작위 평균 {sims.mean()*100:+.3f}% (5~95%: {np.percentile(sims,5)*100:+.2f} ~ {np.percentile(sims,95)*100:+.2f})  백분위 {pct*100:.0f}")
OUT["random"] = rnd

# ───────────────────────── 10. 승률 착시: 익절 폭·손절 유무 ─────────────────────────
print("=" * 30, "10. 승률 착시 (60m ext)")
ill = []
for tp, sl in [(0.01, None), (0.02, None), (0.03, None), (0.05, None), (0.02, 0.10), (0.03, 0.15), (0.03, 0.30)]:
    for side, thr in [("short", HI), ("long", LO)]:
        t = lab.simulate(df, r, side, thr, tp=tp, sl=sl); s = lab.stats(t)
        ill.append(dict(tp=tp, sl=sl, side=side, **clean(s))); print(f"  tp={tp} sl={sl} {side:5s}", lab.fmt(s))
OUT["illusion"] = ill

# ───────────────────────── 11. 갭(체결 미끄러짐) ─────────────────────────
print("=" * 30, "11. 손절이 갭으로 뚫린 비율 (60m ext, D·F 규칙)")
gap = []
for key in ["D_tp3_sl3", "F_tp5_sl5"]:
    for side, thr in [("short", HI), ("long", LO)]:
        t = run(df, r, side, thr, RULES[key][1]); sl = RULES[key][1]["sl"]
        stops = t[t.why.isin(["sl", "sl_gap"])]; gp = t[t.why == "sl_gap"]
        d = dict(rule=key, side=side, stops=len(stops), gap_stops=len(gp), gap_share=float(len(gp) / max(len(stops), 1)), avg_gap_loss=float(gp.gross.mean()) if len(gp) else None, worst_gap_loss=float(gp.gross.min()) if len(gp) else None, planned=-sl)
        gap.append(d); print(" ", d)
OUT["gaps"] = gap

# ───────────────────────── 12. RSI가 과열 구간에 머무는 길이 ─────────────────────────
print("=" * 30, "12. 구간 체류 길이")
stay = {}
for itv, ses in [("60m", "ext"), ("15m", "ext")]:
    d2 = lab.load(itv, ses); r2 = lab.rsi_wilder(d2.Close).values
    for nm, m in [("ge75", r2 >= 75), ("le25", r2 <= 25)]:
        runs, cur = [], 0
        for x in m:
            if x: cur += 1
            elif cur: runs.append(cur); cur = 0
        runs = np.array(runs)
        stay[f"{itv}_{nm}"] = dict(n=int(len(runs)), med=float(np.median(runs)), p90=float(np.percentile(runs, 90)), max=int(runs.max()), share_ge5=float((runs >= 5).mean()))
        print(itv, nm, stay[f"{itv}_{nm}"])
OUT["stay"] = stay


# ───────────────────────── 13. '차트에서 맞아 보이는' 정도 ─────────────────────────
print("=" * 30, "13. 신호 뒤 16봉 안에 유리/불리 방향으로 X% 이상 움직인 적이 있는 비율")
vis = []
for itv, ses in [("60m", "ext"), ("15m", "ext"), ("30m", "ext")]:
    d2 = lab.load(itv, ses); r2 = lab.rsi_wilder(d2.Close); c2, h2, l2 = d2.Close.values, d2.High.values, d2.Low.values; n2 = len(d2)
    for side, thr in [("short", HI), ("long", LO)]:
        idx = lab.entries(r2, side, thr); idx = idx[idx + 16 < n2]
        fav = np.array([(c2[i] - l2[i + 1:i + 17].min()) / c2[i] if side == "short" else (h2[i + 1:i + 17].max() - c2[i]) / c2[i] for i in idx])
        adv = np.array([(h2[i + 1:i + 17].max() - c2[i]) / c2[i] if side == "short" else (c2[i] - l2[i + 1:i + 17].min()) / c2[i] for i in idx])
        row = dict(itv=itv, side=side, n=int(len(idx)))
        for x in (0.01, 0.02, 0.03, 0.05):
            row[f"fav{int(x*100)}"] = float((fav >= x).mean()); row[f"adv{int(x*100)}"] = float((adv >= x).mean())
        row["fav_med"] = float(np.median(fav)); row["adv_med"] = float(np.median(adv))
        vis.append(row); print(" ", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in row.items()})
OUT["visual"] = vis

# ───────────────────────── 14. 보유 기간을 맞춘 무작위 진입(규칙 A·B) ─────────────────────────
print("=" * 30, "14. 같은 보유 길이의 무작위 진입과 비교 (60m ext, 규칙 A·B)")
o_ = df.Open.values; nb = len(df); dm = []
for key in ["A_rsi50", "B_opposite"]:
    for side, thr in [("short", HI), ("long", LO)]:
        t = run(df, r, side, thr, RULES[key][1]); sgn = 1 if side == "long" else -1
        hold = np.maximum(t.bars.values.astype(int), 1); real = t.gross.mean()
        sims = np.empty(3000)
        for k in range(3000):
            st = RNG.integers(20, nb - hold - 1)
            sims[k] = (sgn * (o_[st + hold] / o_[st] - 1)).mean()
        lo_, hi_ = boot_ci(t.gross.values)
        d = dict(rule=key, side=side, n=len(t), real_gross=float(real), ci_lo=lo_, ci_hi=hi_, rand_mean=float(sims.mean()), rand_p5=float(np.percentile(sims, 5)), rand_p95=float(np.percentile(sims, 95)), pctile=float((sims < real).mean()))
        dm.append(d); print(" ", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in d.items()})
OUT["drift_matched"] = dm

# ───────────────────────── 15. 사례: 2026년 10~11월 급락 (15분봉) ─────────────────────────
print("=" * 30, "15. 사례: 2026-10-07 ~ 11-25 급락 구간의 RSI<=25 롱 신호 (15m ext)")
d15 = lab.load("15m", "ext"); r15 = lab.rsi_wilder(d15.Close)
idx = lab.entries(r15, "long", LO); c15, l15, h15 = d15.Close.values, d15.Low.values, d15.High.values
rows = []
for i in idx:
    ts = d15.index[i]
    j = min(i + 26 * 2 + 1, len(d15))    # 대략 이후 2거래일(정규장 기준 52봉)
    rows.append(dict(t=str(ts)[:16], px=float(c15[i]), rsi=float(r15.values[i]), low_next=float(l15[i + 1:j].min()) if j > i + 1 else None,
                     dd=float(l15[i + 1:j].min() / c15[i] - 1) if j > i + 1 else None, up=float(h15[i + 1:j].max() / c15[i] - 1) if j > i + 1 else None,
                     end=float(c15[j - 1] / c15[i] - 1)))
cs = pd.DataFrame(rows); OUT["case_long15"] = rows
print(cs.assign(dd=(cs.dd * 100).round(1), up=(cs.up * 100).round(1), end=(cs.end * 100).round(1), rsi=cs.rsi.round(1)).to_string(index=False))
m = (cs.t >= "2026-10-07") & (cs.t <= "2026-11-26")
print("급락 구간 신호 수", int(m.sum()), " 이후 52봉 안 최저 중앙", round(cs[m].dd.median() * 100, 1), " 52봉 뒤 종가 중앙", round(cs[m].end.median() * 100, 1), " 플러스 마감 비율", round((cs[m].end > 0).mean() * 100, 1))
idx = lab.entries(r15, "short", HI); rows = []
for i in idx:
    j = min(i + 53, len(d15))
    rows.append(dict(t=str(d15.index[i])[:16], px=float(c15[i]), rsi=float(r15.values[i]), up=float(h15[i + 1:j].max() / c15[i] - 1) if j > i + 1 else None,
                     dn=float(l15[i + 1:j].min() / c15[i] - 1) if j > i + 1 else None, end=float(c15[j - 1] / c15[i] - 1)))
cs2 = pd.DataFrame(rows); OUT["case_short15"] = rows
print(cs2.assign(up=(cs2.up * 100).round(1), dn=(cs2.dn * 100).round(1), end=(cs2.end * 100).round(1), rsi=cs2.rsi.round(1)).to_string(index=False))

# ───────────────────────── 16. 데이장(야간) 공백 민감도 ─────────────────────────
print("=" * 30, "16. 데이장 공백 민감도: 20:00~04:00 ET 구간을 무작위 경로로 메운 가상 24시간 차트")
def bridge(dfx, step_min, rng, vol_scale=0.6):
    """평일 밤(일~목 20:00 → 다음 날 04:00 ET) 공백을 무작위 다리 경로로 메운다.
    봉당 변동성은 프리장 봉 변동성의 vol_scale 배. 시작·끝 값은 실제 값과 같다.
    (실제 데이장 시세가 아니라, 빠진 구간이 결론을 바꿀 수 있는지 보는 가상 경로다.)"""
    t = dfx.index.strftime("%H:%M")
    sig = np.log(dfx.Close / dfx.Open)[t < "09:30"].std() * vol_scale
    k = int(8 * 60 / step_min)
    day = dfx.index.tz_localize(None).normalize()
    g = pd.DataFrame(dict(day=day, Open=dfx.Open.values, Close=dfx.Close.values)).groupby("day").agg(o=("Open", "first"), c=("Close", "last"))
    days = g.index; gap = (days[1:] - days[:-1]).days
    wk = days[:-1].weekday
    ok = (gap == 1) | ((wk == 4) & (days[1:].weekday == 0) & (gap == 3))
    c0 = g.c.values[:-1][ok]; o1 = g.o.values[1:][ok]; nxt = days[1:][ok]
    m = len(c0)
    z = rng.normal(0, sig, (m, k)); z = z - z.mean(axis=1, keepdims=True) + (np.log(o1 / c0) / k)[:, None]
    px = c0[:, None] * np.exp(np.cumsum(z, axis=1)); op = np.concatenate([c0[:, None], px[:, :-1]], axis=1)
    offs = pd.to_timedelta(np.arange(k) * step_min, unit="min")
    ts = (np.repeat((nxt - pd.Timedelta(hours=4)).values, k).reshape(m, k) + offs.values[None, :]).ravel()
    idx = pd.DatetimeIndex(ts).tz_localize(dfx.index.tz, nonexistent="shift_forward", ambiguous="NaT")
    add = pd.DataFrame(dict(Open=op.ravel(), High=np.maximum(op, px).ravel(), Low=np.minimum(op, px).ravel(), Close=px.ravel(), Volume=0.0), index=idx)
    out = pd.concat([dfx, add]); out = out[~out.index.isna()]; out = out[~out.index.duplicated()].sort_index()
    return out
sens = []
NSIM = 40
for itv, step in [("60m", 60), ("15m", 15)]:
    base = lab.load(itv, "ext")
    acc = {}
    for sim in range(NSIM):
        b = bridge(base, step, np.random.default_rng(1000 + sim)); rb = lab.rsi_wilder(b.Close)
        if sim == 0:
            print(f"  {itv}: 원래 {len(base)}봉 → 가상 24시간 {len(b)}봉")
        for key in ["A_rsi50", "D_tp3_sl3", "H_8bars"]:
            for side, thr in [("short", HI), ("long", LO)]:
                s = lab.stats(run(b, rb, side, thr, RULES[key][1]))
                acc.setdefault((key, side), []).append((s.get("exp", np.nan), s.get("win", np.nan), s.get("n", 0)))
    for (key, side), v in acc.items():
        v = np.array(v, dtype=float)
        d = dict(itv=itv, rule=key, side=side, n_med=float(np.median(v[:, 2])), exp_med=float(np.nanmedian(v[:, 0])), exp_min=float(np.nanmin(v[:, 0])), exp_max=float(np.nanmax(v[:, 0])),
                 win_med=float(np.nanmedian(v[:, 1])), share_pos=float((v[:, 0] > 0).mean()))
        sens.append(d); print(" ", {k: (round(x, 4) if isinstance(x, float) else x) for k, x in d.items()})
OUT["bridge"] = sens

json.dump(OUT, open(lab.OUTDIR / "results.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print("saved results.json")
