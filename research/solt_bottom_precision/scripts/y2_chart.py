# Y2. 지난 사이클(2022 바닥)의 MA25 보유 구간: BTC와 SOL이 같은 시기에 올랐나 + 2026 바닥에 대입한 달력
import sys, os, numpy as np, pandas as pd
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.join(HERE,'..')
sys.path.insert(0,os.path.join(HERE,'../../solt_strategy_after_btc_bottom'))
from lib import sess, sol, btc
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.ticker import FuncFormatter, FixedLocator, NullLocator
for f in fm.findSystemFonts():
    if 'NanumGothic.ttf' in f or 'NanumGothicBold.ttf' in f: fm.fontManager.addfont(f)
plt.rcParams.update({'font.family':'NanumGothic','axes.unicode_minus':False,'text.parse_math':False,
    'axes.edgecolor':'#cfcfcf','axes.linewidth':0.6,'axes.labelcolor':'#666666','xtick.color':'#666666','ytick.color':'#666666',
    'axes.titlesize':10.5,'axes.titlecolor':'#191919','font.size':9,'figure.facecolor':'white','axes.facecolor':'white'})
TXT,TX2,GRID='#191919','#666666','#ececec'
S1,S2='#257de0','#f47230'
C=pd.read_csv(os.path.join(ROOT,'output/y_swing_trades.csv'))
B22=pd.Timestamp('2022-11-21'); B26=pd.Timestamp('2026-12-04'); END=1100
fig,axs=plt.subplots(2,1,figsize=(12.4,7.4),sharex=True,gridspec_kw=dict(hspace=0.16))
for ax,(nm,ser,tn,col) in zip(axs,[('BTC',btc,'BTC 2022 사이클 합성2배',S1),('SOL',sol,'SOL 2022 사이클 (BTC 바닥부터) 합성2배',S2)]):
    p=sess(ser.dropna())[B22:B22+pd.Timedelta(days=END)]; x=(p.index-B22).days; y=p/p.iloc[0]
    T=C[C.시험==tn]
    for r in T.itertuples():
        big=r.두배수익>=0.3
        ax.axvspan(r.바닥후_매수일,r.바닥후_매도일,color=col,alpha=0.22 if big else 0.07,lw=0)
        if big: ax.text((r.바닥후_매수일+r.바닥후_매도일)/2,1.0,f"{r.두배수익:+.0%}",ha='center',va='bottom',fontsize=7.8,color=TXT,transform=ax.get_xaxis_transform())
    ax.plot(x,y,color=col,lw=1.6)
    ax.set_yscale('log'); tk=[1,2,3,5,10,20,30] if nm=='SOL' else [1,1.5,2,3,5,8]
    ax.yaxis.set_major_locator(FixedLocator([t for t in tk if t<=y.max()*1.3])); ax.yaxis.set_major_formatter(FuncFormatter(lambda v,_: f"×{v:g}")); ax.yaxis.set_minor_locator(NullLocator())
    ax.grid(axis='y',color=GRID,lw=0.6); ax.set_axisbelow(True)
    for s in ['top','right']: ax.spines[s].set_visible(False)
    ax.set_ylabel(f"{nm} 가격 (2022-11-21 = ×1)")
    ax.set_title(f"{nm}: 2022 바닥 뒤 '25거래일 평균 위에서만 2배 보유' 구간 — 진한 띠는 2배 +30% 이상 거래 (위 숫자)",loc='left',pad=14)
ax=axs[1]; ax.set_xlim(0,END)
ticks=[0,90,180,270,365,455,545,635,730,820,910,1000,1095]
ax.xaxis.set_major_locator(FixedLocator(ticks))
ax.xaxis.set_major_formatter(FuncFormatter(lambda d,_: f"{int(d)}일\n{(B22+pd.Timedelta(days=d)).strftime('%y.%m')}\n→ {(B26+pd.Timedelta(days=d)).strftime('%y.%m')}"))
ax.set_xlabel("바닥 뒤 일수  /  지난 사이클 날짜  /  2026-12-04 바닥에 대입한 날짜",labelpad=6)
for a in axs:
    a.axvline(516,color='#8a8a8a',lw=0.9,ls=':'); a.text(519,0.04,'반감기\n(2024-04 → 2028-04 무렵)',fontsize=7.4,color=TX2,transform=a.get_xaxis_transform(),va='bottom')
fig.text(0.01,-0.02,"규칙: 미국 16:00 ET 기준 가격이 25거래일 평균 위로 2일 연속 마감하면 매수, 평균 아래로 1일 마감하면 매도 (체결 1거래일 지연). 2배는 연 비용 20% 합성. 자료: Yahoo·Bitstamp. 과거 기록이며 미래 보장이 아님.",fontsize=7.4,color=TX2)
fig.savefig(os.path.join(ROOT,'charts/y1_swing_windows.png'),dpi=200,bbox_inches='tight')
