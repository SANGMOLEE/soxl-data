# -*- coding: utf-8 -*-
"""비트코인 42,000달러가 사이클 저점이라고 놓고, 다음 사이클 고점까지 비트코인 · 솔라나 · SOLT 를 잰다.

  1) 비트코인: 과거 사이클의 저점→고점 배수 · 걸린 날 · 고점→고점 배수 · 실현가격 성장 → 다음 고점 세 가지 계산
  2) 알트: 지난 두 사이클에서 큰 알트들이 비트코인 저점일부터 얼마나 올랐나, 고점은 언제였나 · 솔라나÷비트코인 비율
  3) SOLT: 2배 상품을 지난 사이클에 대입 (실제 SOLT 로 검증) · 보유 기간별 깎임
  4) 시점별 표: 비트코인 → 솔라나 → SOLT
쓰는 법: python3 cycle_top.py
"""
import os
import numpy as np, pandas as pd
import fetch_alts as fa

S = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(S, "data"); O = os.path.join(S, "output")
LOW, LOW_D, SOL_LOW, BUY = 42000.0, pd.Timestamp("2026-12-05"), 52.0, 17.0
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)

d = pd.read_csv(os.path.join(D, "daily.csv"), parse_dates=["date"]).set_index("date")
cm = pd.read_csv(os.path.join(D, "cm_daily.csv"), parse_dates=["date"]).set_index("date"); rp = (cm.PriceUSD / cm.CapMVRVCur).dropna(); mv = cm.CapMVRVCur.dropna()
now = pd.Timestamp.now("UTC").tz_localize(None)
BN = float(fa.klines("BTC", "1h", now - pd.Timedelta(hours=5)).close.iloc[-1]); SN = float(fa.klines("SOL", "1h", now - pd.Timedelta(hours=5)).close.iloc[-1])
FAIR = 19.03 * (1 + 2 * (SN / 62.32 - 1)); RP = 52426.0
P(f"지금: 한국 시간 {now + pd.Timedelta(hours=9):%m-%d %H:%M} · 비트코인 {BN:,.0f} · 솔라나 {SN:.2f} · SOLT 환산 {FAIR:.2f}")

# ---------- 1. 비트코인 사이클
P("\n== 1. 비트코인 사이클 (저가 → 고가)")
mx = lambda a, b: (d.loc[a:b].high.idxmax(), float(d.loc[a:b].high.max())); mn = lambda a, b: (d.loc[a:b].low.idxmin(), float(d.loc[a:b].low.min()))
tops = [mx("2013-10-01", "2014-01-31"), mx("2017-10-01", "2018-01-31"), mx("2021-09-01", "2021-12-31"), mx("2023-01-01", "2026-12-04")]
lows = [mn("2011-10-01", "2011-12-31"), mn("2015-01-01", "2015-01-31"), mn("2018-12-01", "2018-12-31"), mn("2022-11-01", "2022-11-30")]
LM, RG, MT, DY = [], [], [], []
for (lt, lp), (tt, tp) in zip(lows, tops):
    LM.append(tp / lp); RG.append(rp[tt] / rp[lt]); MT.append(mv[tt]); DY.append((tt - lt).days)
    P(f"  저점 {lt:%Y-%m-%d} {lp:,.0f} → 고점 {tt:%Y-%m-%d} {tp:,.0f}: {tp / lp:.1f}배 · {(tt - lt).days}일 | 실현가격 {rp[lt]:,.0f} → {rp[tt]:,.0f} ({rp[tt] / rp[lt]:.2f}배) | 고점일 가격÷실현가격 {mv[tt]:.2f}")
TT = [tops[i][1] / tops[i - 1][1] for i in range(1, 4)]
P("  고점 → 고점: " + " · ".join(f"{x:.2f}배" for x in TT) + " | " + " · ".join(f"{(tops[i][0] - tops[i - 1][0]).days}일" for i in range(1, 4)))
P("  고점 → 다음 저점: " + " · ".join(f"{lows[i + 1][1] / tops[i][1] - 1:+.0%} ({(lows[i + 1][0] - tops[i][0]).days}일)" for i in range(3)) + f" | 이번 {LOW / tops[3][1] - 1:+.0%} ({(LOW_D - tops[3][0]).days}일)")
P("  저점 뒤 종가 배수: " + " | ".join(f"{lt:%Y}: " + " · ".join(f"{n // 365}년 {d.close[:lt + pd.Timedelta(days=n)].iloc[-1] / lp:.1f}배" for n in (365, 730)) for lt, lp in lows[1:]))
def shrink(v):                                           # 로그 값이 사이클마다 줄어드는 비율 → 다음 값의 (최소, 평균, 최대)
    l = np.log(v); r = l[1:] / l[:-1]; return [float(np.exp(l[-1] * x)) for x in (r.min(), r.mean(), r.max())]
m1 = [LOW * x for x in shrink(np.array(LM))]; m2 = [tops[3][1] * x for x in shrink(np.array(TT))]
g = shrink(np.array(RG)); mt = np.array(MT); mr = mt[1:] / mt[:-1]; m3 = [RP * g[0] * mt[-1] * mr.min(), RP * g[1] * mt[-1] * mr.mean(), RP * g[2] * mt[-1] * mr.max()]
P(f"  다음 고점 (가) 저점→고점 배수가 줄어드는 추세: {m1[0]:,.0f} · {m1[1]:,.0f} · {m1[2]:,.0f} ({m1[1] / LOW:.1f}배)")
P(f"  다음 고점 (나) 고점→고점 배수가 줄어드는 추세: {m2[0]:,.0f} · {m2[1]:,.0f} · {m2[2]:,.0f}")
P(f"  다음 고점 (다) 실현가격 성장 × 고점 때 가격÷실현가격: 실현가격 {RP * g[0]:,.0f}~{RP * g[2]:,.0f} × {mt[-1] * mr.min():.2f}~{mt[-1] * mr.max():.2f} = {m3[0]:,.0f} · {m3[1]:,.0f} · {m3[2]:,.0f}")
TOP = float(np.mean([m1[1], m2[1], m3[1]])); TLO = min(m1[0], m2[0], m3[0]); THI = max(m1[2], m2[2], m3[2])
P(f"  → 세 계산의 가운데 {TOP:,.0f} ({TOP / LOW:.1f}배) · 범위 {TLO:,.0f} ~ {THI:,.0f}")
P(f"  → 때: 저점 뒤 {min(DY[1:])}~{max(DY[1:])}일 = {LOW_D + pd.Timedelta(days=min(DY[1:])):%Y-%m} ~ {LOW_D + pd.Timedelta(days=max(DY[1:])):%Y-%m} | 지난 고점 뒤 1,424~1,478일 = {tops[3][0] + pd.Timedelta(days=1424):%Y-%m} ~ {tops[3][0] + pd.Timedelta(days=1478):%Y-%m}")
sc = np.log(TOP / LOW) / np.log(LM[-1])                   # 이번 배수가 지난번보다 작은 만큼 중간 길도 줄인다
Y1 = (LOW * np.exp(np.log(2.3) * sc), LOW * 2.3); Y2 = LOW * np.exp(np.log(6.1) * sc)
P(f"  1년 뒤: 과거 세 번 2.3~2.8배 → {LOW * 2.3:,.0f} · 배수가 줄어드는 만큼 줄이면 {Y1[0]:,.0f} | 2년 뒤(줄인 값) {Y2:,.0f}")

# ---------- 2. 알트
P("\n== 2. 큰 알트들의 사이클 (비트코인 저점일 종가 → 자기 고가 · 비트코인 고점일 종가)")
a = pd.read_csv(os.path.join(D, "alts_1d.csv.gz"), parse_dates=["date"])
C = a.pivot(index="date", columns="sym", values="close"); H = a.pivot(index="date", columns="sym", values="high")
BIG = ["ETH", "BNB", "XRP", "SOL", "DOGE", "ADA", "TRX", "LINK", "AVAX", "LTC", "BCH", "DOT", "XLM", "ATOM", "ETC", "NEO", "EOS", "XMR", "ZEC", "UNI", "NEAR", "FIL", "AAVE", "HBAR", "VET", "ALGO"]
EC = {}
for nm, lo, top, nxt, bm in (("2018→2021", "2018-12-15", "2021-11-10", "2022-11-21", LM[2]), ("2022→2025", "2022-11-21", "2025-10-06", "2026-12-04", LM[3])):
    q = []
    for s in BIG:
        if s not in C or pd.isna(C[s].get(pd.Timestamp(lo))): continue
        hh = H[s][lo:nxt]; q.append((s, hh.max() / C[s][lo], C[s][top] / C[s][lo], (hh.idxmax() - pd.Timestamp(top)).days))
    q = pd.DataFrame(q, columns=["s", "own", "at", "lead"]); EC[nm] = np.log(q.own.median()) / np.log(bm)
    P(f"  {nm} (비트코인 {bm:.1f}배, 알트 {len(q)}개): 자기 고가까지 가운데 {q.own.median():.1f}배 (1/4 {q.own.quantile(.25):.1f} · 3/4 {q.own.quantile(.75):.1f}) · 비트코인 고점일에는 {q['at'].median():.1f}배"
      f" · 알트 고점은 비트코인 고점보다 가운데 {-q.lead.median():.0f}일 먼저 · 비트코인보다 많이 오른 알트 {int((q.own > bm).sum())}개")
    if "SOL" in q.s.values: r = q[q.s == "SOL"].iloc[0]; P(f"      솔라나: 자기 고가까지 {r.own:.1f}배 · 비트코인 고점일 {r['at']:.1f}배 · 고점은 {-r.lead}일 먼저")
ratio = (C["SOL"] / C["BTC"]).dropna() * 1000
RNOW = SN / BN * 1000; RMED = float(ratio["2023-01-01":].median()); RBT = float(ratio["2025-10-06"]); RST = float(ratio["2025-01-19"])
P(f"  솔라나÷비트코인(×1000): 지금 {RNOW:.2f} · 2023년 이후 가운데 {RMED:.2f} · 지난 비트코인 고점일 {RBT:.2f} · 솔라나 고점일 {RST:.2f} · 2021년 고점 {ratio['2021-11-06']:.2f} · 2022년 저점 {ratio['2022-12-29']:.2f} · 올해 {ratio['2026-01-01':].min():.2f}~{ratio['2026-01-01':].max():.2f}")
EL = EC["2022→2025"]
def sols(T): return dict(weak=SOL_LOW * (T / LOW) ** EL, same=T * RNOW / 1000, med=T * RMED / 1000, strong=T * RBT / 1000, best=T * RST / 1000)
x = sols(TOP)
P(f"  비트코인 {TOP:,.0f} 일 때 솔라나: 알트가 지난 사이클만큼 뒤처지면 {x['weak']:.0f} · 지금 비율 그대로 {x['same']:.0f} · 2023년 이후 가운데 비율 {x['med']:.0f} · 지난 비트코인 고점 때 비율 {x['strong']:.0f} · 솔라나 고점 때 비율 {x['best']:.0f} | 솔라나 사상 최고가 {H['SOL'].max():.0f}")

# ---------- 3. SOLT 를 오래 들면
P("\n== 3. 2배 상품을 오래 들면 (솔라나 평일 종가에 하루 2배 + 실제 SOLT 의 하루 비용 −0.073% 를 대입)")
sd = fa.klines("SOL", "1d", "2020-08-01").set_index("date").close; wk = sd[sd.index.dayofweek < 5]; r = wk.pct_change().dropna()
lev = (1 + 2 * r - 0.00073).clip(lower=0)
sim = lambda a_, b_: float(lev[(lev.index > pd.Timestamp(a_)) & (lev.index <= pd.Timestamp(b_))].prod()); sm = lambda a_, b_: float(sd[:b_].iloc[-1] / sd[:a_].iloc[-1])
t = pd.read_csv(os.path.join(D, "tv", "SOLT_1D.csv"), parse_dates=["date"]); t["day"] = t.date.dt.normalize(); t = t.set_index("day").close
P(f"  검증 (2025-03-20 → 2026-12-04): 솔라나 {sm('2025-03-20', '2026-12-04'):.2f}배 · 실제 SOLT {t[:'2026-12-04'].iloc[-1] / t[:'2025-03-20'].iloc[-1]:.3f}배 · 대입 값 {sim('2025-03-20', '2026-12-04'):.3f}배")
for lab, a_, b_ in (("비트코인 저점 → 1년 뒤", "2022-11-21", "2023-11-21"), ("비트코인 저점 → 2년 뒤", "2022-11-21", "2024-11-21"), ("비트코인 저점 → 솔라나 고점", "2022-11-21", "2025-01-19"), ("비트코인 저점 → 비트코인 고점", "2022-11-21", "2025-10-06"),
                    ("비트코인 저점 → 지금 (4년)", "2022-11-21", "2026-12-04"), ("첫 저점(2022-06) → 비트코인 고점", "2022-06-18", "2025-10-06"), ("급등 구간 2023-10 → 2024-03", "2023-10-12", "2024-03-18"), ("횡보 구간 2024-03 → 2025-01", "2024-03-18", "2025-01-19")):
    P(f"  {lab}: 솔라나 {sm(a_, b_):.1f}배 · 2배 상품 {sim(a_, b_):.1f}배 (단순 제곱의 {sim(a_, b_) / sm(a_, b_) ** 2:.0%})")
P("  솔라나 하루 변동폭(평일 종가): " + " · ".join(f"{y} {r[str(y)].std():.1%}" for y in range(2021, 2027)) + f" | 하루 최악 {r.min():+.0%} ({r.idxmin():%Y-%m-%d})")
dec = lambda sig, yrs: float(np.exp(-(sig ** 2 * 252 + 0.00073 * 252) * yrs))
P("  깎임(단순 제곱 대비): " + " | ".join(f"하루 변동폭 {s_:.1%}: 1년 {dec(s_, 1):.2f} · 2년 {dec(s_, 2):.2f} · 3년 {dec(s_, 2.9):.3f}" for s_ in (0.039, 0.05, 0.062)))
P("  본전에 필요한 솔라나 배수(하루 변동폭 5%): " + " · ".join(f"{y}년 {1 / np.sqrt(dec(0.05, y)):.2f}배" for y in (1, 2, 2.9)))

# ---------- 4. 시점별 표
P("\n== 4. 시점별: 비트코인 → 솔라나 → SOLT (SOLT = 지금 환산 × 솔라나 배수² × 깎임, 깎임은 하루 변동폭 5% · 범위 3.9%~6.2%)")
def solt(sol, yrs, sig=0.05): return FAIR * (sol / SN) ** 2 * dec(sig, yrs)
for lab, T, yrs in (("1년 뒤(줄인 값)", Y1[0], 1), ("1년 뒤(과거 그대로)", Y1[1], 1), ("2년 뒤", Y2, 2), ("고점·아래", TLO, 2.9), ("고점·가운데", TOP, 2.9), ("고점·위", THI, 2.9)):
    x = sols(T)
    P(f"  {lab}: 비트코인 {T:,.0f} → 솔라나 {x['weak']:.0f} · {x['same']:.0f} · {x['strong']:.0f} · {x['best']:.0f} (약함·같은 비율·지난 고점 비율·솔라나 고점 비율)"
      f" → SOLT {solt(x['weak'], yrs):.0f} · {solt(x['same'], yrs):.0f} · {solt(x['strong'], yrs):.0f} · {solt(x['best'], yrs):.0f}"
      f" | 같은 비율일 때 깎임 범위 {solt(x['same'], yrs, 0.062):.0f}~{solt(x['same'], yrs, 0.039):.0f} · 솔라나 현물 {x['same'] / SN:.1f}배 ↔ SOLT {solt(x['same'], yrs) / BUY:.1f}배")
P(f"  SOLT 100달러에 필요한 솔라나: 1년 뒤 {SN * np.sqrt(100 / (FAIR * dec(0.05, 1))):.0f} · 2년 뒤 {SN * np.sqrt(100 / (FAIR * dec(0.05, 2))):.0f} · 고점(2.9년) {SN * np.sqrt(100 / (FAIR * dec(0.05, 2.9))):.0f}")
P(f"  SOLT 본전(17달러)에 필요한 솔라나: 1년 뒤 {SN * np.sqrt(BUY / (FAIR * dec(0.05, 1))):.0f} · 2년 뒤 {SN * np.sqrt(BUY / (FAIR * dec(0.05, 2))):.0f} · 고점(2.9년) {SN * np.sqrt(BUY / (FAIR * dec(0.05, 2.9))):.0f}")
open(os.path.join(O, "cycle_top.txt"), "w").write("\n".join(out) + "\n")
