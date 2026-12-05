# Y. "단기 상승에만 보유" 스윙 규칙: 먼저 상장된 2배 비트코인 ETF(BITX) 실제 기록 + 과거 사이클 합성 2배로 검증
#    → SOLT를 언제 팔고 언제 다시 살지 (규칙 + 바닥 뒤 달력)
import sys, os, numpy as np, pandas as pd
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.join(HERE,'..')
sys.path.insert(0,os.path.join(HERE,'../../solt_strategy_after_btc_bottom'))
from lib import sess, sol, btc, cm, us_days
pd.set_option('display.width',250); pd.set_option('display.max_rows',400)
OUT=[]
def p_(*a):
    s=' '.join(str(x) for x in a); print(s); OUT.append(s)
COST=0.20; TC=0.002; LAG=1

# ── 자료 ──
def und16(asset,dates):
    m=pd.read_parquet(os.path.join(ROOT,f'data/{asset}USDT_1m.parquet')); c=(m.set_index('ts') if 'ts' in m else m).c
    t=pd.DatetimeIndex([pd.Timestamp(d).tz_localize('America/New_York')+pd.Timedelta(hours=16) for d in dates]).tz_convert('UTC')
    return pd.Series(c.asof(t).values,index=pd.DatetimeIndex(dates))
def etf(sym): return pd.read_csv(os.path.join(ROOT,f'data/etf/YF_{sym}_adj.csv'),parse_dates=['date']).set_index('date').adj
def rsi(c,n=14):
    d=c.diff(); up=d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); dn=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean(); return 100-100/(1+up/dn)

# ── 규칙 (신호는 기초자산 가격 p로 그날 종가에 확정) ──
def rule(p, n=25, conf=2, rsi_x=None, cool=50, tp=None, trail=None, don=None):
    v=p.values; ma=p.rolling(n).mean().values; R=rsi(p).values; r=p.pct_change().fillna(0).values
    if don: hi=p.rolling(don[0]).max().shift(1).values; lo=p.rolling(don[1]).min().shift(1).values
    pos=np.zeros(len(v),int); inpos=False; cnt=0; cooling=False; reset=True; nav=peak=1.0
    for i in range(len(v)):
        if np.isnan(ma[i]): continue
        above=v[i]>ma[i]
        if inpos:
            nav*=1+2*r[i]; peak=max(peak,nav)
            ex=(not above) if not don else (v[i]<lo[i])
            if rsi_x and R[i]>=rsi_x: ex=True; cooling=True
            if tp and nav>=1+tp: ex=True; reset=False
            if trail and nav<=peak*(1-trail): ex=True; reset=False
            if ex: inpos=False; cnt=0
        else:
            if cooling and R[i]<cool: cooling=False
            if not reset and not above: reset=True             # 익절·추적손절 뒤에는 한 번 이동평균 아래로 내려와야 재진입
            if don: ok=v[i]>hi[i]
            else: cnt=cnt+1 if above else 0; ok=cnt>=conf
            if ok and not cooling and reset: inpos=True; nav=peak=1.0; cnt=0
        pos[i]=int(inpos)
    return pd.Series(pos,p.index)
RULES={'계속 보유(바닥일 매수)':None,
       'MA25 (2일 확인 매수·1일 이탈 매도)':dict(),
       'MA10':dict(n=10),'MA50':dict(n=50),
       'MA25 + 과열 매도(RSI≥80, RSI<50까지 쉼)':dict(rsi_x=80),
       'MA25 + 과열 매도(RSI≥75)':dict(rsi_x=75),'MA25 + 과열 매도(RSI≥85)':dict(rsi_x=85),
       'MA25 + 2배 기준 +50% 익절':dict(tp=0.5),'MA25 + 2배 기준 +100% 익절':dict(tp=1.0),
       'MA25 + 2배 고점 −25% 추적손절':dict(trail=0.25),
       '돌파 20일 고가 매수·10일 저가 매도':dict(don=(20,10))}
def backtest(f, pos, start, end, lag=LAG, tc=TC):
    """f: 2배 상품 일간 배수(실제 또는 합성), pos: 신호. 반환 자산곡선·노출률·거래수·최대낙폭·거래목록"""
    held=pos.shift(lag+1).fillna(0)[start:end]; f=f[start:end]
    held.iloc[0]=0; tr=held.diff().abs().fillna(0)
    g=(1+held*(f-1))*(1-tc*tr); eq=g.cumprod()
    # 거래 목록
    T=[]; ent=None
    for t,h,hp in zip(held.index,held.values,held.shift(1).fillna(0).values):
        if h==1 and hp==0: ent=t
        if h==0 and hp==1 and ent is not None: T.append((ent,t)); ent=None
    if ent is not None: T.append((ent,held.index[-1]))
    return eq, held.mean(), int(tr.sum()), (eq/eq.cummax()-1).min(), T

# ── 시험 구간: 사이클 바닥 → 고점 + 120일 ──
def synth(series,a,z):
    p=sess(series.dropna()); dt=p.index.to_series().diff().dt.days.fillna(0); r=p.pct_change().fillna(0)
    f=(1+2*r).clip(lower=0)*np.exp(-COST*dt/365); return p, f
WIN=[('BTC 2015 사이클',btc,'2015-01-14','2017-12-17'),('BTC 2018 사이클',btc,'2018-12-15','2021-11-10'),('BTC 2022 사이클',btc,'2022-11-21','2025-10-06'),
     ('ETH 2018 사이클',cm['eth'],'2018-12-15','2021-11-10'),('ETH 2022 사이클',cm['eth'],'2022-06-18','2025-08-24'),
     ('SOL 2022 사이클 (BTC 바닥부터)',sol,'2022-11-21','2025-01-19')]
TESTS=[]
for nm,s,a,z in WIN:
    p,f=synth(s,a,z); TESTS.append((nm+' 합성2배',p,f,pd.Timestamp(a),pd.Timestamp(z)+pd.Timedelta(days=120),'합성'))
# 실제 BITX: 상장~BTC 고점+120일, 신호는 BTC 16:00 ET
bx=etf('BITX'); d0=us_days(pd.date_range('2022-11-01',bx.index[-1])); pb=und16('BTC',d0)
fb=(bx/bx.shift(1)).reindex(d0)
TESTS.append(('BITX 실제 (상장→BTC 고점+120일)',pb,fb.fillna(1.0),bx.index[0],pd.Timestamp('2026-02-03'),'실제'))
TESTS.append(('BITX 실제 (상장→지금, 하락장 포함)',pb,fb.fillna(1.0),bx.index[0],bx.index[-1],'실제'))
st=etf('SOLT'); d1=us_days(pd.date_range('2024-12-01',st.index[-1])); ps=und16('SOL',d1); fs=(st/st.shift(1)).reindex(d1)
TESTS.append(('SOLT 실제 (상장→지금)',ps,fs.fillna(1.0),st.index[0],st.index[-1],'실제'))

rows=[]; TRADES={}
for tn,p,f,a,z,kind in TESTS:
    for rn,kw in RULES.items():
        pos=pd.Series(1,p.index) if kw is None else rule(p,**kw)
        if kw is None: pos[:]=1
        eq,ex,ntr,mdd,T=backtest(f,pos,a,z,lag=0 if kw is None else LAG)
        rows.append(dict(시험=tn,규칙=rn,배수=eq.iloc[-1],최대낙폭=mdd,보유비율=ex,거래=ntr//2))
        TRADES[(tn,rn)]=(T,p,f)
D=pd.DataFrame(rows)
p_("== 1. 시험별 결과 (2배, 체결 1거래일 지연, 매매비용 편도 0.2%, 합성은 연 비용 20%)")
piv=D.pivot(index='규칙',columns='시험',values='배수').reindex(RULES.keys())
p_(piv.round(2).to_string())
cyc=[c for c in piv.columns if '합성' in c]
S=pd.DataFrame({'사이클6개 기하평균':np.exp(np.log(piv[cyc]).mean(axis=1)),'사이클6개 최저':piv[cyc].min(axis=1),
                '계속보유 이긴 사이클 수':(piv[cyc].values>piv.loc['계속 보유(바닥일 매수)',cyc].values).sum(axis=1),
                'BITX 실제':piv['BITX 실제 (상장→BTC 고점+120일)'],'SOLT 실제':piv['SOLT 실제 (상장→지금)'],
                '평균 최대낙폭':D[D.시험.isin(cyc)].groupby('규칙').최대낙폭.mean().reindex(RULES.keys()),
                '평균 보유비율':D[D.시험.isin(cyc)].groupby('규칙').보유비율.mean().reindex(RULES.keys()),
                '평균 거래수':D[D.시험.isin(cyc)].groupby('규칙').거래.mean().reindex(RULES.keys())})
p_("\n== 2. 요약 (합성 사이클 6개 + 실제 상품)"); p_(S.round(2).to_string())
D.to_csv(os.path.join(ROOT,'output/y_swing_results.csv'),index=False)

# ── 3. 바닥 뒤 상승·조정 리듬 (BTC 3사이클 + SOL·ETH): 선택 규칙의 보유 구간을 바닥 뒤 일수로 ──
SEL=sys.argv[1] if len(sys.argv)>1 else 'MA25 (2일 확인 매수·1일 이탈 매도)'
p_(f"\n== 3. 선택 규칙 [{SEL}]의 보유 구간 (바닥 뒤 일수, 2배 수익)")
CAL=[]
for tn,p,f,a,z,kind in TESTS:
    if '합성' not in tn and 'BITX 실제 (상장→BTC' not in tn: continue
    T,p,f=TRADES[(tn,SEL)]
    for e,x in T:
        # e: 수익을 처음 받는 날, x: 수익을 더 받지 않는 첫날 → 실제 매수는 e 전 거래일 종가, 매도는 x 전 거래일 종가
        ie=p.index.get_loc(e); ix=p.index.get_loc(x); eb=p.index[ie-1]; xs=p.index[ix-1]
        g=f.iloc[ie:ix].prod(); und_=p.iloc[ix-1]/p.iloc[ie-1]
        CAL.append(dict(시험=tn,매수=eb.date(),매도=xs.date(),바닥후_매수일=(eb-a).days,바닥후_매도일=(xs-a).days,보유일=(xs-eb).days,기초=und_-1,두배수익=g-1))
C=pd.DataFrame(CAL); p_(C.round(3).to_string(index=False))
C.to_csv(os.path.join(ROOT,'output/y_swing_trades.csv'),index=False)
# 큰 수익 거래(2배 +30% 이상)의 시기
big=C[C.두배수익>=0.3]
p_("\n큰 수익 거래(2배 +30% 이상)의 바닥 뒤 시기(일): "+'; '.join(f"{r.시험.split()[0]}{r.시험.split()[1]} {r.바닥후_매수일}~{r.바닥후_매도일}일 {r.두배수익:+.0%}" for r in big.itertuples()))

# ── 4. 바닥 뒤 월별 리듬: 사이클별 월간 수익과 규칙의 보유 비율 ──
p_("\n== 4. 바닥 뒤 개월별: 기초 월간 수익 중앙값과 '오른 사이클 비율', 선택 규칙의 평균 보유 비율 (BTC 3사이클 + ETH 2 + SOL 1)")
M=[]
for tn,p,f,a,z,kind in TESTS:
    if '합성' not in tn: continue
    T,_,_=TRADES[(tn,SEL)]; held=pd.Series(0,p.index)
    for e,x in T: held[e:x]=1
    for k in range(0,36):
        s_=a+pd.DateOffset(months=k); e_=a+pd.DateOffset(months=k+1)
        seg=p[s_:e_]
        if len(seg)<5: continue
        M.append(dict(시험=tn,개월=k+1,기초수익=seg.iloc[-1]/seg.iloc[0]-1,보유=held[s_:e_].mean()))
M=pd.DataFrame(M)
g=M.groupby('개월').agg(기초수익_중앙=('기초수익','median'),오른비율=('기초수익',lambda x:(x>0).mean()),보유비율=('보유','mean'),n=('기초수익','size'))
B0=pd.Timestamp('2026-12-04'); g['2026바닥기준_달']=[(B0+pd.DateOffset(months=k-1)).strftime('%Y-%m') for k in g.index]
p_(g.round(2).to_string())
M.to_csv(os.path.join(ROOT,'output/y_month_rhythm.csv'),index=False)
open(os.path.join(ROOT,'output/y_swing.txt'),'w').write('\n'.join(OUT)+'\n')

# ── 5. 국면별: 바닥 뒤 일수 구간마다 기초·2배 보유·MA25 2배 수익 (반감기 정렬: 바닥→반감기 513~542일, 2026 바닥→2028-04 약 500일) ──
PH=[('① 첫 반사 반등',0,120),('② 첫 조정·횡보',120,300),('③ 반감기 전 상승',300,500),('④ 반감기 뒤 조정',500,660),
    ('⑤ 본 상승',660,850),('⑥ 마지막 상승·사이클 고점',850,1080),('⑦ 고점 뒤',1080,1200)]
MA25='MA25 (2일 확인 매수·1일 이탈 매도)'
p_("\n== 5. 국면별 수익 (합성 사이클 6개 중앙값 / 오른 사이클 수) — 2026-12-04 바닥에 대입한 달력")
rows=[]
for tn,p,f,a,z,kind in TESTS:
    if '합성' not in tn: continue
    pos=rule(p); held=pos.shift(LAG+1).fillna(0); g=(1+held*(f-1))*(1-TC*held.diff().abs().fillna(0))
    for nm,d0_,d1_ in PH:
        s_,e_=a+pd.Timedelta(days=d0_),a+pd.Timedelta(days=d1_)
        seg=p[s_:e_]
        if len(seg)<10: continue
        rows.append(dict(국면=nm,시험=tn,기초=seg.iloc[-1]/seg.iloc[0]-1,보유2배=f[s_:e_].iloc[1:].prod()-1,MA25_2배=g[s_:e_].iloc[1:].prod()-1,MA25보유비율=held[s_:e_].mean()))
P=pd.DataFrame(rows)
agg=P.groupby('국면',sort=False).agg(기초_중앙=('기초','median'),기초_오른수=('기초',lambda x:f"{(x>0).sum()}/{len(x)}"),
     보유2배_중앙=('보유2배','median'),MA25_2배_중앙=('MA25_2배','median'),MA25가_보유보다_나은수=('MA25_2배',lambda x:0),MA25보유비율=('MA25보유비율','mean'))
agg['MA25가_보유보다_나은수']=[f"{(P[P.국면==k].MA25_2배>P[P.국면==k].보유2배).sum()}/{(P.국면==k).sum()}" for k in agg.index]
B0=pd.Timestamp('2026-12-04')
agg['2026 바닥 대입']=[f"{(B0+pd.Timedelta(days=d0_)).strftime('%Y-%m')} ~ {(B0+pd.Timedelta(days=d1_)).strftime('%Y-%m')}" for _,d0_,d1_ in PH if _ in agg.index]
p_(agg.round(2).to_string())
p_("\n국면별 사이클 값(기초 수익):"); p_(P.pivot(index='국면',columns='시험',values='기초').reindex([x[0] for x in PH]).round(2).to_string())
P.to_csv(os.path.join(ROOT,'output/y_phase.csv'),index=False)

# ── 6. 체결 지연·비용 민감도 (MA25, 합성 사이클 6개 기하평균) ──
p_("\n== 6. MA25 민감도 (합성 사이클 6개 기하평균 / 계속보유 이긴 수)")
for lag in [0,1,2]:
    for cost in [0.10,0.20,0.35]:
        ms=[]; wins=0
        for nm,s,a,z in WIN:
            p=sess(s.dropna()); dt=p.index.to_series().diff().dt.days.fillna(0); r=p.pct_change().fillna(0)
            f=(1+2*r).clip(lower=0)*np.exp(-cost*dt/365); a_,z_=pd.Timestamp(a),pd.Timestamp(z)+pd.Timedelta(days=120)
            m=backtest(f,rule(p),a_,z_,lag=lag)[0].iloc[-1]; h=f[a_:z_].iloc[1:].prod(); ms.append(m); wins+=m>h
        p_(f"   지연 {lag}일, 비용 연 {cost:.0%}: 기하평균 ×{np.exp(np.mean(np.log(ms))):.1f}, 계속보유 이긴 사이클 {wins}/6")

# ── 7. SOLT 신호를 무엇으로: SOL 자신 vs BTC vs 둘 다 ──
p_("\n== 7. SOL 2배 신호 비교 (SOL 2022 사이클 합성 · SOLT 실제)")
bs=sess(btc.dropna())
for tn,p,f,a,z,kind in TESTS:
    if not (tn.startswith('SOL 2022') or tn.startswith('SOLT')): continue
    b_=bs.reindex(p.index).ffill() if kind=='합성' else und16('BTC',p.index)
    sp=rule(p); sb=rule(b_); both=(sp&sb).astype(int); either=(sp|sb).astype(int)
    out=[]
    for lab,s_ in [('SOL MA25',sp),('BTC MA25',sb),('둘 다 위일 때만',both),('하나라도 위',either)]:
        out.append(f"{lab} ×{backtest(f,s_,a,z)[0].iloc[-1]:.2f}")
    p_(f"   {tn}: "+', '.join(out))

# ── 8. 지금 SOL 위치 (12/04 16:00 ET 기준 25거래일 평균) ──
dd=us_days(pd.date_range('2026-09-01','2026-12-04')); s16=und16('SOL',dd); ma=s16.rolling(25).mean()
p_(f"\n== 8. 지금: SOL 16:00 ET {s16.index[-1].date()} ${s16.iloc[-1]:.2f}, 25거래일 평균 ${ma.iloc[-1]:.2f} (평균 대비 {s16.iloc[-1]/ma.iloc[-1]-1:+.1%})")
last24=s16.iloc[-24:]
for lvl in [56,60,65]:
    # SOL이 앞으로 lvl에서 횡보하면 MA25가 lvl에 얼마나 다가오나 (k거래일 뒤)
    for k in [5,10,15]:
        seq=pd.concat([s16,pd.Series([lvl]*k)]).reset_index(drop=True); m_=seq.rolling(25).mean().iloc[-1]
        p_(f"   SOL이 ${lvl}에 {k}거래일 머물면 25일 평균 ${m_:.2f}") if k in (5,10,15) and lvl==56 else None
open(os.path.join(ROOT,'output/y_swing.txt'),'w').write('\n'.join(OUT)+'\n')

# ── 9. 부분 익절 변형: MA25 보유 중 한 거래가 2배 기준 +X%가 되면 절반만 익절, 나머지는 MA25 이탈까지 ──
def rule_w(p, n=25, conf=2, tp=1.0, keep=0.5):
    v=p.values; ma=p.rolling(n).mean().values; r=p.pct_change().fillna(0).values
    w=np.zeros(len(v)); inpos=False; cnt=0; nav=1.0; cut=False
    for i in range(len(v)):
        if np.isnan(ma[i]): continue
        above=v[i]>ma[i]
        if inpos:
            nav*=1+2*r[i]
            if not above: inpos=False; cnt=0
            elif not cut and nav>=1+tp: cut=True
        else:
            cnt=cnt+1 if above else 0
            if cnt>=conf: inpos=True; nav=1.0; cut=False; cnt=0
        w[i]=(keep if cut else 1.0) if inpos else 0.0
    return pd.Series(w,p.index)
def backtest_w(f,w,start,end,lag=LAG,tc=TC):
    held=w.shift(lag+1).fillna(0)[start:end]; f=f[start:end]; held.iloc[0]=0
    g=(1+held*(f-1))*(1-tc*held.diff().abs().fillna(0)); eq=g.cumprod(); return eq.iloc[-1],(eq/eq.cummax()-1).min()
p_("\n== 9. 부분 익절 변형 (MA25 + 한 거래가 2배 기준 +X%면 절반 익절)")
for tp in [0.5,1.0,2.0]:
    res={}
    for tn,p,f,a,z,kind in TESTS: res[tn]=backtest_w(f,rule_w(p,tp=tp),a,z)[0]
    cyc=[k for k in res if '합성' in k]; geo=np.exp(np.mean(np.log([res[k] for k in cyc])))
    p_(f"   +{tp:.0%}에서 절반: 사이클6개 기하평균 ×{geo:.1f}, 최저 ×{min(res[k] for k in cyc):.2f}, BITX 실제 ×{res['BITX 실제 (상장→BTC 고점+120일)']:.2f}, SOLT 실제 ×{res['SOLT 실제 (상장→지금)']:.2f} | "+', '.join(f"{k.split(' 합성')[0]} ×{res[k]:.1f}" for k in cyc))
open(os.path.join(ROOT,'output/y_swing.txt'),'w').write('\n'.join(OUT)+'\n')
