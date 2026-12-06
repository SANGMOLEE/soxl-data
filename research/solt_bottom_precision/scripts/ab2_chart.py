# AB2. SOL 2022의 2배(SOLT형) 경로와 "날짜를 정해 팔았다면" 2배 배수 (2026-12-04 바닥에 대입한 날짜)
import sys, os, numpy as np, pandas as pd
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.join(HERE,'..')
sys.path.insert(0,os.path.join(HERE,'../../solt_strategy_after_btc_bottom'))
from lib import sess, sol
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.ticker import FuncFormatter, FixedLocator, NullLocator
for f in fm.findSystemFonts():
    if 'NanumGothic.ttf' in f or 'NanumGothicBold.ttf' in f: fm.fontManager.addfont(f)
plt.rcParams.update({'font.family':'NanumGothic','axes.unicode_minus':False,'text.parse_math':False,
    'axes.edgecolor':'#cfcfcf','axes.linewidth':0.6,'axes.labelcolor':'#666666','xtick.color':'#666666','ytick.color':'#666666',
    'axes.titlesize':10.5,'axes.titlecolor':'#191919','font.size':9,'figure.facecolor':'white','axes.facecolor':'white'})
TXT,TX2,GRID='#191919','#666666','#ececec'; C1,C2='#257de0','#f47230'
B26=pd.Timestamp('2026-12-04'); COST=0.20
p=sess(sol.dropna()); dt=p.index.to_series().diff().dt.days.fillna(0); r=p.pct_change().fillna(0)
f=(1+2*r).clip(lower=0)*np.exp(-COST*dt/365)
a=p.index[p.index.searchsorted(pd.Timestamp('2022-11-21'))]; z=a+pd.Timedelta(days=365)
U=p[a:z]/p[a]; E=f[a:z].copy(); E.iloc[0]=1; E=E.cumprod(); d=np.array((E.index-a).days)
R=pd.read_csv(os.path.join(ROOT,'output/ab_mid_peak.csv'))
DAYS=[60,75,90,105,120,150,180,210,240,270,300,365]
def wq(x,w,q):
    i=np.argsort(x); x=np.asarray(x)[i]; w=np.asarray(w)[i]; c=np.cumsum(w)/w.sum(); return x[np.searchsorted(c,q)]
fmt=lambda v,_: f"{int(v)}일\n{(B26+pd.Timedelta(days=int(v))):%y.%m.%d}"
fig,(ax,bx)=plt.subplots(1,2,figsize=(13.6,5.6),gridspec_kw=dict(width_ratios=[1.15,1],wspace=0.22))
# 왼쪽: SOL 2022
ax.axvspan(179,294,color='#d9534f',alpha=0.07,lw=0); ax.text(236,0.985,"6~8개월째 조정",ha='center',va='top',fontsize=7.8,color=TX2,transform=ax.get_xaxis_transform())
ax.plot(d,U.values,color=C1,lw=1.5); ax.plot(d,E.values,color=C2,lw=1.7)
ax.text(d[-1]+4,U.iloc[-1],"SOL",color=C1,fontsize=8.5,va='center'); ax.text(d[-1]+4,E.iloc[-1],"2배 (SOLT형)",color=C2,fontsize=8.5,va='center')
for D in (60,236):
    i=np.searchsorted(d,D); ax.plot([d[i]],[E.iloc[i]],'o',color=C2,ms=4); ax.plot([d[i]],[U.iloc[i]],'o',color=C1,ms=3.5)
i60=np.searchsorted(d,60); i236=np.searchsorted(d,236)
ax.annotate(f"60일째 2배 최고 ×{E.iloc[i60]:.2f}\n(SOL ×{U.iloc[i60]:.2f})",(d[i60],E.iloc[i60]),xytext=(d[i60]-52,E.iloc[i60]*1.45),fontsize=8,color=TXT,
            arrowprops=dict(arrowstyle='-',color='#999999',lw=0.6))
ax.annotate(f"236일째 SOL ×{U.iloc[i236]:.2f}로 더 높은데\n2배는 ×{E.iloc[i236]:.2f} (60일째보다 -{1-E.iloc[i236]/E.iloc[i60]:.0%})",(d[i236],E.iloc[i236]),
            xytext=(d[i236]-120,E.iloc[i236]*2.0),fontsize=8,color=TXT,arrowprops=dict(arrowstyle='-',color='#999999',lw=0.6))
ax.set_yscale('log'); tk=[0.7,1,1.5,2,3,5,8]
ax.yaxis.set_major_locator(FixedLocator(tk)); ax.yaxis.set_major_formatter(FuncFormatter(lambda v,_: f"×{v:g}")); ax.yaxis.set_minor_locator(NullLocator())
ax.set_ylim(0.55,13); ax.set_xlim(0,395)
ax.xaxis.set_major_locator(FixedLocator([0,60,120,180,240,300,365])); ax.xaxis.set_major_formatter(FuncFormatter(fmt))
ax.grid(axis='y',color=GRID,lw=0.6); ax.set_axisbelow(True)
for s_ in ['top','right']: ax.spines[s_].set_visible(False)
ax.set_title("SOL 2022: BTC 바닥(11/21) 종가 = ×1, 2배는 연 20% 비용",loc='left')
ax.set_xlabel("바닥 뒤 일수 / 2026-12-04 바닥에 대입한 날짜",labelpad=6)
# 오른쪽: 날짜를 정해 팔았다면
w=1/R.groupby('사이클').코인.transform('count').values
med=[wq(R[f'd{D}'].values,w,.5) for D in DAYS]; lo=[wq(R[f'd{D}'].values,w,.25) for D in DAYS]; hi=[wq(R[f'd{D}'].values,w,.75) for D in DAYS]
under=[w[R[f'd{D}'].values<1].sum()/w.sum() for D in DAYS]
bx.axvspan(179,294,color='#d9534f',alpha=0.07,lw=0)
bx.fill_between(DAYS,lo,hi,color=C2,alpha=0.13,lw=0); bx.plot(DAYS,med,color=C2,lw=1.8,marker='o',ms=3.5)
bx.text(DAYS[-1]+5,med[-1],"중앙값",color=C2,fontsize=8.5,va='center'); bx.text(DAYS[-1]+5,hi[-1],"상위 25%",color=TX2,fontsize=7.8,va='center'); bx.text(DAYS[-1]+5,lo[-1],"하위 25%",color=TX2,fontsize=7.8,va='center')
for D,m,u in zip(DAYS,med,under):
    if D in (60,90,120,180,210,270,365): bx.text(D,m*1.07,f"×{m:.2f}",ha='center',fontsize=7.8,color=TXT)
bx.axhline(1,color='#8a8a8a',lw=0.8,ls=':')
ax2=bx.twinx(); ax2.bar(DAYS,under,width=9,color='#8a8a8a',alpha=0.28); ax2.set_ylim(0,2.2); ax2.set_yticks([])
for D,u in zip(DAYS,under):
    if D in (75,105): continue
    ax2.text(D,u+0.03,f"{u:.0%}",ha='center',fontsize=7,color=TX2)
ax2.text(62,0.56,"회색 막대 = 그날 팔면 원금 아래였던 비율",fontsize=7.6,color=TX2)
for s_ in ['top','right']: bx.spines[s_].set_visible(False); ax2.spines[s_].set_visible(False)
ax2.spines['left'].set_visible(False); ax2.spines['bottom'].set_visible(False)
bx.set_yscale('log'); tk=[0.5,0.7,1,1.5,2,3,4]
bx.yaxis.set_major_locator(FixedLocator(tk)); bx.yaxis.set_major_formatter(FuncFormatter(lambda v,_: f"×{v:g}")); bx.yaxis.set_minor_locator(NullLocator())
bx.set_ylim(0.42,6); bx.set_xlim(40,410)
bx.xaxis.set_major_locator(FixedLocator([60,120,180,240,300,365])); bx.xaxis.set_major_formatter(FuncFormatter(fmt))
bx.grid(axis='y',color=GRID,lw=0.6); bx.set_axisbelow(True)
bx.set_title("바닥일 매수 → 정한 날 매도: 2배 배수 (37개 코인·사이클)",loc='left')
bx.set_xlabel("매도일 (바닥 뒤 일수 / 2026 대입)",labelpad=6)
fig.text(0.01,-0.04,"자료: Yahoo·CoinMetrics 일봉, 미국 거래일 16:00 ET 종가. 2배 = 하루 수익 ×2, 연 20% 비용. 오른쪽은 BTC 바닥(2015·2018·2022)에서 코인 37개 경우를 사이클마다 같은 무게로 묶은 값. 과거 기록이며 미래 보장이 아님.",fontsize=7.4,color=TX2)
fig.savefig(os.path.join(ROOT,'charts/ab1_mid_peak.png'),dpi=200,bbox_inches='tight')
