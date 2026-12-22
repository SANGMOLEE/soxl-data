import sys,os,io,zipfile,urllib.request,json,time,datetime as dt
from concurrent.futures import ThreadPoolExecutor
import pandas as pd,numpy as np
def get(u,n=4):
    for i in range(n):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60).read()
        except Exception as e:
            err=e
            if '404' in str(e): return None
            time.sleep(1.5*(i+1))
    raise err
def month(sym,m):
    b=get(f'https://data.binance.vision/data/spot/monthly/klines/{sym}/5m/{sym}-5m-{m}.zip')
    if b is None: return None
    z=zipfile.ZipFile(io.BytesIO(b)); d=pd.read_csv(z.open(z.namelist()[0]),header=None,usecols=range(6))
    d=d[pd.to_numeric(d[0],errors='coerce').notna()].astype(float)
    d.columns=['t','o','h','l','c','v']; d['t']=np.where(d.t>1e14,d.t//1000,d.t).astype('int64'); return d
def klines(sym,itv,start):
    out=[]
    while True:
        r=json.loads(get(f'https://data-api.binance.vision/api/v3/klines?symbol={sym}&interval={itv}&startTime={start}&limit=1000'))
        if not r: break
        out+=[[x[0]]+[float(y) for y in x[1:6]] for x in r]
        if len(r)<1000: break
        start=r[-1][0]+1
    return pd.DataFrame(out,columns=['t','o','h','l','c','v'])
for sym in sys.argv[1:]:
    ms=[str(p) for p in pd.period_range('2017-08','2026-12',freq='M')]
    with ThreadPoolExecutor(8) as ex: L=[x for x in ex.map(lambda m:month(sym,m),ms) if x is not None]
    d=pd.concat(L); last=int(d.t.max()); print(sym,len(L),'months; last',pd.to_datetime(last,unit='ms'))
    d=pd.concat([d,klines(sym,'5m',last+1)]).drop_duplicates('t').sort_values('t').reset_index(drop=True)
    d.to_parquet(f'raw/{sym}_5m.parquet'); print(sym,len(d),pd.to_datetime(d.t.iloc[[0,-1]],unit='ms').tolist())
