# X. 미국 상장 암호화폐 ETF(1·2배)가 상승장을 겪은 적이 있나 + 그때 실제 2배 감가·비용
#  - 야후 일봉(배당 반영 adjclose)과 바이낸스 1분봉(미국 16:00 ET 시점) 비교
import sys, os, time, requests, numpy as np, pandas as pd
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.join(HERE,'..')
pd.set_option('display.width',240)
OUT=[]
def p(*a):
    s=' '.join(str(x) for x in a); print(s); OUT.append(s)
ETF={'SOLT':('SOL',2),'SLON':('SOL',2),'SOLZ':('SOL',1),'ETHU':('ETH',2),'ETHT':('ETH',2),'EETH':('ETH',1),
     'BITX':('BTC',2),'BITU':('BTC',2),'BTCL':('BTC',2),'BITO':('BTC',1),'GBTC':('BTC',1),'ETHE':('ETH',1)}
def yf(sym):
    f=os.path.join(ROOT,f'data/etf/YF_{sym}_adj.csv')
    if os.path.exists(f) and '--refresh' not in sys.argv: return pd.read_csv(f,parse_dates=['date']).set_index('date')
    r=requests.get(f'https://query1.finance.yahoo.com/v8/finance/chart/{sym}',params=dict(interval='1d',period1=int(pd.Timestamp('2013-01-01').timestamp()),
                   period2=int(pd.Timestamp.now().timestamp()),events='div,splits'),headers={'User-Agent':'Mozilla/5.0'},timeout=30).json()['chart']['result'][0]
    d=pd.DataFrame({'date':pd.to_datetime(r['timestamp'],unit='s',utc=True).tz_convert('America/New_York').tz_localize(None).normalize(),
                    'close':r['indicators']['quote'][0]['close'],'adj':r['indicators']['adjclose'][0]['adjclose']}).dropna()
    d.to_csv(f,index=False); time.sleep(0.6); return d.set_index('date')
M1={}
def und(asset,dates):
    if asset not in M1:
        m=pd.read_parquet(os.path.join(ROOT,f'data/{asset}USDT_1m.parquet')); M1[asset]=(m.set_index('ts') if 'ts' in m else m).c
    t=pd.DatetimeIndex([pd.Timestamp(d).tz_localize('America/New_York')+pd.Timedelta(hours=16) for d in dates]).tz_convert('UTC')
    return pd.Series(M1[asset].asof(t).values-0,index=dates)   # 16:00 ET 직전 1분 종가
CYC=pd.DataFrame([('BTC','2022-11-21','2025-10-06'),('ETH','2022-06-18','2025-08-24'),('SOL','2022-12-29','2025-01-19')],columns=['asset','bottom','top']).set_index('asset')
p("== 1. 출시일과 지난 사이클 위치 (지난 사이클: 바닥 → 고점)")
rows=[]; DATA={}
for sym,(a,L) in ETF.items():
    d=yf(sym); u=und(a,d.index); DATA[sym]=(d,u,a,L)
    b,t=pd.Timestamp(CYC.bottom[a]),pd.Timestamp(CYC.top[a])
    pos='바닥 전' if d.index[0]<=b else ('고점 전' if d.index[0]<t else '고점 뒤')
    run=u.max()/u.iloc[0]
    rows.append(dict(ETF=sym,배율=L,기초=a,출시일=d.index[0].date(),출시때_기초=round(u.iloc[0],2),지난사이클_바닥=b.date(),고점=t.date(),
                     출시시점=pos,출시후_기초최고배수=round(run,2),ETF최고종가=round(d.close.max(),2),ETF최고일=d.close.idxmax().date(),배당반영최고일=d.adj.idxmax().date(),지금=round(d.close.iloc[-1],2),최고대비_배당반영=f"{d.adj.iloc[-1]/d.adj.max()-1:+.0%}"))
R=pd.DataFrame(rows); p(R.to_string(index=False))

p("\n== 2. 상승 구간별 실제 성과 (기초 16:00 ET 가격, ETF 배당 반영 종가)")
LEGS=[('BITX','2023-06-27','2024-03-13','BTC 첫 랠리 (출시→2024-03 고점)'),('BITX','2024-09-06','2025-10-06','BTC 마지막 상승 (2024-09 저점→사이클 고점)'),
      ('BITX','2023-06-27','2025-10-06','BITX 출시→BTC 사이클 고점'),('BITU','2024-09-06','2025-10-06','BTC 마지막 상승'),('BTCL','2024-09-06','2025-10-06','BTC 마지막 상승'),
      ('BITO','2022-11-21','2025-10-06','BTC 사이클 전체 (1배 선물)'),('GBTC','2022-11-21','2025-10-06','BTC 사이클 전체 (1배, 할인 해소 포함)'),
      ('ETHU','2025-04-08','2025-08-22','ETH 2025 랠리'),('ETHT','2025-04-08','2025-08-22','ETH 2025 랠리'),('EETH','2025-04-08','2025-08-22','ETH 2025 랠리 (1배 선물)'),
      ('ETHU','2024-06-04','2025-08-22','ETHU 출시→ETH 사이클 고점'),
      ('SOLT','2025-04-08','2025-09-18','SOL 2025 랠리'),('SOLZ','2025-04-08','2025-09-18','SOL 2025 랠리 (1배)'),('SLON','2025-07-15','2025-09-18','SOL 2025 랠리 후반')]
lr=[]
for sym,a_,z_,lab in LEGS:
    d,u,asset,L=DATA[sym]; a_,z_=pd.Timestamp(a_),pd.Timestamp(z_)
    a_=d.index[d.index.get_indexer([a_],method='bfill')[0]]; z_=d.index[d.index.get_indexer([z_],method='ffill')[0]]
    seg=u[a_:z_]; T=(z_-a_).days/365.25; um=u[z_]/u[a_]; em=d.adj[z_]/d.adj[a_]
    sig=np.log(seg).diff().dropna().std()*np.sqrt(252)
    emax=d.adj[a_:z_].max()/d.adj[a_]; emax_t=d.adj[a_:z_].idxmax()
    # 감가: 2배는 ETF/기초^2, 1배는 ETF/기초
    fac=em/um**L; ann=-np.log(fac)/T
    imp_c=ann-(sig**2 if L==2 else 0)
    lr.append(dict(구간=lab,ETF=sym,배율=L,시작=a_.date(),끝=z_.date(),년=round(T,2),기초배수=um,ETF배수=em,구간중_ETF최고배수=emax,ETF최고일=emax_t.date(),
                   감가계수=fac,연감가=ann,기초변동성=sig,추정연비용=imp_c))
LR=pd.DataFrame(lr); p(LR.round(3).to_string(index=False))
p("   감가계수 = ETF배수 ÷ 기초배수^배율. 연감가 = −ln(감가계수)/년. 2배의 추정연비용 = 연감가 − 기초변동성² (2배의 출렁임 손실 몫을 뺀 나머지)")

# 2배 상품의 최고가는 기초 고점과 같은 날이었나
p("\n== 3. 2배 ETF 역대 최고일(배당 반영) vs 기초자산 최고일 (ETF 출시 뒤, 기초는 16:00 ET)")
for sym,(d,u,a,L) in DATA.items():
    if L!=2: continue
    te=d.adj.idxmax(); tu=u.idxmax(); tc=d.close.idxmax()
    p(f"   {sym}: ETF 최고(배당 반영) {te.date()} (그때 {a} ${u[te]:,.2f}) / {a} 최고 {tu.date()} (${u[tu]:,.2f}) → {'같은 날' if te==tu else f'ETF가 {(tu-te).days}일 먼저'}"
      +("" if tc==te else f"  [배당 미반영 종가 최고는 {tc.date()}, 그때 {a} ${u[tc]:,.2f}]"))
open(os.path.join(ROOT,'output/x_etf_bull.txt'),'w').write('\n'.join(OUT)+'\n'); R.to_csv(os.path.join(ROOT,'output/x_etf_list.csv'),index=False); LR.to_csv(os.path.join(ROOT,'output/x_etf_legs.csv'),index=False)
