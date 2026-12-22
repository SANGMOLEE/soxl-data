"""2차 탐색 공용: 종목 묶음, 초과수익(같은 종목·같은 시기 평균을 뺌), 하루 1표, 개발/확인 판정."""
from lab import *
from scipy import stats
BIG="AAPL ABT ACN AIG ALL AMGN AMZN APA AXP BA BAC BAX BK BMY BRK-B C CAT CL CMCSA COF COP COST CSCO CVS CVX DD DIS DVN EBAY EMR EXC F FCX FDX GD GE GILD GOOG GS HAL HD HON HPQ IBM INTC JNJ JPM KO LLY LMT LOW MA MCD MDLZ MDT MET MMM MO MRK MS MSFT NKE NOV NSC ORCL OXY PEP PFE PG PM QCOM RTX SBUX SLB SO SPG T TGT TXN UNH UNP UPS USB V VZ WFC WMB WMT XOM".split()
HOT="AMD AVGO NVDA MU TSLA META NFLX TSM ASML MRVL LRCX AMAT KLAC ADBE CRM MCHP ON NXPI ADI BKNG INTU NOW ISRG VRTX REGN".split()
import os
BIG=[t for t in BIG if os.path.exists(D+t+".csv")]; HOT=[t for t in HOT if os.path.exists(D+t+".csv")]
CUT=pd.Timestamp("2020-01-01"); BEG=pd.Timestamp("2005-01-01"); C=.002; RES=[]
@functools.lru_cache(None)
def px(t):
    x=load(t).copy(); x["volx"]=x.vol/x.vol.rolling(20).mean().shift(1); x["r5"]=x.close.pct_change(5); x["ma20"]=x.close.rolling(20).mean(); return x
def excess(x,ret):
    """같은 종목의 같은 시기(개발/확인) 평균 수익을 뺀다."""
    p=x.index>=CUT; return ret-ret.groupby(p).transform("mean")
def panel(ts,sig,ret,short=False):
    """종목별 신호 수익을 모아 날짜별 평균(하루 1표)으로. 반환: DataFrame(net, ex, n)"""
    o=[]
    for t in ts:
        x=px(t); s=sig(x)&x.ok&(x.index>=BEG); r=ret(x); e=excess(x,r)
        if short: r,e=-r,-e
        m=s&r.notna(); o.append(pd.DataFrame({"net":r[m]-C,"ex":e[m],"t":t},index=x.index[m]))
    a=pd.concat(o) if o else pd.DataFrame(columns=["net","ex","t"]); g=a.groupby(level=0); d=g[["net","ex"]].mean(); d["n"]=g.size(); return d,a
def judge(fam,nm,d,a=None,minn=30):
    """개발 구간 판정을 기록. 확인 구간 값은 저장만 하고 통과한 것만 final()에서 연다."""
    dv=d[d.index<CUT]; ho=d[d.index>=CUT]; q=summ(dv.net.values,dv.index); t=cl_t(dv.ex.values,dv.index) if len(dv)>2 else np.nan
    ok=len(dv)>=minn and t>=2.5 and dv.net.mean()>0
    RES.append(dict(fam=fam,nm=nm,dev=q,dev_t=t,ok=ok,ho=ho,a=a)); 
    print(f"[{fam}] {nm:44s} 개발 {len(dv):4d}일({int(dv.n.sum()) if 'n' in dv else len(dv)}건) 이익 {q.get('win',np.nan)*100:3.0f}% 순 {q.get('mean',np.nan)*100:+6.2f}% 초과 {dv.ex.mean()*100:+6.2f}% t {t:+4.1f} {'★통과' if ok else ''}",flush=True)
def final():
    P=[r for r in RES if r["ok"]]; print(f"\n시험 {len(RES)}개, 개발 통과 {len(P)}개 → 확인 구간(2020~2026-12-21)"); L=[]
    for r in P:
        h=r["ho"]; t=cl_t(h.ex.values,h.index) if len(h)>2 else np.nan; r["ht"]=t; r["p"]=1-stats.norm.cdf(t) if t==t else 1
    run=0
    for k,r in enumerate(sorted(P,key=lambda r:r["p"])):
        run=max(run,min(1,r["p"]*(len(P)-k))); h=r["ho"]; q=summ(h.net.values,h.index); good=run<.05 and h.net.mean()>.002 and q.get("ex3",-1)>0
        print(line(f"[{r['fam']}] {r['nm']}",q,48),f"| 초과 {h.ex.mean()*100:+.2f}% t {r['ht']:+.1f} 보정p {run:.3f} {'●확인 통과' if good else ''}"); L.append((r["fam"],r["nm"],good))
    return L
