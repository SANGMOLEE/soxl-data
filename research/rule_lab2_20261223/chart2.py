"""2차 보고서 도표: 찾을 때 본 구간과 처음 보는 구간의 거래당 평균."""
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt,sys
plt.rcParams.update({"font.family":"WenQuanYi Zen Hei","axes.unicode_minus":False,"text.color":"#191919","axes.labelcolor":"#666","xtick.color":"#666","ytick.color":"#191919"})
R=[("D 규칙\nSOXL에서 찾음 → KORU",3.3,5.6,100,37),("반등 뒤 숏\nSOXL → 1994~2010 합성",4.56,1.16,18,39),("대형주 급락 매수, 5일\n88종 → 처음 보는 170종",3.34,1.05,151,596),("대형주 동시 투매, 다음 날\n2005~26 → 1986~2004",1.66,.51,43,29),("산타 랠리, S&P500\n~2019 → 2020~",1.07,.08,50,6),("데이장 방향 따라가기, SOXL\n2025-03~ → 그 이전",1.02,-.20,168,57),("C5 숏, SOXS\n3~11/19 → 그 앞뒤",.50,-.28,35,19),("C5 롱, SOXL\n3~11/19 → 그 앞뒤",1.44,-1.58,18,14)][::-1]
f,a=plt.subplots(figsize=(10,6.6)); A,B="#8a8a86","#2a78d6"
for i,(n,x,y,nx,ny) in enumerate(R):
    a.plot([x,y],[i,i],color="#d5d4d0",lw=2,zorder=1); a.scatter(x,i,s=70,color=A,zorder=3,edgecolor="#fcfcfb",lw=2); a.scatter(y,i,s=90,color=B,zorder=3,edgecolor="#fcfcfb",lw=2)
    l=y<x; u="일" if ny==596 else "건"; bb=dict(facecolor="white",edgecolor="none",pad=1); a.text(y+(-.13 if l else .13),i,f"{y:+.1f}% ({ny}{u})",bbox=bb,ha="right" if l else "left",va="center",fontsize=9.5,color="#191919"); a.text(x+(.13 if l else -.13),i,f"{x:+.1f}% ({nx}{u})",ha="left" if l else "right",va="center",fontsize=9.5,color="#666")
a.axvline(0,color="#666",lw=1,zorder=0); a.set_yticks(range(len(R)),[r[0] for r in R],fontsize=10); a.set_xlim(-3.2,7.2); a.set_xlabel("거래 한 번당 평균 수익률(%), 비용 0.2% 뺌"); a.grid(axis="x",color="#ecebe7",lw=.8); a.set_axisbelow(True)
for s in ("top","right","left"): a.spines[s].set_visible(False)
a.tick_params(length=0); a.scatter([],[],s=70,color=A,label="규칙을 찾을 때 본 자료"); a.scatter([],[],s=90,color=B,label="처음 보는 자료"); a.legend(frameon=False,loc="lower right",fontsize=10)
f.suptitle("처음 보는 자료에서도 버틴 규칙은 D뿐",x=.02,ha="left",fontsize=15); f.tight_layout(rect=(0,0,1,.97)); f.savefig(sys.argv[1],dpi=170,facecolor="#fcfcfb")
