# -*- coding: utf-8 -*-
"""보고 페이지 생성: results.json·results_extra.json·분봉 자료 → page_template.html 의 자료 자리에 끼워 넣는다.
실행: python scripts/rsi_intraday_20261203/make_page.py
"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab

R = json.load(open(lab.OUTDIR / "results.json", encoding="utf-8"))
X = json.load(open(lab.OUTDIR / "results_extra.json", encoding="utf-8"))
P = {}
r4 = lambda v: None if v is None else round(float(v), 4)

# 사례 창 (15분봉)
d15 = lab.load("15m", "ext"); rsi15 = lab.rsi_wilder(d15.Close)
def window(a, b, side, thr):
    m = (d15.index >= a) & (d15.index <= b)
    sub = d15[m]; rr = rsi15[m]
    sig = lab.entries(rsi15, side, thr); pos = np.flatnonzero(m)
    inwin = [int(i - pos[0]) for i in sig if pos[0] <= i <= pos[-1]]
    return dict(t=[x.strftime("%m-%d %H:%M") for x in sub.index], c=[round(float(v), 2) for v in sub.Close], r=[round(float(v), 1) for v in rr], sig=inwin, thr=thr, side=side)
P["ex_short"] = window("2026-09-15 04:00", "2026-09-22 20:00", "short", 75)
P["ex_long"] = window("2026-10-28 04:00", "2026-11-06 20:00", "long", 25)

# RSI 구간별 이후 8봉
P["buckets"] = [dict(lo=b["lo"], hi=b["hi"], n=b["n"], mean=r4(b["mean"] * 100), up=r4(b["up"] * 100), ci=r4(b["ci"] * 100)) for b in X["bucket_60m_h8"]]
P["corr60"] = X["corr_60m_h8"]

# 승률-기대값 산점도
pts = []
for b in R["backtest"]:
    if b["itv"] == "60m" and b["ses"] == "ext":
        pts.append(dict(side=b["side"], label=b["name"], win=r4(b["win"] * 100), exp=r4(b["exp"] * 100), n=b["n"], ruin=bool(b.get("ruin"))))
for b in R["illusion"]:
    if (b["tp"], b["sl"]) == (0.03, None): continue
    lab_ = f"+{int(b['tp']*100)}% 익절 / " + ("손절 없음" if b["sl"] is None else f"−{int(b['sl']*100)}% 손절")
    pts.append(dict(side=b["side"], label=lab_, win=r4(b["win"] * 100), exp=r4(b["exp"] * 100), n=b["n"], ruin=bool(b.get("ruin"))))
P["scatter"] = pts

# 신호 뒤 추가 진행폭 분포
edges = [0, 2, 4, 6, 8, 10, 15, 20, 100]
def hist(side):
    e = pd.read_csv(lab.OUTDIR / f"episodes_60m_{side}.csv")["extra"].values * 100
    h = np.histogram(e, bins=edges)[0]
    return dict(n=int(len(e)), bins=[dict(lo=a, hi=b, cnt=int(c), share=round(float(c) / len(e) * 100, 1)) for a, b, c in zip(edges[:-1], edges[1:], h)], med=round(float(np.median(e)), 1))
P["hist_short"], P["hist_long"] = hist("short"), hist("long")

# 매개변수 격자
rule_nm = {"A_rsi50": "RSI 50 복귀 청산", "D_tp3_sl3": "±3% 익절·손절", "F_tp5_sl5": "±5% 익절·손절", "H_8bars": "8봉 뒤 청산"}
P["grid"] = [dict(side=g["side"], exp=r4(g["exp"] * 100), n=g["n"], label=f"RSI({g['n_rsi']}) 기준 {g['thr']} · {rule_nm[g['rule']]}") for g in R["grid"] if g["n"] >= 10 and g["exp"] is not None]

# 자산 곡선 (거래 단위 복리)
def equity(rule, side):
    t = pd.read_csv(lab.OUTDIR / f"trades_60m_ext_{rule}_{side}.csv")
    eq = np.cumprod(1 + t["net"].values)
    return dict(t=[s[:10] for s in t["exit_time"]], v=[round(float(x - 1) * 100, 1) for x in eq])
P["equity"] = {f"{r}_{s}": equity(r, s) for r in ["A_rsi50", "D_tp3_sl3"] for s in ["short", "long"]}

# 표
def rows(itv, ses):
    out = []
    for b in R["backtest"]:
        if b["itv"] == itv and b["ses"] == ses:
            out.append(dict(rule=b["rule"][0], name=b["name"], side=b["side"], n=b["n"], win=r4(b["win"] * 100), exp=r4(b["exp"] * 100),
                            total=r4(b["total"] * 100), mdd=r4(b["mdd"] * 100), worst_mae=r4(b["worst_mae"] * 100), ruin=bool(b.get("ruin")), max_bars=b["max_bars"]))
    return out
P["bt60"], P["bt15"], P["bt30"] = rows("60m", "ext"), rows("15m", "ext"), rows("30m", "ext")
P["regime"] = [dict(rule=rule_nm[x["rule"]], side=x["side"], regime=x["regime"], n=x["n"], win=r4(x["win"] * 100), exp=r4(x["exp"] * 100)) for x in R["regime"]]
P["visual"] = [dict(itv=v["itv"], side=v["side"], n=v["n"], fav2=r4(v["fav2"] * 100), adv2=r4(v["adv2"] * 100), fav3=r4(v["fav3"] * 100), adv3=r4(v["adv3"] * 100)) for v in R["visual"]]

ev = {(e["side"], e["h"]): e for e in R["event"] if e["itv"] == "60m" and e["ses"] == "ext" and e["thr"] in (75, 25)}
P["event"] = [dict(h=h, sw=r4(ev[("short", h)]["win"] * 100), sm=r4(ev[("short", h)]["mean"] * 100), lw=r4(ev[("long", h)]["win"] * 100), lm=r4(ev[("long", h)]["mean"] * 100)) for h in (1, 4, 8, 16, 32)]

tpl = open(lab.HERE / "page_template.html", encoding="utf-8").read()
out = tpl.replace("/*__PAYLOAD__*/null", json.dumps(P, ensure_ascii=False, separators=(",", ":")))
dst = lab.REPO / "ledger" / "reports" / "SOXL_RSI_intraday_study_2026-12-03.html"
dst.write_text(out, encoding="utf-8")
print("payload bytes", len(json.dumps(P, ensure_ascii=False)), "page bytes", len(out.encode("utf-8")), "->", dst)
