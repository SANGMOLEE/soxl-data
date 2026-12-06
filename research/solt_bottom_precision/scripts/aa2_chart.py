# AA2. BTC 2015·2018·2022 사이클: 바닥 뒤 경로와 공통 구간 (2026-12-04 바닥에 대입한 날짜)
import sys, os, numpy as np, pandas as pd
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.join(HERE,'..')
sys.path.insert(0,os.path.join(HERE,'../../solt_strategy_after_btc_bottom'))
from lib import btc
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.ticker import FuncFormatter, FixedLocator, NullLocator
for f in fm.findSystemFonts():
    if 'NanumGothic.ttf' in f or 'NanumGothicBold.ttf' in f: fm.fontManager.addfont(f)
plt.rcParams.update({'font.family':'NanumGothic','axes.unicode_minus':False,'text.parse_math':False,
    'axes.edgecolor':'#cfcfcf','axes.linewidth':0.6,'axes.labelcolor':'#666666','xtick.color':'#666666','ytick.color':'#666666',
    'axes.titlesize':10.5,'axes.titlecolor':'#191919','font.size':9,'figure.facecolor':'white','axes.facecolor':'white'})
TXT,TX2,GRID='#191919','#666666','#ececec'
B26=pd.Timestamp('2026-12-04')
px=btc.dropna(); px=px[~px.index.duplicated()]
CYC=[('2015 사이클','2015-01-14','2018-03-01','#257de0'),('2018 사이클','2018-12-15','2022-02-01','#f47230'),('2022 사이클','2022-11-21','2026-01-15','#3aa76d')]
fig,ax=plt.subplots(figsize=(12.4,6.6))
BANDS=[(0,120,'#3aa76d',0.07,'첫 4개월\n4번 모두 상승'),(179,294,'#d9534f',0.08,'6~8개월째 조정\n(3/4 사이클)'),
       (424,655,'#d9534f',0.08,'반감기 전후\n조정·횡보'),(792,914,'#d9534f',0.08,'본상승 중\n큰 조정'),(1050,1067,'#191919',0.18,'사이클\n고점')]
for a,z,c,al,lab in BANDS:
    ax.axvspan(a,z,color=c,alpha=al,lw=0)
    ax.text((a+z)/2,0.985,lab,ha='center',va='top',fontsize=7.8,color=TX2,transform=ax.get_xaxis_transform())
ax.axvline(516,color='#8a8a8a',lw=0.9,ls=':'); ax.text(519,0.03,'반감기 (513~542일째)',fontsize=7.6,color=TX2,transform=ax.get_xaxis_transform())
for nm,b,e,col in CYC:
    b=pd.Timestamp(b); s=px[b:e]; x=(s.index-b).days; y=s/s.iloc[0]
    ax.plot(x,y,color=col,lw=1.5)
    ax.text(x[-1]+6,y.iloc[-1],nm,color=col,fontsize=8.5,va='center')
ax.set_yscale('log'); tk=[1,2,3,5,10,20,50,100]
ax.yaxis.set_major_locator(FixedLocator(tk)); ax.yaxis.set_major_formatter(FuncFormatter(lambda v,_: f"×{v:g}")); ax.yaxis.set_minor_locator(NullLocator())
ax.set_ylim(0.8,160); ax.set_xlim(0,1240)
ax.grid(axis='y',color=GRID,lw=0.6); ax.set_axisbelow(True)
for s_ in ['top','right']: ax.spines[s_].set_visible(False)
ax.set_ylabel("BTC 가격 (사이클 바닥 종가 = ×1)")
ticks=[0,120,240,365,516,730,900,1060]
ax.xaxis.set_major_locator(FixedLocator(ticks))
ax.xaxis.set_major_formatter(FuncFormatter(lambda d,_: f"{int(d)}일\n→ {(B26+pd.Timedelta(days=d)):%y.%m}"))
ax.set_xlabel("바닥 뒤 일수  /  2026-12-04 바닥에 대입한 날짜",labelpad=6)
ax.set_title("BTC 사이클 바닥 뒤 경로: 2015·2018·2022 — 붉은 띠는 여러 사이클에서 20% 넘는 조정이 겹친 시기",loc='left',pad=34)
fig.text(0.01,-0.03,"자료: Bitstamp·Yahoo BTC 일봉 종가 (UTC). 조정 = 직전 고점에서 종가 20% 이상 하락. 2011 사이클은 배수가 ×500으로 커서 그림에서 뺌 (표에는 포함). 과거 기록이며 미래 보장이 아님.",fontsize=7.4,color=TX2)
fig.savefig(os.path.join(ROOT,'charts/aa1_btc_cycles.png'),dpi=200,bbox_inches='tight')
