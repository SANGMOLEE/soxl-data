from lab import *
from p1_old_rules import D
from p3e_depth import get,BINS,ot
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.family":"WenQuanYi Zen Hei","axes.unicode_minus":False,"text.color":"#191919","axes.labelcolor":"#666","xtick.color":"#666","ytick.color":"#191919"})
C=.002; fig,ax=plt.subplots(1,2,figsize=(13,6.6),dpi=200,gridspec_kw=dict(width_ratios=[1,1.05],wspace=.28)); a=ax[0]
rows=[]
for t in "SOXL KORU 233740.KS TNA TECL UPRO EDC FAS DRN BRZU TQQQ CURE YINN ERX NUGT UCO AGQ".split():
    x=load(t); v=(fwd(x,1)[D(x)]-C).dropna(); m=v.mean(); se=max(abs(m/cl_t(v,v.index)),v.std()/len(v)**.5); rows.append((t.replace("233740.KS","코스닥150 2배"),len(v),m*100,se*196))
rows=sorted(rows,key=lambda r:r[2])
for i,(t,n,m,e) in enumerate(rows):
    hot=t in("SOXL","KORU"); c="#257de0" if hot else "#9aa3ad"; a.plot([m-e,m+e],[i,i],color=c,lw=2,solid_capstyle="round"); a.plot(m,i,"o",ms=8,color=c,mec="white",mew=1.5)
a.set_yticks(range(len(rows)),[f"{t} ({n}건)" for t,n,*_ in rows]); a.axvline(0,color="#666",lw=1); a.set_xlabel("D 신호 뒤 다음 날 종가까지 평균 수익률(%), 선은 95% 범위"); a.set_title("KORU·코스닥150·SOXL에서 뚜렷하고, 원자재에서는 없음",loc="left",fontsize=11.5)
b=ax[1]; lab_=["-8~-10%","-10~-12%","-12~-15%","-15%보다 깊음"]
for k,(nm,ts,c) in enumerate((("SOXL",["SOXL"],"#257de0"),("다른 주식형 3배 11종",ot,"#f47230"))):
    for i,(lo,hi) in enumerate(BINS):
        s=get(ts,lo,hi); s=s if len(ts)==1 else s.groupby(level=0).mean(); m=s.mean()*100; p=i+(k-.5)*.36
        b.bar(p,m,width=.33,color=c,label=nm if i==0 else None); b.text(p,m+(.18 if m>=0 else -.18),f"{m:+.1f}%\n{len(s)}{'건' if len(ts)==1 else '일'}",ha="center",va="bottom" if m>=0 else "top",fontsize=9,color="#191919")
b.set_xticks(range(4),lab_); b.axhline(0,color="#666",lw=1); b.set_ylim(-1.6,10.6); b.set_ylabel("다음 날 종가까지 평균 수익률(%)"); b.set_xlabel("신호 당일 하락 폭"); b.legend(frameon=False,loc="upper left"); b.set_title("깊게 빠진 날일수록 반등이 큼. -10%보다 얕으면 거의 없음",loc="left",fontsize=11.5)
for z in ax: z.spines[["top","right"]].set_visible(False); z.grid(axis="x" if z is a else "y",color="#eee",lw=.8); z.set_axisbelow(True); z.tick_params(length=0)
a.spines["left"].set_visible(False)
fig.suptitle("D 규칙(급락 + 저가권 마감 + 전일 하락 → 종가 매수, 다음 날 종가 매도), 비용 0.2% 뺀 값, 2010~2026-12-21",x=.06,ha="left",fontsize=13); fig.text(.06,.005,"오른쪽 '다른 11종'은 같은 날 여러 종목이 함께 신호를 내므로 하루를 1표로 셈.",fontsize=9,color="#666")
fig.savefig("D_rule_chart_2026-12-22.png",bbox_inches="tight",facecolor="white")
