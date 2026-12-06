# AB. BTC 바닥 뒤 "첫 중간 고점"은 정확히 며칠째였나, 2배(SOLT형)는 언제 팔아야 덜 녹았나
#   - 과거 BTC 바닥(2015·2018·2022)부터 365일, 여러 코인의 기초 가격과 합성 2배(연 20% 비용, 미국 거래일 종가)
#   - 2배의 첫해 최고점 날짜·배수, 2배가 고점에서 40% 이상 녹기 직전 고점(첫 "녹는 고점")
#   - 날짜를 정해 팔았다면(60~365일째) 2배가 얼마였나 → 사이클 같은 가중 중앙값
#   - 고점 뒤 계속 들고 있었다면 얼마나 녹았나
import sys, os, numpy as np, pandas as pd
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.join(HERE,'..')
sys.path.insert(0,os.path.join(HERE,'../../solt_strategy_after_btc_bottom'))
from lib import sess, sol, btc, cm
pd.set_option('display.width',250); pd.set_option('display.max_rows',500)
OUT=[]
def p_(*a):
    s=' '.join(str(x) for x in a); print(s); OUT.append(s)
COST=0.20; B26=pd.Timestamp('2026-12-04'); H=365
BOT=[('2015','2015-01-14'),('2018','2018-12-15'),('2022','2022-11-21')]
SER={'BTC':btc,'SOL':sol}
for c in cm.columns:
    if c not in ('btc','sol'): SER[c.upper()]=cm[c]
def synth(s):
    p=sess(s.dropna()); dt=p.index.to_series().diff().dt.days.fillna(0); r=p.pct_change().fillna(0)
    return p,(1+2*r).clip(lower=0)*np.exp(-COST*dt/365)
def wq(x,w,q):
    i=np.argsort(x); x=np.asarray(x)[i]; w=np.asarray(w)[i]; c=np.cumsum(w)/w.sum(); return x[np.searchsorted(c,q)]
DAYS=[60,75,90,105,120,150,180,210,240,270,300,365]
ROWS=[]; PATHS={}
for cyc,b in BOT:
    b=pd.Timestamp(b)
    for nm,s in SER.items():
        s=s.dropna()
        if len(s)==0 or s.index[0]>b-pd.Timedelta(days=60) or s.index[-1]<b+pd.Timedelta(days=H): continue
        if (s[b-pd.Timedelta(days=5):b]<=0).any(): continue
        p,f=synth(s); a=p.index[p.index.searchsorted(b)]; z=p.index[p.index.searchsorted(b+pd.Timedelta(days=H),side='right')-1]
        U=p[a:z]/p[a]; E=f[a:z].copy(); E.iloc[0]=1; E=E.cumprod(); d=(E.index-a).days
        PATHS[(cyc,nm)]=(U,E)
        im=E.values.argmax()
        # 첫 "녹는 고점": 2배가 1.5배 이상 오른 뒤 고점에서 40% 이상 빠지기 전의 고점
        M=0; Md=None; melt=None
        for t,v in E.items():
            if v>M: M,Md=v,t
            if M>=1.5 and v<=M*0.6: melt=(Md,M); break
        row=dict(사이클=cyc,코인=nm,
                 기초_첫해최고일=int((U.idxmax()-a).days),기초_첫해최고=U.max(),
                 두배_첫해최고일=int(d[im]),두배_첫해최고=E.iloc[im],
                 녹는고점일=(int((melt[0]-a).days) if melt else np.nan),녹는고점=(melt[1] if melt else np.nan),
                 두배_365일=E.iloc[-1],기초_365일=U.iloc[-1])
        for D in DAYS:
            t=E.index[E.index.searchsorted(a+pd.Timedelta(days=D),side='right')-1]; row[f'd{D}']=E[t]
        ROWS.append(row)
R=pd.DataFrame(ROWS)
n=R.groupby('사이클').코인.transform('count'); R['w']=1/n
R.to_csv(os.path.join(ROOT,'output/ab_mid_peak.csv'),index=False)

p_("== 1. 코인별: 기초·2배의 첫해 최고점, 첫 녹는 고점 (바닥 뒤 일수)")
show=R[['사이클','코인','기초_첫해최고일','기초_첫해최고','두배_첫해최고일','두배_첫해최고','녹는고점일','녹는고점','두배_365일','d90','d120','d180','d240']]
p_(show.round(2).to_string(index=False))

p_("\n== 2. BTC·ETH·SOL만")
p_(show[show.코인.isin(['BTC','ETH','SOL'])].round(2).to_string(index=False))

p_("\n== 3. 날짜를 정해 팔았다면 2배 배수 (사이클 같은 가중)")
for D in DAYS:
    x=R[f'd{D}'].values; w=R.w.values
    p_(f"  {D:3d}일째 ({(B26+pd.Timedelta(days=D)).date()}) 중앙 ×{wq(x,w,.5):.2f}  하위25% ×{wq(x,w,.25):.2f}  상위25% ×{wq(x,w,.75):.2f}  1배 미만 {w[x<1].sum()/w.sum():.0%}   "
       +'  '.join(f"{c} ×{R[R.사이클==c][f'd{D}'].median():.2f}" for c,_ in BOT))

p_("\n== 4. 2배 첫해 최고일 분포 (사이클 같은 가중)")
x=R.두배_첫해최고일.values; w=R.w.values
p_(f"  중앙 {wq(x,w,.5)}일  하위25% {wq(x,w,.25)}일  상위25% {wq(x,w,.75)}일")
for c,_ in BOT:
    r=R[R.사이클==c]; p_(f"  {c}: 중앙 {r.두배_첫해최고일.median():.0f}일, 범위 {r.두배_첫해최고일.min()}~{r.두배_첫해최고일.max()}일, n={len(r)}")
x=R.녹는고점일.dropna(); w2=R.loc[x.index,'w']
p_(f"  첫 녹는 고점: 중앙 {wq(x.values,w2.values,.5):.0f}일  하위25% {wq(x.values,w2.values,.25):.0f}일  상위25% {wq(x.values,w2.values,.75):.0f}일  (해당 {w2.sum()/R.w.sum():.0%})")
for c,_ in BOT:
    r=R[R.사이클==c]; p_(f"  {c}: 첫 녹는 고점 중앙 {r.녹는고점일.median():.0f}일, 배수 중앙 ×{r.녹는고점.median():.2f}, 없음 {r.녹는고점.isna().sum()}/{len(r)}")

p_("\n== 5. 녹는 정도: 기초가 같은 값으로 돌아와도 2배는 얼마? (SOL 2022)")
U,E=PATHS[('2022','SOL')]; a=U.index[0]
for d0,d1 in [(60,91),(91,236),(60,236),(91,294)]:
    t0=U.index[U.index.searchsorted(a+pd.Timedelta(days=d0))]; t1=U.index[U.index.searchsorted(a+pd.Timedelta(days=d1))]
    p_(f"  {t0.date()}({d0}일) 기초 ×{U[t0]:.2f} 2배 ×{E[t0]:.2f}  →  {t1.date()}({d1}일) 기초 ×{U[t1]:.2f} 2배 ×{E[t1]:.2f}  | 기초 {U[t1]/U[t0]-1:+.0%}, 2배 {E[t1]/E[t0]-1:+.0%}, 단순 2배라면 {2*(U[t1]/U[t0]-1):+.0%}")
p_("  SOL 2022 2배 경로 (월별)")
for D in range(0,366,15):
    t=E.index[E.index.searchsorted(a+pd.Timedelta(days=D),side='right')-1]
    p_(f"    {D:3d}일 {t.date()} → 2026대입 {(B26+pd.Timedelta(days=D)).date()}  SOL ${U[t]*sess(sol.dropna())[a]:6.2f} 기초 ×{U[t]:.2f}  2배 ×{E[t]:.2f}  고점대비 {E[t]/E[:t].max()-1:+.0%}")

p_("\n== 6. 2배가 첫해 최고점 이후 계속 들고 있었다면 (최고점 대비)")
for _,r in R.iterrows():
    U,E=PATHS[(r.사이클,r.코인)]; im=E.values.argmax(); after=E.iloc[im:]
    r_dd=(after.min()/after.iloc[0]-1)
    R.loc[_,'최고후_최저']=r_dd; R.loc[_,'최고후_365일']=E.iloc[-1]/E.iloc[im]-1
x=R.최고후_최저.values; w=R.w.values
p_(f"  첫해 최고점 뒤 1년 안 최저: 중앙 {wq(x,w,.5):+.0%}  (하위25% {wq(x,w,.25):+.0%}, 상위25% {wq(x,w,.75):+.0%})")

p_("\n== 7. 기계적으로 중간 고점에서 내리는 방법 비교 (바닥일 종가 매수, 신호 다음 거래일 종가 매도, 365일 안)")
def trail(E,th,arm=1.3):
    M=1; armed=False
    for i,(t,v) in enumerate(E.items()):
        M=max(M,v); armed=armed or M>=arm
        if armed and v<=M*(1-th):
            j=min(i+1,len(E)-1); return E.iloc[j], int((E.index[j]-E.index[0]).days)
    return E.iloc[-1], int((E.index[-1]-E.index[0]).days)
def fixed(E,D):
    a=E.index[0]; t=E.index[E.index.searchsorted(a+pd.Timedelta(days=D),side='right')-1]; return E[t]
ST={}
for _,r in R.iterrows():
    U,E=PATHS[(r.사이클,r.코인)]
    ST.setdefault('첫해 최고점에서 매도 (사후에만 가능)',[]).append((E.max(),r.w,r.사이클,r.코인))
    for th in (0.20,0.25,0.30,0.35):
        v,d=trail(E,th); ST.setdefault(f'2배가 최고점에서 {th:.0%} 빠지면 매도',[]).append((v,r.w,r.사이클,r.코인,d))
    ST.setdefault('90일째 절반 + 180일째 절반',[]).append((0.5*fixed(E,90)+0.5*fixed(E,180),r.w,r.사이클,r.코인))
    ST.setdefault('60·120·180일째 3분의 1씩',[]).append(((fixed(E,60)+fixed(E,120)+fixed(E,180))/3,r.w,r.사이클,r.코인))
    ST.setdefault('180일째 전량',[]).append((fixed(E,180),r.w,r.사이클,r.코인))
    ST.setdefault('365일 계속 보유',[]).append((E.iloc[-1],r.w,r.사이클,r.코인))
for k,v in ST.items():
    x=np.array([a[0] for a in v]); w=np.array([a[1] for a in v]); cy=[a[2] for a in v]; co=[a[3] for a in v]
    sol22=[a[0] for a in v if a[2]=='2022' and a[3]=='SOL'][0]
    dd=[a[4] for a in v if len(a)>4]
    extra=f"  매도일 중앙 {wq(np.array(dd),w,.5)}일" if dd else ''
    p_(f"  {k:28s} 중앙 ×{wq(x,w,.5):.2f}  하위25% ×{wq(x,w,.25):.2f}  상위25% ×{wq(x,w,.75):.2f}  1배 미만 {w[x<1].sum()/w.sum():.0%} | "
       +'  '.join(f"{c} ×{np.median([a[0] for a in v if a[2]==c]):.2f}" for c,_ in BOT)+f" | SOL22 ×{sol22:.2f}"+extra)
    if dd and k.endswith('25% 빠지면 매도'):
        p_('     SOL22·BTC 매도일: '+', '.join(f"{a[2]} {a[3]} {a[4]}일 ×{a[0]:.2f}" for a in v if a[3] in ('SOL','BTC','ETH')))
open(os.path.join(ROOT,'output/ab_mid_peak.txt'),'w').write('\n'.join(OUT)+'\n')
