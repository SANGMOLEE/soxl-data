#!/usr/bin/env python3
"""BBS v1.0 의 한계를 재고 개선판(v2core.py)을 검증한다. 보고서: 저점스코어_개선연구_2026-12-23.md

사용: python3 improve_study.py [캐시폴더]      자료: 차트 HTML 의 BTC 일봉 + Coin Metrics 커뮤니티 API(가격·MVRV, 37개 코인)
사이클 저점 = 고점에서 60% 이상 빠진 뒤의 최저 종가로, 그 뒤 2배로 오른 것만 센다.
"""
import concurrent.futures as cf
import json
import pathlib
import sys
import urllib.request
import warnings

import numpy as np
import pandas as pd

from build import bbs
from v2core import judge, pct_all, signals, turn_score, value_parts, value_score
from zone_analysis import prices

warnings.filterwarnings("ignore")
ALTS = ("ltc xrp doge dash eth etc bch ada xlm zec bnb link trx eos bsv dot uni sol avax matic algo xtz neo xem vtc dgb dcr "
        "aave crv mkr comp snx bat zrx omg icp near").split()
API = "https://community-api.coinmetrics.io/v4/"


def get(u):
    return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60))


def cm(asset, metrics):
    u, rows = (f"{API}timeseries/asset-metrics?assets={asset}&metrics={','.join(metrics)}&frequency=1d&page_size=10000"
               "&start_time=2010-07-18"), []
    while u:
        r = get(u)
        rows += r["data"]
        u = r.get("next_page_url")
    d = pd.DataFrame(rows).set_index("time")
    d.index = pd.to_datetime(d.index.str[:10])
    return d.reindex(columns=metrics).apply(pd.to_numeric)


def load(cache):
    f = cache / "coins.pkl"
    if f.exists():
        return pd.read_pickle(f)
    cat = get(f"{API}catalog-v2/asset-metrics?assets={','.join(ALTS)}&page_size=100")["data"]
    has = {x["asset"]: {m["metric"] for m in x["metrics"]} for x in cat}
    jobs = {a: [m for m in ("PriceUSD", "CapMVRVCur") if m in has[a]] for a in has if "PriceUSD" in has[a]}
    jobs["btc"] = ["PriceUSD", "CapMVRVCur", "HashRate"]
    with cf.ThreadPoolExecutor(5) as ex:
        raw = dict(zip(jobs, ex.map(lambda a: cm(a, jobs[a]), jobs)))
    out = {}
    for a, d in raw.items():
        p = d.PriceUSD.dropna()
        p = p.reindex(pd.date_range(p.index[0], p.index[-1])).ffill()
        med = p.rolling(5, center=True, min_periods=1).median()          # 하루짜리 자료 오류 제거
        p = p.where((p < 4 * med) & (p > med / 4)).ffill()
        rp = (p / d.CapMVRVCur.reindex(p.index)).ffill() if "CapMVRVCur" in d else pd.Series(np.nan, p.index)
        out[a] = (p, rp)
    c = prices()
    out["btc"] = (c, out["btc"][1].reindex(c.index).ffill())
    out["hash"] = raw["btc"].HashRate.reindex(c.index).ffill()
    pd.to_pickle(out, f)
    return out


def cycles(c, dd=.6, up=2.0):
    """[(고점, 저점, 2배 확정)] 위치"""
    v, out, pk, lo, down = c.values, [], 0, 0, False
    for i in range(1, len(v)):
        if not down:
            pk = i if v[i] > v[pk] else pk
            if v[i] <= v[pk] * (1 - dd):
                down, lo = True, i
        else:
            lo = i if v[i] < v[lo] else lo
            if v[i] >= up * v[lo]:
                out.append((pk, lo, i))
                down, pk = False, lo + int(np.argmax(v[lo:i + 1]))
    return out


def auc(s, y):
    """y 인 날의 점수가 더 높을 확률(0.5 = 동전 던지기)"""
    ok = ~np.isnan(s)
    s, y = s[ok], y[ok].astype(bool)
    n1, n0 = y.sum(), (~y).sum()
    return np.nan if n1 < 10 or n0 < 10 else (pd.Series(s).rank().values[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def rsi(c, n=14):
    d = c.diff()
    e = lambda x: x.ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + e(d.clip(lower=0)) / e(-d.clip(upper=0)))


def head(t):
    print(f"\n{'=' * 6} {t}")


def main():
    cache = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    D = load(cache)
    hr = D.pop("hash")
    B = {a: bbs(c).b for a, (c, r) in D.items()}
    V = {a: value_score(c, r).v for a, (c, r) in D.items()}
    T = {a: turn_score(c) for a, (c, r) in D.items()}
    CY = {a: [x for x in cycles(c) if x[1] >= (300 if a == "btc" else 1095) and not (a == "btc" and c.index[x[1]].year == 2013)]
          for a, (c, r) in D.items()}
    c, rp = D["btc"]
    mv, day = c / rp, lambda i: str(c.index[i])[:10]
    alts = [a for a in D if a != "btc"]
    print("BTC 사이클 저점:", [(day(l), round(float(c.iloc[l]), 1)) for _, l, _ in CY["btc"]], "| 알트 저점", sum(len(CY[a]) for a in alts), "건")

    head("1. 싼 날을 가리는 힘 - 고점 대비 -50% 이하 구간에서 '최종 저점 +20% 이내'인 날을 고르는 정확도(1.00 만점, 0.50 동전)")
    P = {a: {k: pct_all(x) for k, x in value_parts(*D[a]).items()} for a in D}
    r1 = lambda a: np.log(D[a][0] / D[a][0].shift(365))
    S = {"현행 BBS": lambda a: B[a], "365일 수익만(BBS 재료)": r1, "고점 대비만": lambda a: P[a]["dd"], "MVRV만": lambda a: P[a]["mv"],
         "2년평균 대비만": lambda a: P[a]["m2"], "새 값 점수(셋 평균)": lambda a: V[a]}
    for k, f in S.items():
        res = []
        for grp in (["btc"], alts):
            each, s_, y_ = [], [], []
            for a in grp:
                x, s, i = D[a][0], f(a).values, np.arange(len(D[a][0]))
                for pk, lo, q in CY[a]:
                    if lo < 1095:
                        continue
                    w = (i >= pk) & (i <= q) & (x.values <= .5 * x.iloc[pk])
                    y = x.values[w] <= 1.2 * x.iloc[lo]
                    each.append(auc(-s[w], y)); s_.append(s[w]); y_.append(y)
            res += [np.nanmedian(each), auc(-np.concatenate(s_), np.concatenate(y_))]
        print(f"  {k:<16} BTC 사이클 안 {res[0]:.2f} / 사이클끼리 한 줄로 {res[1]:.2f} | 알트 {res[2]:.2f} / {res[3]:.2f}")
    print("  저점일 점수(BBS, 새 값 점수):", {day(l): (round(float(B['btc'].iloc[l]), 1), round(float(V['btc'].iloc[l]), 1)) for _, l, _ in CY["btc"]},
          "| 2026-12-05:", round(float(B["btc"]["2026-12-05"]), 1), round(float(V["btc"]["2026-12-05"]), 1))

    head("2. 기준선에 처음 닿은 날 샀다면 - 저점까지 추가 하락 / 일수")
    for nm, s, th in (("BBS<5", B["btc"], 5), ("BBS<15", B["btc"], 15), ("MVRV<1", mv, 1), *((f"새 값 점수<{t}", V["btc"], t) for t in (6, 8, 10, 15))):
        o = []
        for pk, lo, q in CY["btc"]:
            h = np.where(s.values[pk:q + 1] < th)[0]
            o.append(f"{c.index[lo].year}: " + ("안 닿음" if not len(h) else f"{min(c.iloc[lo] / c.iloc[pk + h[0]] - 1, 0):.0%}/{lo - pk - h[0]}일"))
        print(f"  {nm:<10}", "  ".join(o))

    head("3. 가격별 점수(오늘 종가가 그 값이라면) 와 45,300 횡보 시 점수")
    for p in (50000, 45300, 43000, 40000, 38000, 35000, 30000):
        x = c.copy(); x.iloc[-1] = p
        print(f"  {p:,}: BBS {bbs(x).b.iloc[-1]:.1f} | 새 값 점수 {value_score(x, rp).v.iloc[-1]:.1f} | MVRV {p / rp.iloc[-1]:.2f}")
    fut = pd.date_range(c.index[-1] + pd.Timedelta(days=1), periods=75)
    x, y = pd.concat([c, pd.Series(45300., fut)]), pd.concat([rp, pd.Series(float(rp.iloc[-1]), fut)])
    bx, vx = bbs(x).b, value_score(x, y).v
    print("  횡보:", {str(t)[:10]: (round(float(bx[t]), 1), round(float(vx[t]), 1)) for t in fut[::15]})

    head("4. 저점 그날을 알아볼 수 있나 - MVRV<1 에서 최저 종가를 새로 쓴 날")
    rows = []
    for a in D:
        x, r = D[a]
        R, m = rsi(x), x / r
        rmin = R.rolling(60).min()
        for pk, lo, q in CY[a]:
            low = x.iloc[pk]
            for i in range(pk + 1, lo + 1):
                if x.iloc[i] < low:
                    low = x.iloc[i]
                    if low <= .5 * x.iloc[pk] and m.iloc[i] < 1:
                        rows.append((a == "btc", i == lo, x.iloc[lo] / low - 1, R.iloc[i], R.iloc[i] - rmin.iloc[i], a + str(lo)))
    E = pd.DataFrame(rows, columns="btc final fd rsi div ev".split())
    for nm, q in (("모두", E), ("RSI<20 투매", E[E.rsi < 20]), ("RSI가 60일 최저보다 10+ 높음", E[E["div"] >= 10])):
        for g, z in ((True, "BTC"), (False, "알트")):
            e = q[q.btc == g]
            print(f"  {nm:<20} {z} {len(e)}일 중 최종 저점 {e.final.mean():.0%}, 이후 추가 하락 중앙 {e.fd.median():.0%}")
    R = rsi(c)
    for pk, lo, q in CY["btc"]:
        w = [i for i in range(pk, lo + 1) if mv.iloc[i] < 1]
        i = min(w, key=lambda j: R.iloc[j])
        print(f"  {c.index[lo].year}: 실현가격 아래 RSI 최저 {day(i)} (RSI {R.iloc[i]:.0f}, {c.iloc[i]:,.0f}) → 최종 저점 {day(lo)} (RSI {R.iloc[lo]:.0f}) {c.iloc[lo] / c.iloc[i] - 1:.0%}, {lo - i}일 뒤")

    head("5. 지금처럼 17일 버틴 저점(MVRV<1)이 최종 저점이었던 비율")
    rows = []
    for a in D:
        x, r = D[a]
        for pk, lo, q in CY[a]:
            cur = pk
            for i in range(pk + 1, q + 1):
                cur = i if x.iloc[i] < x.iloc[cur] else cur
                if i - cur == 17 and x.iloc[cur] <= .5 * x.iloc[pk] and x.iloc[cur] < r.iloc[cur]:
                    rows.append((a == "btc", str(x.index[cur])[:10], x.iloc[i] / x.iloc[cur] - 1, cur == lo))
    E = pd.DataFrame(rows, columns="btc day up final".split())
    print("  BTC", [(d, f"{u:+.0%}", bool(f)) for _, d, u, f in E[E.btc].values])
    for g, z in ((True, "BTC"), (False, "알트")):
        e = E[E.btc == g]
        print(f"  {z}: 전체 {e.final.sum()}/{len(e)} = {e.final.mean():.0%} | 17일째 반등 10% 미만 {e[e.up < .1].final.sum()}/{(e.up < .1).sum()} = {e[e.up < .1].final.mean():.0%}")

    head("6. 돌아섬 신호 - MVRV<1 에서 90일 최저 뒤 N일 최고 종가. O=저점의 2배 먼저, X=저점 먼저 깨짐")
    for n in (20, 30, 50, 60, 65, 70, 75, 90):
        s = signals(c, rp, n)
        g = [x for a in alts for x in judge(D[a][0], [q for q in signals(*D[a], n) if q[0] >= 730]) if x is not None]
        j = judge(c, s)
        print(f"  {n}일: BTC {sum(x is True for x in j)}/{sum(x is not None for x in j)} 알트 {np.mean(g):.0%}({len(g)}) |",
              " ".join(f"{day(i)[2:]}{'O' if k else 'X' if k is False else '?'}(+{c.iloc[i] / c.iloc[l] - 1:.0%},{i - l}일)" for (i, l), k in zip(s, j)))
    after = lambda i, k: "-" if i + k >= len(c) else f"{c.iloc[i + k] / c.iloc[i] - 1:+.0%}"
    for i, l in signals(c, rp, 70):
        w = c.iloc[i:i + 366]
        print(f"    확인 {day(i)} {c.iloc[i]:,.0f} 뒤 30일 {after(i, 30)} 90일 {after(i, 90)} 180일 {after(i, 180)} 365일 {after(i, 365)} | 1년 안 최저 {w.min() / c.iloc[i] - 1:+.0%}, +30% 도달 {int(np.argmax(w.values >= 1.3 * c.iloc[i]))}일")
    print("  구역 조건을 바꾸면(70일 최고):", {z: (lambda j: f"{sum(x is True for x in j)}/{sum(x is not None for x in j)}")(judge(c, signals(c, rp, 70, zone=z))) for z in (.85, .9, .95, 1, 1.05, 1.1, 1.15, 1.2, 9)})
    # 유명 신호를 같은 구역·같은 판정으로
    zone = (mv < 1).rolling(90, min_periods=1).max().astype(bool)
    arm = ((mv < 1) & (c <= c.rolling(90).min())).values
    for nm, f in (("해시리본", hr.rolling(30).mean() > hr.rolling(60).mean()), ("50일선 위", c > c.rolling(50).mean()), ("100일선 위", c > c.rolling(100).mean()),
                  ("200일선 위", c > c.rolling(200).mean()), ("MVRV>1 회복", mv > 1), ("실현가격 30일 상승", rp > rp.shift(30))):
        out, low = [], None
        for i in range(len(c)):
            if arm[i] and (low is None or c.iloc[i] < c.iloc[low]):
                low = i
            elif low is not None and f.iloc[i]:
                out.append((i, low)); low = None
        j = [x for x in judge(c, out) if x is not None]
        pr = [c.iloc[i] / c.iloc[l] - 1 for (i, l), k in zip(out, judge(c, out)) if k]
        print(f"  {nm}: BTC {sum(j)}/{len(j)}, 맞은 신호의 매수가 = 저점 +{np.median(pr):.0%}(중앙)")

    head("7. 전환 점수 - 최근 90일 안에 MVRV<1 이던 날, 점수대별로 '이미 최종 저점을 지난 날'의 비율")
    for grp, z in ((["btc"], "BTC"), (alts, "알트")):
        s_, y_ = [], []
        for a in grp:
            x, r = D[a]
            near = (x / r < 1).rolling(90, min_periods=1).max().fillna(0).astype(bool).values
            i = np.arange(len(x)); run = x.values
            for pk, lo, q in CY[a]:
                w = (i > pk) & (i < q) & near & (np.minimum.accumulate(np.where(i >= pk, run, np.inf)) <= .5 * run[pk])
                s_.append(T[a].values[w]); y_.append(i[w] > lo)
        s, y = np.concatenate(s_), np.concatenate(y_)
        k = np.digitize(s, [10, 25, 40, 60, 80])
        print(f"  {z}: 전체 {y.mean():.0%}, 정확도 {auc(s, y):.2f} |", {n: f"{y[k == j].mean():.0%}({(k == j).sum()}일)" for j, n in enumerate(("10미만", "10~25", "25~40", "40~60", "60~80", "80이상"))})

    head("8. 사는 방법 비교 - 평균 매수가(최종 저점 대비) / 산 뒤 최악의 평가손(전체 자금 대비)")
    def plan(a, pk, lo, q):
        x, r = D[a]
        v, m, b = x.values, (x / r).values, B[a].values
        first = lambda f: next((i for i in range(pk + 1, q + 1) if f(i)), None)
        ma100 = (x > x.rolling(100).mean()).values
        conf = next((i for i, l in SIG[a] if pk < i <= q), None)
        lump = lambda i: [] if i is None else [(i, 1.)]
        lad = [(first(lambda i: m[i] <= t), 1 / 3) for t in (.9, .8, .7)]
        lad = [(i, w) for i, w in lad if i is not None and (conf is None or i < conf)]
        d5 = [i for i in range(pk + 1, q + 1) if b[i] < 5]
        mix = [(i, w / 2) for i, w in lad]
        return {"BBS 5 첫 진입에 전액": lump(first(lambda i: b[i] < 5)), "BBS 5 미만인 날마다 똑같이": [(i, 1 / len(d5)) for i in d5],
                "현행 확인 신호에 전액": lump(first(lambda i: b[i] < 15 and ma100[i])), "사다리만(MVRV .9/.8/.7)": lad, "새 확인 신호에 전액": lump(conf),
                "사다리 절반 + 확인 절반": mix + ([(conf, 1 - sum(w for _, w in mix))] if conf else [])}
    SIG = {a: signals(*D[a], 70) for a in D}
    rows = []
    for a in D:
        v = D[a][0].values
        for pk, lo, q in CY[a]:
            for k, o in plan(a, pk, lo, q).items():
                o = sorted(o)
                if not o:
                    rows.append((a, D[a][0].index[lo].year, k, np.nan, np.nan, 0)); continue
                w = sum(z for _, z in o)
                cash = np.zeros(q + 1); coin = np.zeros(q + 1)
                for i, z in o:
                    cash[i:] += z; coin[i:] += z / v[i]
                rows.append((a, D[a][0].index[lo].year, k, w / coin[-1] / v[lo] - 1, min(0, (coin * v[:q + 1] - cash).min()), w))
    E = pd.DataFrame(rows, columns="a yr k avg worst inv".split())
    for nm, g in E.groupby("k", sort=False):
        b, t = g[g.a == "btc"], g[g.a != "btc"]
        print(f"  {nm:<18}", "  ".join(f"{y:.0f}: " + ("기회 없음" if not n else f"+{p:.0%}/{w:.0%}(투입 {n:.0%})") for y, p, w, n in b[["yr", "avg", "worst", "inv"]].values.tolist()),
              f"| 알트 중앙 +{t.avg.median():.0%}/{t.worst.median():.0%}, 기회 있던 비율 {(t.inv > 0).mean():.0%}")

    head("9. 지금")
    print(f"  {day(-1)} 종가 {c.iloc[-1]:,.0f} | BBS {B['btc'].iloc[-1]:.1f} | 값 {V['btc'].iloc[-1]:.1f} | 전환 {T['btc'].iloc[-1]:.1f} | 실현가격 {rp.iloc[-1]:,.0f} MVRV {mv.iloc[-1]:.2f}")
    print("  사다리 가격(실현가격 × 0.9/0.8/0.7):", [round(float(rp.iloc[-1] * k)) for k in (.9, .8, .7)])
    for n in (30, 70):
        x = {t: c[c.index > t - pd.Timedelta(days=n)] for t in fut}
        print(f"  {n}일 최고 기준선(그 사이 새 고점이 없다면):", {str(t)[5:10]: round(float(z.max())) for t, z in x.items() if len(z) and t.day in (1, 2, 3, 4, 8, 10, 11, 12, 13, 17, 18, 25)})


if __name__ == "__main__":
    main()
