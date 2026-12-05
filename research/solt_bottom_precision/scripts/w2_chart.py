# W2. SOLT 고점 추정 그림: (왼) SOL 고점 → SOLT 고점 대응, (오) SOLT 고점 도달 확률
import os, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.ticker import FuncFormatter, FixedLocator, NullLocator, PercentFormatter
for f in fm.findSystemFonts():
    if 'NanumGothic.ttf' in f or 'NanumGothicBold.ttf' in f: fm.fontManager.addfont(f)
plt.rcParams.update({'font.family':'NanumGothic','axes.unicode_minus':False,'text.parse_math':False,
    'axes.edgecolor':'#cfcfcf','axes.linewidth':0.6,'axes.labelcolor':'#666666','xtick.color':'#666666','ytick.color':'#666666',
    'axes.titlesize':10.5,'axes.titlecolor':'#191919','font.size':9,'figure.facecolor':'white','axes.facecolor':'white'})
TXT,TX2,GRID,REF='#191919','#666666','#ececec','#8a8a8a'
S1,S2,S3='#257de0','#f47230','#00b894'          # 범주 슬롯 1~3 (전 쌍 색각 검증된 순서)
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
F=pd.read_csv(os.path.join(ROOT,'output/w_map_sol_to_solt.csv'))
MC=pd.read_parquet(os.path.join(ROOT,'output/w_mc_samples.parquet'))
money=lambda v,_=None: f"${v:,.0f}"
def style(ax):
    ax.grid(color=GRID,lw=0.6); ax.set_axisbelow(True)
    for s in ['top','right']: ax.spines[s].set_visible(False)
fig,(a1,a2)=plt.subplots(1,2,figsize=(12.4,5.6),gridspec_kw=dict(wspace=0.22))

# 왼쪽: SOL 고점 → SOLT 고점
a1.fill_between(F.SOL고점,F.q25,F.q75,color=S1,alpha=0.14,lw=0,label='기준 가정의 경로 25~75%')
a1.plot(F.SOL고점,F.중앙,color=S1,lw=2,label='기준 (σ 65%, 비용 연 20%)')
a1.plot(F.SOL고점,F.낙관,color=S3,lw=2,ls=(0,(5,2)),label='낙관 (σ 55%, 비용 연 10%)')
a1.plot(F.SOL고점,F.비관,color=S2,lw=2,ls=(0,(1.5,1.5)),label='비관 (σ 75%, 비용 연 35%)')
a1.axhline(15,color=REF,lw=1,ls='--'); a1.text(80,15*1.06,'SOLT 바닥 체결가 $15 (12/04 시간외)',color=TX2,fontsize=7.8,va='bottom')
a1.axvline(295,color=REF,lw=1,ls=':'); a1.text(295*1.03,560,'SOL 전고점 $295',color=TX2,fontsize=7.8,va='top')
for x,lab,tx,ty in [(158,'3번째 사이클 코인 중앙\nSOL $158',215,22),(189,'BTC와 같은 배수\nSOL $189',300,31),(408,'SOL 지난 사이클 탄력 반복\nSOL $408',430,52)]:
    y=np.interp(np.log(x),np.log(F.SOL고점),F.중앙)
    a1.plot([x],[y],'o',ms=8,mfc=S1,mec='white',mew=2,zorder=5)
    a1.annotate(f"{lab} → SOLT ${y:.0f}",xy=(x,y),xytext=(tx,ty),textcoords='data',ha='left',va='center',fontsize=7.8,color=TXT,
                arrowprops=dict(arrowstyle='-',color=TX2,lw=0.6,shrinkB=5))
for ax in [a1]:
    ax.set_xscale('log'); ax.set_yscale('log')
    ax.xaxis.set_major_locator(FixedLocator([80,100,150,200,300,500,800])); ax.xaxis.set_major_formatter(FuncFormatter(money)); ax.xaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_major_locator(FixedLocator([10,15,20,30,50,100,200,300,500])); ax.yaxis.set_major_formatter(FuncFormatter(money)); ax.yaxis.set_minor_locator(NullLocator())
a1.set_xlim(78,840); a1.set_ylim(9,620); style(a1)
a1.set_xlabel('SOL 사이클 고점 (바닥 $52 기준)'); a1.set_ylabel('SOLT 고점 (지금 주식 1주 기준)')
a1.set_title('SOL 고점이 정해지면 SOLT 고점은 얼마인가\n(2배 매일 재조정, 과거 상승 경로 29개 모양의 중앙값)',loc='left',pad=40)
a1.legend(loc='upper center',bbox_to_anchor=(0.5,-0.13),ncol=2,frameon=False,fontsize=8)

# 오른쪽: 도달 확률
xs=np.exp(np.linspace(np.log(15),np.log(600),300))
for tag,col,ls,lab in [('과거 알트 표본',S1,'-','과거 알트 전체 탄력 표본'),('3번째 이상 사이클 코인',S2,(0,(1.5,1.5)),'3번째 사이클 코인 탄력 (SOL은 이번이 3번째)'),
                       ('SOL 지난 사이클 반복',S3,(0,(5,2)),'SOL이 지난 사이클처럼 주도 (ε 1.60)')]:
    st=MC[MC.tag==tag].SOLT고점.values; pr=[(st>=x).mean() for x in xs]
    a2.plot(xs,pr,color=col,lw=2,ls=ls,label=f"{lab} — 중앙 ${np.median(st):.0f}")
for k in [2,3,5,10,20]:
    a2.axvline(15*k,color=REF,lw=0.8,ls=':'); a2.text(15*k*1.02,1.035,f"{k}배\n${15*k}",color=TX2,fontsize=7.4,va='bottom')
a2.set_xscale('log'); a2.xaxis.set_major_locator(FixedLocator([15,20,30,50,100,200,300,500])); a2.xaxis.set_major_formatter(FuncFormatter(money)); a2.xaxis.set_minor_locator(NullLocator())
a2.yaxis.set_major_formatter(PercentFormatter(1.0,decimals=0)); a2.set_ylim(0,1.0); a2.set_xlim(15,600); style(a2)
a2.set_xlabel('SOLT 고점 (이 가격 이상)'); a2.set_ylabel('그 가격 이상까지 오를 확률')
a2.set_title('SOLT 고점 도달 확률 (몬테카를로 6만 회 × 3개 탄력 가정)\n점선 배수는 $15 매수 기준',loc='left',pad=40)
a2.legend(loc='upper center',bbox_to_anchor=(0.5,-0.13),ncol=1,frameon=False,fontsize=8)
fig.text(0.01,-0.16,'가정: BTC 바닥 $42,000(2026-12-04) → 고점 ×3.0~4.3($128~181k), SOL 바닥 $52, SOLT 기준 이론가 $12.73. 시뮬레이션 결과이며 예측이 아님. 자료: CoinMetrics, Binance, Yahoo.',
         fontsize=7.4,color=TX2)
os.makedirs(os.path.join(ROOT,'charts'),exist_ok=True)
fig.savefig(os.path.join(ROOT,'charts/w1_solt_top.png'),dpi=200,bbox_inches='tight')
