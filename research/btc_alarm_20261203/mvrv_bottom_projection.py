# 고점 MVRV가 줄어드는 비율대로 바닥 MVRV를 계산 (일 종가 기준, 코인메트릭스)
# 방법 A: "1 위로 튄 폭(고점−1)"이 줄어든 비율만큼 "1 아래로 빠진 폭(1−바닥)"도 줄어든다고 봄
# 방법 B: 바닥 = a + b×고점 직선 회귀 / 방법 C: 고점×바닥 = 일정
import numpy as np
cyc=['2011','2013~15','2017~18','2021~22']; P=np.array([7.74,5.88,4.72,3.96]); B=np.array([0.42,0.56,0.69,0.75])
out=["== 방법 A 검증: 바로 전 사이클 값으로 다음 바닥을 맞혔나"]
for i in range(1,4):
    r=(P[i]-1)/(P[i-1]-1); pred=1-(1-B[i-1])*r
    out.append(f"  {cyc[i]}: 고점 위 폭 {P[i-1]-1:.2f}→{P[i]-1:.2f} (×{r:.3f}) → 바닥 예측 {pred:.3f}, 실제 {B[i]:.2f}, 오차 {pred-B[i]:+.3f}")
for nm,pk in (("이번 최고 MVRV 2.78 (2024-03)",2.78),("이번 가격 고점 날 MVRV 2.29 (2025-10)",2.29)):
    r=(pk-1)/(P[-1]-1); a=1-(1-B[-1])*r
    sl,ic=np.polyfit(P,B,1); bb=ic+sl*pk; cc=np.mean(P*B)/pk
    out.append(f"\n== {nm}\n  A 폭 비율 ×{r:.3f}: 바닥 {a:.2f}\n  B 직선 회귀: 바닥 {bb:.2f}\n  C 고점×바닥 일정({np.mean(P*B):.2f}): 바닥 {cc:.2f}")
    for rp in (51000,52000,53000): out.append(f"   실현가격 ${rp:,} → A ${a*rp:,.0f} / B ${bb*rp:,.0f}")
open('mvrv_bottom_projection.txt','w').write('\n'.join(out)+'\n'); print('\n'.join(out))
