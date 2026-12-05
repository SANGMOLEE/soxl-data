# Z2. 2026-12-04 바닥 ~ 2027-05-28: 과거 바닥 뒤 175일 경로(코인 37개)와 규칙상 보유 비율, SOL 2022 선례의 보유 구간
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
TXT,TX2,GRID='#191919','#666666','#ececec'; S1,S2='#257de0','#f47230'
B26=pd.Timestamp('2026-12-04'); B22=pd.Timestamp('2022-11-21'); H=175
days,share,med,q25,q75=np.load(os.path.join(ROOT,'output/z_may27_share.npy'))
# SOL 2022 선례: 경로와 MA25 보유 구간 (체결 1거래일 지연)
p=sess(sol.dropna()); ma=p.rolling(25).mean()
seg=p[B22:B22+pd.Timedelta(days=H)]; x22=(seg.index-B22).days; y22=seg/seg.iloc[0]
pos=[]; inpos=False; cnt=0
for t in p.index:
    ab=p[t]>ma[t] if not np.isnan(ma[t]) else False
    if inpos:
        if not ab: inpos=False; cnt=0
    else:
        cnt=cnt+1 if ab else 0
        if cnt>=2: inpos=True; cnt=0
    pos.append(int(inpos))
held=pd.Series(pos,p.index).shift(2).fillna(0)[B22:B22+pd.Timedelta(days=H)]; held.iloc[0]=0
win=[]; ent=None
for t,h,hp in zip(held.index,held.values,held.shift(1).fillna(0).values):
    if h==1 and hp==0: ent=t
    if h==0 and hp==1:
        i0=p.index.get_loc(ent); i1=p.index.get_loc(t); r=p.pct_change().fillna(0); dt=p.index.to_series().diff().dt.days.fillna(0)
        g=((1+2*r)*np.exp(-0.2*dt/365)).iloc[i0:i1].prod()*(1-0.002)**2
        win.append(((p.index[i0-1]-B22).days,(p.index[i1-1]-B22).days,g))
fig,(ax,bx)=plt.subplots(2,1,figsize=(12.4,7.2),sharex=True,gridspec_kw=dict(height_ratios=[2.2,1],hspace=0.14))
ax.fill_between(days,q25,q75,color='#9a9a9a',alpha=0.18,lw=0)
ax.plot(days,med,color='#7a7a7a',lw=1.4)
ax.plot(x22,y22,color=S2,lw=1.8)
for a,z,m in win:
    r2=m-1
    ax.axvspan(a,z,color=S2,alpha=0.16 if r2>=0.3 else 0.06,lw=0)
    if r2>=0.3: ax.text((a+z)/2,y22.max()*1.02,f"2배 {r2:+.0%}",ha='center',va='bottom',fontsize=8,color=TXT)
ax.text(days[-1]+2,med[-1],f"코인 37개 중앙 ×{med[-1]:.2f}",va='center',fontsize=8,color=TX2)
ax.text(x22[-1]+2,y22.iloc[-1],f"SOL 2022 ×{y22.iloc[-1]:.2f}",va='center',fontsize=8,color=S2)
ax.text(days[175],0.76,"회색 선: 코인 37개 중앙 / 회색 띠: 가운데 50%",fontsize=8,color=TX2,ha="right",va="center")
ax.set_yscale('log'); ax.yaxis.set_major_locator(FixedLocator([0.8,1,1.25,1.5,2,2.5])); ax.yaxis.set_minor_locator(NullLocator())
ax.yaxis.set_major_formatter(FuncFormatter(lambda v,_: f"×{v:g}")); ax.set_ylim(0.7,2.9)
ax.set_ylabel("기초 가격 (바닥일 종가 = ×1)"); ax.grid(axis='y',color=GRID,lw=0.6); ax.set_axisbelow(True)
ax.set_title("바닥 뒤 175일: 과거 코인 경로와 SOL 2022 선례 — 주황 띠는 SOL이 25거래일 평균 위에 있어 규칙상 보유한 구간",loc='left',pad=10)
bx.fill_between(days,0,share,color=S1,alpha=0.35,lw=0,step='post'); bx.plot(days,share,color=S1,lw=1.0,drawstyle='steps-post')
bx.set_ylim(0,1); bx.yaxis.set_major_formatter(FuncFormatter(lambda v,_: f"{v:.0%}")); bx.set_yticks([0,0.25,0.5,0.75,1])
bx.set_ylabel("규칙상 보유 비율"); bx.grid(axis='y',color=GRID,lw=0.6); bx.set_axisbelow(True)
for a in (ax,bx):
    for s in ['top','right']: a.spines[s].set_visible(False)
ticks=[(pd.Timestamp(d)-B26).days for d in ['2026-12-04','2027-01-01','2027-02-01','2027-03-01','2027-04-01','2027-05-01','2027-05-28']]
bx.xaxis.set_major_locator(FixedLocator(ticks)); bx.set_xlim(0,H+28)
bx.xaxis.set_major_formatter(FuncFormatter(lambda d,_: f"{(B26+pd.Timedelta(days=d)):%y.%m.%d}\n({int(d)}일)"))
bx.set_xlabel("2026-12-04 바닥에 대입한 날짜 (바닥 뒤 일수)",labelpad=6)
fig.text(0.01,-0.03,"표본: BTC 바닥(2015-01-14·2018-12-15·2022-11-21)부터 175일, 그때 거래된 코인 37개 (CoinMetrics·Yahoo 일봉, 미국 거래일). 규칙: 25거래일 평균 위 2일 연속 마감 매수, 아래 1일 마감 매도, 체결 1거래일 지연.",fontsize=7.4,color=TX2)
fig.savefig(os.path.join(ROOT,'charts/z1_may27_calendar.png'),dpi=200,bbox_inches='tight')
