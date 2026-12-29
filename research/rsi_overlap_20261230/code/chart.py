import matplotlib,matplotlib.ticker;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Patch
for f in('NanumGothic','NanumGothicBold'): fm.fontManager.addfont(f'fontpk/x/koreanize_matplotlib/fonts/{f}.ttf')
plt.rcParams.update({'font.family':'NanumGothic','axes.unicode_minus':False})
B,O,INK,SUB='#257de0','#f47230','#191919','#666666'
# r8.out, r7.out/r6.out 값
P=[('빠른 반등: 1시간봉 RSI 50에 팔기','시간봉 2022~2026년, 늦어도 5거래일에 매도',{'SOXL':[(1.252,'87/126'),(3.08,'21/32'),(-1.11,'2/4')],'KORU':[(1.358,'85/132'),(2.67,'27/37'),(5.10,'10/12')]}),
   ('10거래일 들고 가기','긴 일봉(SOXL 1994년~, KORU 2000년~), 1·4시간봉은 짧은 일봉 RSI로 대신',{'SOXL':[(3.8,None),(5.4,None),(-8.1,None)],'KORU':[(1.8,None),(2.5,None),(-.8,None)]})]
import sys;sys.path.insert(0,'.')
from r7 import *
FR={'SOXL':(.123,.041),'KORU':(.094,.051)}
for t,b in(('SOXL','SOX'),('KORU','EWY')):
    y,s0=synth(b,t);o=load(t);ref=pd.DatetimeIndex(sorted(set(o.s))).intersection(y.index);a,d,D,k=dayk(y,*FR[t],ref=ref);F=fw(y,a);E=eps(k,a)
    P[1][2][t]=[(100*F.f10.iloc[[e[q] for e in E if q in e]].mean(),(lambda v:f'{(v>0).sum()}/{len(v)}')(F.f10.iloc[[e[q] for e in E if q in e]].dropna())) for q in(1,2,3)]
print(P)
fig,ax=plt.subplots(1,2,figsize=(11,5.4),dpi=200);fig.patch.set_facecolor('white')
for x,(tt,sub,V) in zip(ax,P):
    w=.36
    for j,(t,c) in enumerate((('SOXL',B),('KORU',O))):
        for i,(v,n) in enumerate(V[t]):
            X=i+(j-.5)*(w+.03);x.bar(X,v,w,color=c,zorder=3)
            x.text(X,v+(.25 if v>=0 else -.25)*(1 if x is ax[0] else 1.6),f'{v:+.1f}%\n{n}',ha='center',va='bottom' if v>=0 else 'top',fontsize=9.5,color=INK,linespacing=1.25)
    x.axhline(0,color='#9c9c9c',lw=1,zorder=4);x.set_xticks(range(3),['1개 닿은 때','2개 겹친 때','3개 겹친 때'],fontsize=11,color=INK);x.tick_params(length=0);x.tick_params(axis='y',labelsize=9,colors=SUB)
    x.yaxis.grid(True,color='#ececec',lw=.8,zorder=0);x.set_axisbelow(True);x.yaxis.set_major_formatter(lambda v,_:f'{v:+.0f}%' if v else '0%')
    for s in x.spines.values(): s.set_visible(False)
    x.set_title(tt+'\n',loc='left',fontsize=13,fontweight='bold',color=INK,pad=10);x.text(0,1.035,sub,transform=x.transAxes,fontsize=9.5,color=SUB)
ax[0].set_ylim(-3,7);ax[1].set_ylim(-11.5,8.5);ax[1].yaxis.set_major_locator(matplotlib.ticker.MultipleLocator(4))
fig.legend(handles=[Patch(color=B,label='SOXL'),Patch(color=O,label='KORU')],loc='upper right',ncol=2,frameon=False,fontsize=10.5,bbox_to_anchor=(.985,.995))
fig.text(.012,.012,'막대는 1회 평균 수익률(왕복 비용 0.25% 뺌), 아래 숫자는 이긴 횟수/전체 횟수. 구간: 1시간봉 RSI 22 이하, 4시간봉 25 이하, 일봉 30 이하. 오른쪽의 2010·2013년 이전은 지수를 3배로 만든 합성값.',fontsize=8.3,color=SUB)
fig.tight_layout(rect=(0,.035,1,.96),w_pad=3);fig.savefig('/mnt/project-files/rsi_overlap/rsi_overlap_chart_2026-12-30.png');fig.savefig('c.png',dpi=90)
