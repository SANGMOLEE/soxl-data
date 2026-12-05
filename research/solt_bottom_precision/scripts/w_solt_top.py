# W. BTC $42,000(2026-12-04)을 사이클 바닥으로 가정했을 때 이번 사이클 SOLT 고점 추정
#  1) BTC 바닥→고점 배수(역대 추세, 실현가격 분해)  2) 알트·SOL의 BTC 대비 상승 탄력
#  3) 2배 일일재조정 감가 검증(과거 상승 경로)       4) SOLT 기준가와 고점 가격 격자·몬테카를로
import sys, os
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from u_chart_shape import daily
import numpy as np, pandas as pd
sys.path.insert(0,os.path.join(HERE,'../../solt_strategy_after_btc_bottom'))
from lib import sess
pd.set_option('display.width',220)
ROOT=os.path.join(HERE,'..')
CM=pd.read_csv(os.path.join(ROOT,'data/ext/CM_BTC_REALIZED.csv'),parse_dates=['date']).set_index('date')
PX=pd.read_csv(os.path.join(ROOT,'../solt_strategy_after_btc_bottom/data/CM_PRICES.csv'),parse_dates=['date']).set_index('date')
OUT=[]
def p(*a):
    s=' '.join(str(x) for x in a); print(s); OUT.append(s)

# ───────── 1. BTC 사이클: 바닥 → 고점 ─────────
bs=daily('BTC_BS'); bn=daily('BTC')
CYC=[('2011',bs,'2011-10-01','2015-01-01'),('2015',bs,'2015-01-01','2018-12-01'),
     ('2018',bn,'2018-12-01','2022-11-01'),('2022',bn,'2022-11-01','2026-11-01')]
rows=[]
for nm,df,a,z in CYC:
    x=df[a:z]; tb=x.l.idxmin(); lb=x.l.min(); y=x[tb:]; tt=y.h.idxmax(); ht=y.h.max()
    rb=CM.realized_price.asof(tb); rt=CM.realized_price.asof(tt)
    rows.append(dict(사이클=nm,바닥일=tb.date(),바닥=lb,고점일=tt.date(),고점=ht,일수=(tt-tb).days,배수=ht/lb,
                     바닥MVRV=lb/rb,고점MVRV=ht/rt,실현가격증가=rt/rb,사이클최대MVRV=CM.mvrv[tb:tt].max()))
C=pd.DataFrame(rows)
C['ln배수']=np.log(C.배수); C['ln실현증가']=np.log(C.실현가격증가)
p("== 1. BTC 사이클 바닥→고점 (장중 기준, 2011·2015 Bitstamp, 2018~ Binance; 실현가격 CoinMetrics)")
p(C.round(3).to_string(index=False))
r=C.ln배수.values; rat=r[1:]/r[:-1]
p(f"\nln(배수) 직전 대비 비율: {np.round(rat,3)}  (평균 {rat.mean():.3f}, 최근 2개 평균 {rat[-2:].mean():.3f})")
g=C.ln실현증가.values; gr=g[1:]/g[:-1]
p(f"ln(실현가격 증가) 직전 대비 비율: {np.round(gr,3)}")
tm=C.고점MVRV.values; tr=(tm[1:]-1)/(tm[:-1]-1)
p(f"(고점 MVRV−1) 직전 대비 비율: {np.round(tr,3)}")

B0=42000.0; T0=pd.Timestamp('2026-12-04')
RB0=CM.realized_price.asof(T0); M0=B0/RB0
p(f"\n2026 바닥 가정: BTC ${B0:,.0f} (2026-12-04 23:09 UTC), 그날 실현가격 ${RB0:,.0f} → 바닥 MVRV {M0:.3f}")
models={}
for k,f in [('ln배수 축소비율=최근(×%.2f)'%rat[-1],rat[-1]),('ln배수 축소비율=최근2개 평균(×%.2f)'%rat[-2:].mean(),rat[-2:].mean()),
            ('ln배수 축소비율=전체 평균(×%.2f)'%rat.mean(),rat.mean())]:
    models[k]=np.exp(r[-1]*f)
# 실현가격 분해: 배수 = (고점MVRV / 바닥MVRV) × 실현가격 증가
for k,(ft,fg) in {'분해(최근 비율)':(tr[-1],gr[-1]),'분해(평균 비율)':(np.nanmean(tr),np.nanmean(gr))}.items():
    mt=1+(tm[-1]-1)*ft; G=np.exp(g[-1]*fg); models[k]=mt*G/M0
    p(f"{k}: 다음 고점 MVRV {mt:.2f}, 실현가격 증가 ×{G:.2f} (고점 시 실현가격 ${RB0*G:,.0f}) → 배수 {mt*G/M0:.2f}")
d=r[1:]-r[:-1]
models['ln배수 직전 감소폭 반복(비관)']=np.exp(r[-1]+d[-1])
p("\n다음 사이클 BTC 배수 추정 (바닥 $42,000 기준):")
for k,v in models.items(): p(f"  {k:32s} ×{v:5.2f} → BTC 고점 ${B0*v:,.0f}")
p(f"  일수: 역대 바닥→고점 {C.일수.tolist()} → 2026-12-04 + {int(C.일수.iloc[1:].mean())}일 = {(T0+pd.Timedelta(days=int(C.일수.iloc[1:].mean()))).date()}")

# ───────── 2. 알트의 BTC 대비 상승 탄력 ε = ln(알트 배수)/ln(BTC 배수) (종가) ─────────
p("\n== 2. 상승장 탄력 ε: 알트 사이클 저점→고점 배수 vs 같은 기간 BTC (CoinMetrics 종가)")
WIN=[('2018',pd.Timestamp('2018-12-15'),pd.Timestamp('2021-11-10')),('2022',pd.Timestamp('2022-11-21'),pd.Timestamp('2025-10-06'))]
er=[]
for cy,tb,tt in WIN:
    bx=PX.btc; bmul=bx[tt-pd.Timedelta(days=30):tt+pd.Timedelta(days=30)].max()/bx[tb-pd.Timedelta(days=60):tb+pd.Timedelta(days=60)].min()
    for c in PX.columns:
        if c=='btc': continue
        s=PX[c].dropna()
        if len(s)==0 or s.index[0]>tb-pd.Timedelta(days=180): continue
        lo_t=s[tb-pd.Timedelta(days=200):tb+pd.Timedelta(days=200)].idxmin(); lo=s[lo_t]
        hi_t=s[lo_t:tt+pd.Timedelta(days=120)].idxmax(); hi=s[hi_t]
        age=sum(1 for _,t1,_ in [('2014',pd.Timestamp('2015-01-14'),0),('2018',pd.Timestamp('2018-12-15'),0),('2022',pd.Timestamp('2022-11-21'),0)] if s.index[0]<t1-pd.Timedelta(days=180) and t1<=tb)
        er.append(dict(사이클=cy,코인=c.upper(),저점일=lo_t.date(),고점일=hi_t.date(),알트배수=hi/lo,BTC배수=bmul,ε=np.log(hi/lo)/np.log(bmul),
                       저점후일수=(hi_t-lo_t).days,몇번째사이클=age+1))
E=pd.DataFrame(er).sort_values(['사이클','ε'],ascending=[True,False])
p(E.round(2).to_string(index=False))
for cy in ['2018','2022']:
    x=E[E.사이클==cy].ε; p(f"{cy} 사이클 ε: 중앙 {x.median():.2f}, 25~75% {x.quantile(.25):.2f}~{x.quantile(.75):.2f}, n={len(x)}")
x=E[E.몇번째사이클>=3].ε; p(f"3번째 이상 사이클을 맞은 코인 ε: 중앙 {x.median():.2f}, 25~75% {x.quantile(.25):.2f}~{x.quantile(.75):.2f}, n={len(x)}")
x=E[E.몇번째사이클==2].ε; p(f"2번째 사이클 코인 ε: 중앙 {x.median():.2f}, n={len(x)}")
# SOL/BTC 비율
s=PX.sol.dropna(); b=PX.btc
for t in ['2021-11-06','2022-12-29','2025-01-19','2025-10-06']:
    t=pd.Timestamp(t); p(f"  SOL/BTC {t.date()}: {s.asof(t)/b.asof(t):.5f} (SOL ${s.asof(t):.2f}, BTC ${b.asof(t):,.0f})")
p(f"  SOL/BTC 2026-12-04 바닥 순간: {52.0/42000:.5f} (SOL $52.00, BTC $42,000)")

# ───────── 3. 2배 일일재조정 감가: 과거 상승 경로에서 공식 검증 ─────────
# 공식: SOLT 배수 ≈ (SOL 배수)^2 × exp(−(σ²+c)·T)   σ=미국 거래일 수익 변동성(연), c=연 비용, T=년
p("\n== 3. 2배 감가 공식 검증 (미국 거래일 표본, 비용 c=20%)")
def nav2(px,c):
    r=px.pct_change().fillna(0); dt=px.index.to_series().diff().dt.days.fillna(0)
    return ((1+2*r).clip(lower=0)*np.exp(-c*dt/365)).cumprod()
VR=[]
paths=[('SOL','sol','2022-12-29','2025-01-19'),('SOL(BTC바닥부터)','sol','2022-11-21','2025-01-19'),('ETH','eth','2018-12-15','2021-11-10'),('ETH(1차 고점)','eth','2018-12-15','2021-05-12'),
       ('ETH','eth','2022-06-18','2025-08-24'),('BTC','btc','2022-11-21','2025-10-06'),('BTC','btc','2018-12-15','2021-11-10'),
       ('BNB','bnb','2018-12-15','2021-05-10'),('LINK','link','2018-12-15','2021-05-10'),('ADA','ada','2018-12-15','2021-09-02'),
       ('DOGE','doge','2022-06-18','2024-12-08'),('XRP','xrp','2022-06-18','2025-07-18')]
for nm,c,a,z in paths:
    px=sess(PX[c].dropna()[a:z]); lr=np.log(px).diff().dropna(); T=(px.index[-1]-px.index[0]).days/365.25
    sig=lr.std()*np.sqrt(252); M=px.iloc[-1]/px.iloc[0]
    for cost in [0.0,0.20]:
        nv=nav2(px,cost); act=nv.max()
        pred=M**2*np.exp(-(sig**2+cost)*T)
        VR.append(dict(경로=f"{nm} {a}→{z}",비용=cost,T년=T,σ=sig,기초배수=M,공식=pred,실제2배_끝=nv.iloc[-1],끝오차=nv.iloc[-1]/pred-1,
                       실제2배_최대=act,최대일=nv.idxmax().date(),최대일_기초배수=px[nv.idxmax()]/px.iloc[0]))
V=pd.DataFrame(VR); p(V.round(3).to_string(index=False))
p(f"끝 시점 공식 오차(실제/공식−1): 중앙 {V.끝오차.median():+.1%}, 범위 {V.끝오차.min():+.1%}~{V.끝오차.max():+.1%}")
_v=V[V.비용==0.2]; _e=_v.최대일_기초배수<0.97*_v.기초배수
p(f"2배 최대가 기초자산이 자기 고점보다 3% 이상 낮을 때 온 경우(비용 20%): {_e.sum()}/{len(_v)} — "+', '.join(f"{r.경로}: 2배 최대 {r.최대일}, 그때 기초 ×{r.최대일_기초배수:.1f}/고점 ×{r.기초배수:.1f}" for r in _v[_e].itertuples()))
# 실제 SOLT 상승 구간 점검 (2025-04-08 → 2025-09 고점)
_s=pd.read_csv(os.path.join(ROOT,'../solt_strategy_after_btc_bottom/data/SOLT.csv'),parse_dates=['date']).set_index('date').close
_sol=sess(PX.sol.dropna()); a_,z_=pd.Timestamp('2025-04-08'),_s['2025-07':'2025-10'].idxmax()
p(f"실제 SOLT 상승 구간 {a_.date()}→{z_.date()}: SOLT ×{_s[z_]/_s[a_]:.2f}, 같은 기간 SOL(종가) ×{_sol.asof(z_)/_sol.asof(a_):.2f} → 감가계수 {_s[z_]/_s[a_]/(_sol.asof(z_)/_sol.asof(a_))**2:.2f}")
p(f"실제 SOLT 역대 최고 종가 ${_s.max():.2f} ({_s.idxmax().date()}, 분할 조정)")

# ───────── 4. SOLT 기준가 ─────────
m1=pd.read_parquet(os.path.join(ROOT,'data/SOLUSDT_1m.parquet')); m1=m1.set_index('ts') if 'ts' in m1 else m1
S16=m1.c.asof(pd.Timestamp('2026-12-04 20:59',tz='UTC'))        # 16:00 ET 기준 SOL
SOLT_C=19.03                                                      # 12/04 정규장 종가 (Yahoo 일봉)
S0=52.0
A0=SOLT_C*(1+2*(S0/S16-1))
p(f"\n== 4. SOLT 기준가: 12/04 종가 ${SOLT_C} (그 시각 SOL ${S16:.2f}) → SOL ${S0} 순간의 이론가 ${A0:.2f}")
p("   실제 체결 가능가: 정규장 최저 $17.76 (15:xx ET), 시간외 최저 $15.00 (18:10 ET, BTC $42,000 같은 분)")
SNOW=m1.c.iloc[-1]; p(f"   지금 {m1.index[-1]} SOL ${SNOW:.2f} → SOLT 이론가 ${SOLT_C*(1+2*(SNOW/S16-1)):.2f} (주말 휴장, 월요일 재개 기준)")

# ───────── 5. 과거 상승 경로 모양으로 2배 최대치 계산 ─────────
# 각 경로의 일간 로그수익을 표준화(평균 제거, 표준편차 1)한 뒤, 목표 변동성 σ로 늘리고/줄이고,
# 경로 끝에서 SOL 배수가 목표 M이 되도록 일정 추세를 더함 → 2배 일일재조정 NAV(연 비용 c)의 최대치
LEGS=[(f"{r.코인} {r.사이클}",PX[r.코인.lower()].dropna()[str(r.저점일):str(r.고점일)]) for _,r in E[E.저점후일수>=400].iterrows()]
LEGS+=[('BTC 2018',PX.btc['2018-12-15':'2021-11-10']),('BTC 2022',PX.btc['2022-11-21':'2025-10-06'])]
SH=[]
for nm,ser in LEGS:
    px=sess(ser); lr=np.log(px).diff().dropna().values; dt=np.diff(px.index.values).astype('timedelta64[D]').astype(float)
    SH.append((nm,(lr-lr.mean())/lr.std(),dt,(px.index[-1]-px.index[0]).days/365.25))
p(f"\n== 5. 경로 모양 {len(SH)}개 (코인 저점→고점 400일 이상 + BTC 2018·2022): "+', '.join(f"{n}({t:.1f}년)" for n,_,_,t in SH))
def sim_max(z,dt,M,sig,c,iters=45):
    """경로 모양 z를 변동성 sig로 맞추고, 경로 중 SOL 최고점이 정확히 M배가 되도록 추세 d를 이분법으로 풂.
       반환: SOLT(2배, 연 비용 c) 최대 배수, SOL 최고 시점(비율), SOLT 최대 시점(비율), SOLT 최대 시점의 SOL 배수"""
    n=len(z); k=len(M); t=np.arange(1,n+1)
    S=np.cumsum(z[None,:]*(np.asarray(sig)[:,None]/np.sqrt(252)),axis=1); lnM=np.log(np.asarray(M))
    lo=np.full(k,-0.05); hi=np.full(k,0.05)
    for _ in range(iters):
        mid=(lo+hi)/2; fmax=(S+mid[:,None]*t).max(axis=1); up=fmax>lnM
        hi=np.where(up,mid,hi); lo=np.where(up,lo,mid)
    d=(lo+hi)/2; cl=S+d[:,None]*t; lr=np.diff(np.concatenate([np.zeros((k,1)),cl],axis=1),axis=1)
    g=np.log(np.clip(1+2*np.expm1(lr),1e-12,None))-np.asarray(c)[:,None]*dt[None,:]/365
    cum=np.cumsum(g,axis=1); i=cum.argmax(axis=1); r_=np.arange(k)
    return np.exp(np.maximum(cum[r_,i],0)), (cl.argmax(axis=1)+1)/n, (i+1)/n, np.exp(cl[r_,i])
def over_paths(M,sig,c):
    out=[sim_max(z,dt,np.full(1,M),[sig],[c]) for _,z,dt,_ in SH]
    return np.array([o[0][0] for o in out]),np.array([o[2][0]-o[1][0] for o in out]),np.array([o[3][0]/M for o in out])
# 검증: SOL 2022 경로를 원래 변동성·배수로 재현하면 실제와 같은지
for nm,z,dt,_ in SH:
    if nm=='SOL 2022':
        ser=dict(LEGS)['SOL 2022']; px=sess(ser); lr=np.log(px).diff().dropna(); 
        mx=sim_max(z,dt,[px.max()/px.iloc[0]],[lr.std()*np.sqrt(252)],[0.20])[0]; p(f"   재현 점검 SOL 2022 (원래 σ·배수, c20%): 2배 최대 ×{mx[0]:.1f} (직접 계산 ×{nav2(px,0.20).max():.1f})")
p("\n   SOL 배수별 2배 최대 배수 (경로 중앙값, [25~75%]) — σ65%·c20% 기준, 괄호 밖은 σ·c 바꾼 중앙값")
BE=[]
for M in [1.5,2,2.5,3,3.5,4,5,6,8,10,15]:
    a,_,_=over_paths(M,0.65,0.20); lo,_,_=over_paths(M,0.75,0.35); hi,_,_=over_paths(M,0.55,0.10)
    BE.append(dict(SOL배수=M,SOLT중앙=np.median(a),SOLT25=np.quantile(a,.25),SOLT75=np.quantile(a,.75),비관_σ75c35=np.median(lo),낙관_σ55c10=np.median(hi),SOLT가_SOL현물보다_나음=np.median(a)>M))
BE=pd.DataFrame(BE); p(BE.round(2).to_string(index=False))
# ───────── 6. 시나리오 격자 ─────────
p("\n== 6. 시나리오 격자: BTC 배수 × 탄력 ε → SOL 고점 → SOLT 고점 (기준 SOLT 이론가 ${:.2f} @ SOL $52, 경로 중앙값)".format(A0))
G=[]
for bm in [3.0,3.5,4.0,4.5]:
    for eps in [0.8,1.0,1.2,1.4,1.6]:
        M=bm**eps; a,_,_=over_paths(M,0.65,0.20); lo,_,_=over_paths(M,0.75,0.35); hi,_,_=over_paths(M,0.55,0.10)
        G.append(dict(BTC배수=bm,BTC고점=B0*bm,ε=eps,SOL배수=M,SOL고점=S0*M,SOLT고점_기준=A0*np.median(a),SOLT고점_비관=A0*np.median(lo),SOLT고점_낙관=A0*np.median(hi),
                      SOLT배수_15달러매수=A0*np.median(a)/15))
G=pd.DataFrame(G); p(G.round(1).to_string(index=False))

# ───────── 7. 몬테카를로: 가정 범위를 한꺼번에 ─────────
rng=np.random.default_rng(42); N=60000
bm=np.exp(rng.uniform(np.log(min(models.values())),np.log(max(models.values())),N))   # BTC 배수: 모형 범위 안 로그균등
EPS=E[E.몇번째사이클>=2].ε.clip(0.5,1.9).values
def mc(eps_draw,tag):
    sg=rng.uniform(0.55,0.75,N); c=rng.uniform(0.10,0.35,N); pi=rng.integers(0,len(SH),N); M=bm**eps_draw
    mx=np.empty(N); ts=np.empty(N); tm=np.empty(N); bs_=np.empty(N); Ty=np.empty(N)
    for k,(_,z,dt,Tk) in enumerate(SH):
        m=pi==k
        if m.any(): mx[m],ts[m],tm[m],bs_[m]=sim_max(z,dt,M[m],sg[m],c[m]); Ty[m]=Tk
    st=A0*mx
    q=[.10,.25,.50,.75,.90]
    p(f"\n== 7. 몬테카를로 [{tag}] (BTC 배수 ×{min(models.values()):.2f}~{max(models.values()):.2f} 로그균등, σ 55~75%, c 10~35%, 경로 {len(SH)}개 무작위)")
    p(pd.DataFrame({'BTC 고점':np.quantile(B0*bm,q),'SOL 고점':np.quantile(S0*M,q),'SOLT 고점':np.quantile(st,q),
                    'SOLT 배수(이론가 $%.2f)'%A0:np.quantile(mx,q),'SOLT 배수($15 매수)':np.quantile(st/15.0,q),'SOLT 배수($19.03)':np.quantile(st/19.03,q),
                    'SOL 현물 배수':np.quantile(M,q)},index=[f"{int(x*100)}%" for x in q]).round(1).to_string())
    p("   $15 매수 기준 도달 확률: "+', '.join(f"{k}배(${15*k:.0f}) {(st>=15*k).mean():.0%}" for k in [2,3,5,10,20,30]))
    e_=tm<ts-0.02; p(f"   SOLT 최고점이 SOL 최고점보다 먼저 온 비율 {e_.mean():.0%} (먼저 온 경우 중앙 {np.median((ts-tm)[e_]*Ty[e_]*365):.0f}일 먼저, 그때 SOL은 자기 최고점의 중앙 {np.median((bs_/M)[e_]):.0%})")
    p(f"   SOLT(이론가 기준)가 SOL 현물보다 더 오른 비율 {(mx>M).mean():.0%}; SOL이 전고점 $295를 넘는 비율 {(S0*M>295).mean():.0%}")
    dS=ts*Ty*365.25; dT=tm*Ty*365.25
    p(f"   시점(바닥 후 일수) SOL 최고점: 중앙 {np.median(dS):.0f}일 (25~75% {np.quantile(dS,.25):.0f}~{np.quantile(dS,.75):.0f}) → {(T0+pd.Timedelta(days=float(np.median(dS)))).date()}")
    p(f"   시점(바닥 후 일수) SOLT 최고점: 중앙 {np.median(dT):.0f}일 (25~75% {np.quantile(dT,.25):.0f}~{np.quantile(dT,.75):.0f}) → {(T0+pd.Timedelta(days=float(np.median(dT)))).date()}")
    early=dT<365; p(f"   SOLT 최고점이 바닥 1년 안(첫 반사 반등)에 온 비율 {early.mean():.0%}; 그 경우 SOLT 고점 중앙 ${np.median(st[early]) if early.any() else float('nan'):.1f}, SOL 최고점 중앙 ${np.median(S0*M[early]) if early.any() else float('nan'):.0f}")
    return pd.DataFrame({'tag':tag,'SOL고점':S0*M,'SOLT고점':st,'SOL최고일수':dS,'SOLT최고일수':dT})
MCS=[mc(rng.choice(EPS,N),'과거 알트 표본'),
     mc(rng.choice(E[E.몇번째사이클>=3].ε.clip(0.5,1.9).values,N),'3번째 이상 사이클 코인'),
     mc(np.full(N,float(E[(E.코인=='SOL')&(E.사이클=='2022')].ε.iloc[0])),'SOL 지난 사이클 반복'),
     mc(np.full(N,1.0),'ε=1.0')]
pd.concat(MCS).to_parquet(os.path.join(ROOT,'output/w_mc_samples.parquet'))
FINE=[]
for M in np.exp(np.linspace(np.log(1.5),np.log(16),36)):
    a,_,_=over_paths(M,0.65,0.20); lo,_,_=over_paths(M,0.75,0.35); hi,_,_=over_paths(M,0.55,0.10)
    FINE.append(dict(SOL배수=M,SOL고점=S0*M,중앙=A0*np.median(a),q25=A0*np.quantile(a,.25),q75=A0*np.quantile(a,.75),비관=A0*np.median(lo),낙관=A0*np.median(hi)))
pd.DataFrame(FINE).to_csv(os.path.join(ROOT,'output/w_map_sol_to_solt.csv'),index=False)

open(os.path.join(ROOT,'output/w_solt_top.txt'),'w').write('\n'.join(OUT)+'\n')
G.to_csv(os.path.join(ROOT,'output/w_solt_top_grid.csv'),index=False)
E.to_csv(os.path.join(ROOT,'output/w_alt_elasticity.csv'),index=False)
