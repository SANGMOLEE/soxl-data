#!/usr/bin/env python3
"""이번 하락의 최종 저점(종가)이 어디쯤일지 과거 다섯 바닥으로 가늠한다. 사용: python3 low_estimate.py 캐시폴더 (improve_study.py 와 같은 캐시)"""
import pathlib
import sys

import numpy as np
import pandas as pd

from improve_study import cycles, load, rsi

D = load(pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "."))
D.pop("hash")
c, rp = D["btc"]
mv, R, S = c / rp, rsi(c), float(c.iloc[-1])
low = float(c["2026-12-05"])
CY = {a: [x for x in cycles(q[0]) if x[1] >= (300 if a == "btc" else 1095) and not (a == "btc" and q[0].index[x[1]].year == 2013)] for a, q in D.items()}
print(f"종가 {S:,.0f}, 이번 최저 종가 {low:,.0f}, 실현가격 {rp.iloc[-1]:,.0f}")

a = []
for pk, lo, q in CY["btc"]:
    i = min((i for i in range(pk, lo + 1) if mv.iloc[i] < 1), key=lambda j: R.iloc[j])
    a.append(low * c.iloc[lo] / c.iloc[i])
    print(f"  {c.index[lo].year}: 격한 투매 {c.index[i]:%F} → 최종 저점 {lo - i}일 뒤 {c.iloc[lo] / c.iloc[i] - 1:+.0%} → 이번 {a[-1]:,.0f} | 저점 MVRV {mv.iloc[lo]:.2f} → 이번 {rp.iloc[-1] * mv.iloc[lo]:,.0f}")
print("잣대1 투매일→최종 저점: 중앙", round(np.median(a)))

ev = []
for k in D:
    x, r = D[k]
    v = x.values
    for pk, lo, q in CY[k]:
        cur = pk
        for i in range(pk + 1, q + 1):
            cur = i if v[i] < v[cur] else cur
            if i - cur == 17 and v[cur] <= .5 * v[pk] and v[cur] < r.iloc[cur]:
                ev.append((k, str(x.index[cur])[:10], i, lo, v[lo] / v[cur], v[i]))
E = pd.DataFrame(ev, columns="a day i lo k px".split())
b = E[E.a == "btc"]
q = lambda s, m: [round(float(z) * m) for z in s.quantile([.75, .5, .25, .1])]
print("잣대2 17일 버틴 저점 10번 → 최종 저점(위 1/4, 가운데, 아래 1/4, 아래 1/10):", q(b.k, low))
o = pd.Series([c.iloc[i:i + 181].min() / c.iloc[i] for i in range(300, len(c) - 180) if mv.iloc[i] < 1 and c.iloc[i] <= .5 * c.iloc[:i + 1].max()])
print(f"잣대3 비슷한 날 {len(o)}일의 180일 안 최저 종가:", q(o, S), {p: f"{(o * S <= p).mean():.0%}" for p in (43000, 40000, 38000, 36000, 34000, 30000)})
print("잣대4 저점 MVRV 최근 세 번(2018·2020·2022):", [round(float(rp.iloc[-1] * mv.iloc[lo])) for _, lo, _ in CY["btc"][2:]])

print("\n나눠 사기 '지금 1/3, 40,000 1/3, 36,000 1/3' - 최종 저점이 어디냐에 따라")
for z in (43018, 40000, 38000, 36000, 34000, 31300, 29000):
    f = [p for p in (S, 40000, 36000) if p == S or p >= z]
    m = len(f) / sum(1 / p for p in f)
    print(f"  저점 {z:,}: {len(f)}/3 매수, 평균 {m:,.0f} = 저점 +{m / z - 1:.0%}")
print("같은 비율(지금, -12%, -21%)을 과거 '17일 버틴 저점' 날에 썼다면")
for g, z in (("BTC", b), ("알트", E[E.a != "btc"])):
    t = []
    for _, e in z.iterrows():
        x = D[e.a][0].values
        end = max(e.lo, e.i)
        f = [e.px] + [e.px * m for m in (40000 / S, 36000 / S) if x[e.i:end + 1].min() <= e.px * m]
        t.append((e.day, len(f), len(f) / sum(1 / p for p in f) / x[e.lo] - 1))
    t = pd.DataFrame(t, columns="day n over".split())
    print(f"  {g}: 평균 매수가 저점 대비 중앙 +{t.over.median():.0%}, 저점 +15% 이내 {(t.over <= .15).mean():.0%}", t.round(2).values.tolist() if g == "BTC" else "")

print("\n저점 부근 알림: 실현가격 아래 새 최저 종가이면서 (조용형) RSI가 투매 때 최저보다 10 이상 높거나 (붕괴형) 3일 -30%")
def alarm(x, r, pk, end):
    v, m, Rr = x.values, (x / r).values, rsi(x).values
    out, lo, rm = [], v[pk], 99
    for i in range(pk + 1, end + 1):
        if m[i] < 1:
            if v[i] < lo and v[i] <= .5 * v[pk] and (Rr[i] - rm >= 10 or v[i] / v[i - 3] - 1 <= -.3):
                out.append(i)
            rm = min(rm, Rr[i])
        lo = min(lo, v[i])
    return out
al = []
for k in D:
    x, r = D[k]
    for pk, lo, q_ in CY[k]:
        f = [(str(x.index[i])[:10], round(float(x.iloc[lo] / x.iloc[i] - 1), 2)) for i in alarm(x, r, pk, q_)]
        if k == "btc":
            print("  ", x.index[lo].year, f)
        al += [(k == "btc", y) for _, y in f]
al = pd.DataFrame(al, columns="btc fd".split())
for g, z in al.groupby("btc"):
    print("  BTC" if g else "  알트", len(z), "번, 이후 추가 하락 10% 이내", f"{(z.fd > -.1).mean():.0%}", "15% 이내", f"{(z.fd > -.155).mean():.0%}")
pk = int(np.argmax(c.values))
print("  이번:", [str(c.index[i])[:10] for i in alarm(c, rp, pk, len(c) - 1)] or "아직 없음", "| 12-05 3일 등락", f"{c['2026-12-05'] / c['2026-12-02'] - 1:.1%}", "투매 RSI 최저", round(float(R['2026-12-04':].min()), 1))
for p in (42900, 41000, 39000):
    x = pd.concat([c, pd.Series([(S + p) / 2, p], pd.date_range(c.index[-1] + pd.Timedelta(days=1), periods=2))])
    print(f"  이틀 뒤 {p:,} 마감이면 RSI {rsi(x).iloc[-1]:.0f}")
