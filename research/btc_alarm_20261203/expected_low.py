# BTC 예상 최저가 (2026-12-03): ① 과거 '바닥 깨진 뒤' 실제 깊이 ② 변동성만의 기준 (추세 0)
import json, sys, numpy as np, datetime as dt
from statistics import NormalDist
N=NormalDist()
D=sys.argv[1]
k=json.load(open(D+'/d1.json')); c=np.array([float(x[4]) for x in k]); lo=np.array([float(x[3]) for x in k])
now=float(sys.argv[2]); L0=55130.0; low_today=float(lo[-1])
lr=np.diff(np.log(c[:-1]))            # 오늘(미완성 봉) 제외
s20=lr[-20:].std(ddof=1); s60=lr[-60:].std(ddof=1)
out=[f"현재 {now:,.0f} | 11/21 저점 {L0:,.0f} | 오늘 장중 저가 {low_today:,.0f} ({low_today/L0-1:+.1%}) | 일 변동성 20일 {s20:.2%}, 60일 {s60:.2%} | 실현가격 약 52,700~53,000"]
# ① 이전 세션(v_w_odds) 13건: 저점 이탈 뒤 30일 안 최저 (원래 저점 대비)
hist=np.array([-27,-40,-10,-3,-27,-6,-5,-4,-17,-12,-3,-1,-1])/100
cond=hist[hist<=low_today/L0-1]
out.append(f"\n① 과거 13건 저점 이탈 뒤 30일 안 최저: 중앙 {np.median(hist):+.0%} → {L0*(1+np.median(hist)):,.0f}")
out.append(f"   오늘처럼 이미 {low_today/L0-1:.1%} 이상 깨진 {len(cond)}건만: 중앙 {np.median(cond):+.0%} → {L0*(1+np.median(cond)):,.0f} | 25~75% 범위 {np.percentile(cond,75):+.0%}~{np.percentile(cond,25):+.0%} → {L0*(1+np.percentile(cond,75)):,.0f}~{L0*(1+np.percentile(cond,25)):,.0f} | 사례: "+", ".join(f'{v:+.0%}' for v in sorted(cond)))
# ② 변동성만: T일 안 최저가의 분포 (지금 가격 기준), P(min ≤ now·e^-a) = 2Φ(-a/σ√T)
out.append("\n② 변동성만 (추세 0): 앞으로 T일 안 최저가가 이 값 아래로 갈 확률")
for T in (7,30):
    for sg in (s20,s60):
        row=[]
        for p in (0.75,0.5,0.25,0.10):
            a=-sg*np.sqrt(T)*N.inv_cdf(p/2); row.append(f"{p:.0%} 확률로 {now*np.exp(-a):,.0f} 아래")
        out.append(f"   {T:2d}일, σ{sg:.2%}: "+" | ".join(row))
lv=[53000,51800,49600,45800]
out.append("\n③ 알람 후보 가격까지 갈 확률 (변동성만, 30일 / 7일)")
for x in lv:
    a=np.log(now/x)
    out.append(f"   {x:,}: 30일 {min(1,2*N.cdf(-a/(s20*np.sqrt(30)))):.0%}~{min(1,2*N.cdf(-a/(s60*np.sqrt(30)))):.0%} | 7일 {min(1,2*N.cdf(-a/(s20*np.sqrt(7)))):.0%}~{min(1,2*N.cdf(-a/(s60*np.sqrt(7)))):.0%}")
open('expected_low.txt','w').write('\n'.join(out)+'\n'); print('\n'.join(out))
