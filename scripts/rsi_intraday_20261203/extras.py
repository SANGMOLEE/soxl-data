# -*- coding: utf-8 -*-
"""보조 통계: RSI 구간별 이후 수익률, 꼬리 위험, 비용 영향. results_extra.json 저장."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab
RNG = np.random.default_rng(7)
OUT = {}
# 1) RSI 구간별 이후 8봉 수익률 (모든 봉)
for itv in ["60m", "15m", "30m"]:
    df = lab.load(itv, "ext"); r = lab.rsi_wilder(df.Close); c = df.Close.values; n = len(c)
    for h in (8, 16):
        fwd = np.full(n, np.nan); fwd[:-h] = c[h:] / c[:-h] - 1
        edges = [0, 20, 30, 40, 50, 60, 70, 80, 100]; rows = []
        for a, b in zip(edges[:-1], edges[1:]):
            m = (r.values >= a) & (r.values < b) & ~np.isnan(fwd)
            x = fwd[m]
            if len(x) < 5: rows.append(dict(lo=a, hi=b, n=int(len(x)))); continue
            # 겹치는 표본이라 블록 부트스트랩 대신 넉넉히: 표준오차에 sqrt(h) 보정
            se = x.std(ddof=1) / np.sqrt(len(x)) * np.sqrt(h)
            rows.append(dict(lo=a, hi=b, n=int(len(x)), mean=float(x.mean()), up=float((x > 0).mean()), ci=float(1.96 * se)))
        OUT[f"bucket_{itv}_h{h}"] = rows
        ok = ~np.isnan(fwd) & ~np.isnan(r.values)
        OUT[f"corr_{itv}_h{h}"] = float(np.corrcoef(r.values[ok], fwd[ok])[0, 1])
        print(itv, h, "corr(RSI, 이후수익률)=%.4f" % OUT[f"corr_{itv}_h{h}"])
        print(pd.DataFrame(rows).assign(mean=lambda d: (d["mean"] * 100).round(3), up=lambda d: (d["up"] * 100).round(1), ci=lambda d: (d["ci"] * 100).round(3)).to_string(index=False))
# 2) 꼬리 위험: 일봉 급변일 수
d = pd.read_csv(lab.REPO / "data/prices/SOXL.csv", parse_dates=["date"]).set_index("date").loc["2024-01-08":]
ret = d["close"].pct_change().dropna()
OUT["tail"] = dict(days=int(len(ret)), ge10=int((ret.abs() >= 0.10).sum()), ge15=int((ret.abs() >= 0.15).sum()), ge20=int((ret.abs() >= 0.20).sum()),
                   worst=float(ret.min()), worst_day=str(ret.idxmin().date()), best=float(ret.max()), best_day=str(ret.idxmax().date()), daily_sd=float(ret.std()))
print(OUT["tail"])
# 3) 60분봉 한 봉 변동 크기
df = lab.load("60m", "ext"); br = df.Close.pct_change().dropna()
OUT["bar60"] = dict(sd=float(br.std()), p99=float(br.abs().quantile(.99)), max=float(br.abs().max()))
print(OUT["bar60"])
# 4) 자기상관(평균 회귀가 있는가): 지난 14봉 수익률 vs 이후 8봉 수익률
for itv in ["60m", "15m"]:
    df = lab.load(itv, "ext"); c = df.Close.values
    past = c[14:-8] / c[:-22] - 1; fut = c[22:] / c[14:-8] - 1
    OUT[f"ac_{itv}"] = float(np.corrcoef(past, fut)[0, 1]); print(itv, "corr(지난14봉, 이후8봉)=%.4f" % OUT[f"ac_{itv}"])
json.dump(OUT, open(lab.OUTDIR / "results_extra.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
