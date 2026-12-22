import json,time,urllib.request,pandas as pd
def get(u):
    for i in range(5):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60).read())
        except Exception as e: err=e; time.sleep(2*(i+1))
    raise err
out=[];s=1325376000
while s<1503000000:
    r=get(f'https://www.bitstamp.net/api/v2/ohlc/btcusd/?step=3600&limit=1000&start={s}')['data']['ohlc']
    if r: out+=r
    s+=3600*1000; time.sleep(.15)
d=pd.DataFrame(out).astype(float).rename(columns=dict(timestamp='t',open='o',high='h',low='l',close='c',volume='v'))
d['t']=(d.t*1000).astype('int64'); d=d.drop_duplicates('t').sort_values('t')[['t','o','h','l','c','v']].reset_index(drop=True)
d.to_parquet('raw/BITSTAMP_1h.parquet'); print(len(d),pd.to_datetime(d.t.iloc[[0,-1]],unit='ms').tolist(),d.c.describe())
