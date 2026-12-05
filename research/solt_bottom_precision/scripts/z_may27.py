# Z. 2026-12-04 바닥 가정, 2027-05-28(5월 마지막 거래일)까지만 SOLT를 MA25 규칙으로 매매하면?
#   - 과거 BTC 바닥(2015·2018·2022)에서 같은 175일 동안 여러 코인에 같은 규칙을 적용 (합성 2배)
#   - "바닥이 아니었던" 저점에서 시작한 경우 (가짜 바닥)
#   - 실제 2배 ETF(SOLT·ETHU·BITX)의 2025-04 급락 뒤 175일
#   - 바닥 뒤 날짜별 보유 비율 → 2026-12 ~ 2027-05 달력
#   - 지금 SOL 위치와 첫 매수 조건
import sys, os, numpy as np, pandas as pd
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.join(HERE,'..')
sys.path.insert(0,os.path.join(HERE,'../../solt_strategy_after_btc_bottom'))
from lib import sess, sol, btc, cm, us_days
pd.set_option('display.width',250); pd.set_option('display.max_rows',500)
OUT=[]
def p_(*a):
    s=' '.join(str(x) for x in a); print(s); OUT.append(s)
TC=0.002; H=175                                   # 2026-12-04 → 2027-05-28 = 175일
B26=pd.Timestamp('2026-12-04'); END26=pd.Timestamp('2027-05-28')

def rule(p, n=25, conf=2):
    v=p.values; ma=p.rolling(n).mean().values; pos=np.zeros(len(v),int); inpos=False; cnt=0
    for i in range(len(v)):
        if np.isnan(ma[i]): continue
        above=v[i]>ma[i]
        if inpos:
            if not above: inpos=False; cnt=0
        else:
            cnt=cnt+1 if above else 0
            if cnt>=conf: inpos=True; cnt=0
        pos[i]=int(inpos)
    return pd.Series(pos,p.index)
def backtest(f, pos, start, end, lag=1, tc=TC):
    held=pos.shift(lag+1).fillna(0)[start:end].copy(); f=f[start:end]
    held.iloc[0]=0; held.iloc[-1]=0                          # 기한 마지막 날에는 정리
    tr=held.diff().abs().fillna(0); g=(1+held*(f-1))*(1-tc*tr); eq=g.cumprod()
    T=[]; ent=None
    for t,h,hp in zip(held.index,held.values,held.shift(1).fillna(0).values):
        if h==1 and hp==0: ent=t
        if h==0 and hp==1 and ent is not None:       # 실제 매수 = 수익을 처음 받는 날의 전 거래일 종가, 매도 = 수익을 더 받지 않는 첫날의 전 거래일 종가
            eb=eq.index[eq.index.get_loc(ent)-1]; xs=eq.index[eq.index.get_loc(t)-1]
            T.append((eb,xs,eq[t]/eq[eb]-1)); ent=None
    return eq, held, T
def synth(s, cost):
    p=sess(s.dropna()); dt=p.index.to_series().diff().dt.days.fillna(0); r=p.pct_change().fillna(0)
    return p, (1+2*r).clip(lower=0)*np.exp(-cost*dt/365)

SER={'BTC':btc,'SOL':sol}
for c in cm.columns:
    if c not in ('btc','sol'): SER[c.upper()]=cm[c]
def run_set(starts, cost=0.20, lag=1, min_hist=60):
    rows=[]; HELD={}
    for tag,b in starts:
        b=pd.Timestamp(b)
        for nm,s in SER.items():
            s=s.dropna()
            if len(s)==0 or s.index[0]>b-pd.Timedelta(days=min_hist) or s.index[-1]<b+pd.Timedelta(days=H): continue
            if (s[b-pd.Timedelta(days=5):b]<=0).any(): continue
            p,f=synth(s,cost); a=p.index[p.index.searchsorted(b)]; z=p.index[p.index.searchsorted(b+pd.Timedelta(days=H),side='right')-1]
            eq,held,T=backtest(f,rule(p),a,z,lag=lag)
            hold=f[a:z].iloc[1:].prod(); und=p[z]/p[a]
            path=p[a:z]/p[a]
            rows.append(dict(시작=tag,코인=nm,시작일=a.date(),기초=und,기초최저=path.min(),기초최고=path.max(),
                             계속보유2배=hold,규칙2배=eq.iloc[-1],규칙최대낙폭=(eq/eq.cummax()-1).min(),보유비율=held.mean(),거래수=len(T),
                             구간=' / '.join(f"{(x-a).days}~{(y-a).days}일 {r_:+.0%}" for x,y,r_ in T)))
            hd=held.copy(); hd.index=(hd.index-a).days; HELD[(tag,nm)]=(hd,path.set_axis((path.index-a).days))
    return pd.DataFrame(rows), HELD
def wq(x,w,q):
    o=np.argsort(x); x=np.asarray(x)[o]; w=np.asarray(w)[o]; c=np.cumsum(w)/w.sum(); return x[np.searchsorted(c,q)]
def summarize(R, label):
    w=1/R.groupby('시작').코인.transform('count')            # 사이클마다 같은 무게
    lr=np.log(R.규칙2배); lh=np.log(R.계속보유2배)
    p_(f"   [{label}] 표본 {len(R)}개 ({R.시작.nunique()}개 시작점, 시작점마다 같은 무게)")
    p_(f"     규칙 2배:   중앙 ×{np.exp(wq(lr,w,.5)):.2f}  (하위25% ×{np.exp(wq(lr,w,.25)):.2f} ~ 상위25% ×{np.exp(wq(lr,w,.75)):.2f}), 최저 ×{R.규칙2배.min():.2f}, 최고 ×{R.규칙2배.max():.2f}, 손실 확률 {(w*(R.규칙2배<1)).sum()/w.sum():.0%}")
    p_(f"     계속 보유:  중앙 ×{np.exp(wq(lh,w,.5)):.2f}  (하위25% ×{np.exp(wq(lh,w,.25)):.2f} ~ 상위25% ×{np.exp(wq(lh,w,.75)):.2f}), 최저 ×{R.계속보유2배.min():.2f}, 최고 ×{R.계속보유2배.max():.2f}, 손실 확률 {(w*(R.계속보유2배<1)).sum()/w.sum():.0%}")
    p_(f"     규칙이 계속 보유보다 나은 비율 {(w*(R.규칙2배>R.계속보유2배)).sum()/w.sum():.0%}, 규칙 평균 최대낙폭 {np.average(R.규칙최대낙폭,weights=w):+.0%}, 평균 보유비율 {np.average(R.보유비율,weights=w):.0%}, 평균 거래 {np.average(R.거래수,weights=w):.1f}번")

BOT=[('BTC 2015 바닥','2015-01-14'),('BTC 2018 바닥','2018-12-15'),('BTC 2022 바닥','2022-11-21')]
FAKE=[('가짜 바닥 2014-04','2014-04-10'),('가짜 바닥 2018-02','2018-02-06'),('가짜 바닥 2018-06','2018-06-29'),('가짜 바닥 2022-06','2022-06-18')]

p_(f"== 1. 진짜 바닥에서 시작: BTC 바닥일부터 {H}일 (= 2026-12-04 → 2027-05-28) 동안 MA25 규칙 (2배 합성, 연 비용 20%, 체결 1거래일 지연)")
R,HELD=run_set(BOT); R.to_csv(os.path.join(ROOT,'output/z_may27_bottom.csv'),index=False)
p_(R.drop(columns='구간').round(2).to_string(index=False))
p_("\n   코인별 보유 구간 (바닥 뒤 일수, 2배 수익)")
for r in R.itertuples(): p_(f"   {r.시작} {r.코인:5s}: {r.구간}")
p_(""); summarize(R,'전체')
summarize(R[~R.코인.isin(['BTC','ETH'])],'알트만 (BTC·ETH 제외)')
p_("   시작점별 중앙 (규칙 2배 / 계속 보유 2배 / 기초):")
for t,g in R.groupby('시작',sort=False): p_(f"     {t}: 규칙 ×{g.규칙2배.median():.2f} / 보유 ×{g.계속보유2배.median():.2f} / 기초 ×{g.기초.median():.2f}  (코인 {len(g)}개, 규칙 손실 {int((g.규칙2배<1).sum())}개)")
s22=R[(R.시작=='BTC 2022 바닥')&(R.코인=='SOL')].iloc[0]
p_(f"   SOL 2022 (가장 가까운 선례): 기초 ×{s22.기초:.2f} (중간 최저 ×{s22.기초최저:.2f}), 규칙 ×{s22.규칙2배:.2f}, 계속 보유 ×{s22.계속보유2배:.2f}")

p_("\n== 2. 민감도 (진짜 바닥, 전체 표본 중앙)")
for cost in [0.10,0.20,0.35]:
    for lag in [0,1]:
        Rx,_=run_set(BOT,cost=cost,lag=lag); w=1/Rx.groupby('시작').코인.transform('count')
        p_(f"   비용 연 {cost:.0%}, 지연 {lag}일: 규칙 중앙 ×{np.exp(wq(np.log(Rx.규칙2배),w,.5)):.2f} (하위25% ×{np.exp(wq(np.log(Rx.규칙2배),w,.25)):.2f}), 계속 보유 중앙 ×{np.exp(wq(np.log(Rx.계속보유2배),w,.5)):.2f}")

p_(f"\n== 3. 가짜 바닥에서 시작 (그 뒤 더 내려간 저점): 같은 {H}일")
F,_=run_set(FAKE); F.to_csv(os.path.join(ROOT,'output/z_may27_fake.csv'),index=False)
p_(F.drop(columns='구간').round(2).to_string(index=False)); p_(""); summarize(F,'가짜 바닥')
for t,g in F.groupby('시작',sort=False): p_(f"     {t}: 규칙 ×{g.규칙2배.median():.2f} / 보유 ×{g.계속보유2배.median():.2f} / 기초 ×{g.기초.median():.2f}  (코인 {len(g)}개)")

# ── 4. 실제 2배 ETF: 2025-04-08 급락 저점 뒤 175일 ──
p_(f"\n== 4. 실제 2배 ETF: 2025-04-08 급락 저점부터 {H}일 (신호는 기초 16:00 ET, 실제 ETF 배당 반영 종가)")
def und16(asset,dates):
    m=pd.read_parquet(os.path.join(ROOT,f'data/{asset}USDT_1m.parquet')); c=(m.set_index('ts') if 'ts' in m else m).c
    t=pd.DatetimeIndex([pd.Timestamp(d).tz_localize('America/New_York')+pd.Timedelta(hours=16) for d in dates]).tz_convert('UTC')
    return pd.Series(c.asof(t).values,index=pd.DatetimeIndex(dates))
for sym,a_ in [('SOLT','SOL'),('ETHU','ETH'),('BITX','BTC')]:
    e=pd.read_csv(os.path.join(ROOT,f'data/etf/YF_{sym}_adj.csv'),parse_dates=['date']).set_index('date').adj
    d0=us_days(pd.date_range('2024-12-01','2026-12-04')); u=und16(a_,d0); fe=(e/e.shift(1)).reindex(d0).fillna(1.0)
    a=pd.Timestamp('2025-04-08'); z=d0[d0.searchsorted(a+pd.Timedelta(days=H),side='right')-1]
    eq,held,T=backtest(fe,rule(u),a,z)
    p_(f"   {sym}: {a.date()}→{z.date()} 기초 ×{u[z]/u[a]:.2f}, 계속 보유 ×{e[z]/e[a]:.2f}, 규칙 ×{eq.iloc[-1]:.2f}  | "+' / '.join(f"{x.date()}~{y.date()} {r_:+.0%}" for x,y,r_ in T))

# ── 5. 달력: 바닥 뒤 날짜별 '규칙상 보유 중'인 비율 (진짜 바닥 표본, 시작점마다 같은 무게) ──
p_("\n== 5. 2026-12-04 바닥에 대입한 보유 달력 (진짜 바닥 표본에서 그 기간 규칙상 보유 중이던 비율, 기초 수익 중앙)")
days=np.arange(0,H+1); M=[]; P=[]; W=[]
for (tag,nm),(hd,path) in HELD.items():
    M.append(hd.reindex(days,method='ffill').fillna(0).values); P.append(path.reindex(days,method='ffill').values); W.append(1/(R.시작==tag).sum())
M=np.array(M); P=np.array(P); W=np.array(W)
share=(M*W[:,None]).sum(0)/W.sum()
cal=pd.Series(share,index=[B26+pd.Timedelta(days=int(d)) for d in days])
per=pd.date_range('2026-12-01','2027-06-01',freq='SMS')
rows=[]
for a,z in zip(per[:-1],per[1:]):
    s=cal[a:z-pd.Timedelta(days=1)]
    if len(s)==0: continue
    da=max((a-B26).days,0); dz=min((z-B26).days-1,H)
    seg=np.log(P[:,dz]/P[:,da]); medr=np.exp(wq(seg,W,.5))-1; up=(W*(seg>0)).sum()/W.sum()   # 시작점마다 같은 무게
    rows.append(dict(기간=f"{a:%Y-%m-%d}~{(z-pd.Timedelta(days=1)):%m-%d}",보유비율=s.mean(),기초수익중앙=medr,오른비율=up))
CAL=pd.DataFrame(rows); p_(CAL.round(2).to_string(index=False)); CAL.to_csv(os.path.join(ROOT,'output/z_may27_calendar.csv'),index=False)
np.save(os.path.join(ROOT,'output/z_may27_share.npy'),np.vstack([days,share,np.median(P,0),np.quantile(P,.25,0),np.quantile(P,.75,0)]))

# ── 6. 지금 위치와 첫 매수 조건 ──
d0=us_days(pd.date_range('2026-09-01','2026-12-04')); s16=und16('SOL',d0).dropna()
ma=s16.rolling(25).mean()
m1=pd.read_parquet(os.path.join(ROOT,'data/SOLUSDT_1m.parquet')); now=m1.c.iloc[-1]; nowt=m1.ts.iloc[-1]
p_(f"\n== 6. 지금: SOL {nowt:%Y-%m-%d %H:%M} UTC ${now:.2f} / 12-04 16:00 ET 종가 ${s16.iloc[-1]:.2f}, 25거래일 평균 ${ma.iloc[-1]:.2f}")
fut=us_days(pd.date_range('2026-12-07','2027-01-29'))
fut=fut[~fut.isin([pd.Timestamp('2026-12-25'),pd.Timestamp('2027-01-01'),pd.Timestamp('2027-01-18')])]
p_("   '평균 위' 조건: 그날 SOL 종가 > 직전 24거래일 종가 평균. SOL이 그 전날까지 $L에 머물렀다고 할 때 그날 넘어야 할 가격:")
for L in [52,57,62]:
    seq=list(s16.values); line=[]
    for t in fut:
        thr=np.mean(seq[-24:]); line.append((t,thr)); seq.append(L)
    p_(f"   ${L} 횡보 가정: "+', '.join(f"{t:%m/%d} ${thr:.1f}" for t,thr in line[::5]))
    # $L에 머물다가 +5% / +10% 반등해 이틀 버티면 언제부터 매수 신호가 되나
    for up in [0.05,0.10]:
        hit=None
        for k in range(len(fut)-1):
            seq=list(s16.values)+[L]*k; ok=True
            for j in range(2):
                thr=np.mean(seq[-24:]); px=L*(1+up)
                if not px>thr: ok=False; break
                seq.append(px)
            if ok: hit=fut[k+1]; break
        p_(f"      → ${L}에 머물다 +{up:.0%}(${L*(1+up):.1f}) 반등을 이틀 지키면 매수 신호가 나는 첫날: {hit.date() if hit is not None else '1월 말까지 없음'}")

# ── 7. 바닥 확신을 얼마나 반영할까: 전략 비교 ──
#  A 계속 보유(바닥일 종가 매수)  B MA25 규칙만  C 바닥 매수 + 첫 상승 뒤부터 규칙 (BTC가 바닥 종가 아래로 마감하면 즉시 규칙으로)
#  D 절반 계속 보유 + 절반 규칙
def sim(p,f,bt,a,z,mode,lag=1,tc=TC):
    idx=p[a:z].index; ma=p.rolling(25).mean(); bstop=bt.asof(a)
    sig=[]; st='B' if mode=='C' else 'R'; conf=False; cnt=0; inpos=False
    for t in idx:
        above=p[t]>ma[t]
        if st=='B':
            b_=bt.asof(t)
            if b_<bstop*0.999: st='R'; inpos=False; cnt=0; sig.append(0); continue
            cnt=cnt+1 if above else 0
            if cnt>=2: conf=True
            if conf and not above: st='R'; inpos=False; cnt=0; sig.append(0); continue
            sig.append(1); continue
        if inpos:
            if not above: inpos=False; cnt=0
        else:
            cnt=cnt+1 if above else 0
            if cnt>=2: inpos=True; cnt=0
        sig.append(int(inpos))
    sig=pd.Series(sig,idx); init=1 if mode=='C' else 0
    held=sig.shift(lag+1); held.iloc[:lag+1]=init; held.iloc[0]=0; held.iloc[-1]=0
    if mode=='C': held.iloc[1:lag+1+1]=1
    tr=held.diff().abs().fillna(0); tr.iloc[1]=tr.iloc[1] if mode!='C' else 1
    g=(1+held*(f[idx]-1))*(1-tc*tr); return g.cumprod().iloc[-1]
btc_s=sess(btc.dropna())
def compare(starts,label):
    rows=[]
    for tag,b in starts:
        b=pd.Timestamp(b)
        for nm,s_ in SER.items():
            s_=s_.dropna()
            if len(s_)==0 or s_.index[0]>b-pd.Timedelta(days=60) or s_.index[-1]<b+pd.Timedelta(days=H): continue
            if (s_[b-pd.Timedelta(days=5):b]<=0).any(): continue
            p,f=synth(s_,0.20); a=p.index[p.index.searchsorted(b)]; z=p.index[p.index.searchsorted(b+pd.Timedelta(days=H),side='right')-1]
            A=f[a:z].iloc[1:].prod(); Bm=backtest(f,rule(p),a,z)[0].iloc[-1]; C=sim(p,f,btc_s,a,z,'C')   # B는 1절과 같은 계산
            rows.append(dict(시작=tag,코인=nm,A=A,B=Bm,C=C,D=0.5*A+0.5*Bm))
    X=pd.DataFrame(rows); w=1/X.groupby('시작').코인.transform('count')
    p_(f"   [{label}] 표본 {len(X)}개")
    for k,lab in [('A','A 계속 보유'),('B','B MA25 규칙만'),('C','C 바닥 매수 → 첫 상승 뒤 규칙 (+BTC 바닥 이탈 시 정리)'),('D','D 절반 보유 + 절반 규칙')]:
        lx=np.log(X[k].clip(lower=1e-6))
        p_(f"     {lab:42s} 중앙 ×{np.exp(wq(lx,w,.5)):.2f}  하위25% ×{np.exp(wq(lx,w,.25)):.2f}  상위25% ×{np.exp(wq(lx,w,.75)):.2f}  손실확률 {(w*(X[k]<1)).sum()/w.sum():.0%}  반토막 이하 {(w*(X[k]<0.5)).sum()/w.sum():.0%}")
    return X
p_("\n== 7. 전략 비교: 2027-05 말까지 (175일), 2배 합성, 연 비용 20%, 체결 1거래일 지연")
XT=compare(BOT,'진짜 바닥'); XF=compare(FAKE,'가짜 바닥')
for t,g in XT.groupby('시작',sort=False): p_(f"     진짜 {t}: A ×{g.A.median():.2f} B ×{g.B.median():.2f} C ×{g.C.median():.2f}")
for t,g in XF.groupby('시작',sort=False): p_(f"     {t}: A ×{g.A.median():.2f} B ×{g.B.median():.2f} C ×{g.C.median():.2f}")
for nm in ['SOL']:
    r_=XT[XT.코인==nm]; p_(f"     SOL 2022 바닥: A ×{r_.A.iloc[0]:.2f} B ×{r_.B.iloc[0]:.2f} C ×{r_.C.iloc[0]:.2f}")
    r_=XF[XF.코인==nm]; p_(f"     SOL 2022-06 가짜 바닥: A ×{r_.A.iloc[0]:.2f} B ×{r_.B.iloc[0]:.2f} C ×{r_.C.iloc[0]:.2f}")
pd.concat([XT.assign(구분='진짜'),XF.assign(구분='가짜')]).to_csv(os.path.join(ROOT,'output/z_may27_strategies.csv'),index=False)
open(os.path.join(ROOT,'output/z_may27.txt'),'w').write('\n'.join(OUT)+'\n')
