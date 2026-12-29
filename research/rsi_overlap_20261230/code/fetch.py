import urllib.request,json,sys,time,pandas as pd,os
os.makedirs('d',exist_ok=True)
def get(t,iv,a=None,rng=None,pp=False):
    import urllib.parse
    q=f'interval={iv}&includePrePost={"true" if pp else "false"}&events=split%2Cdiv'
    q+=f'&range={rng}' if rng else f'&period1={a}&period2={int(time.time())}'
    for h in('query2','query1'):
        for k in range(4):
            try:
                r=urllib.request.Request(f'https://{h}.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(t)}?{q}',headers={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
                j=json.load(urllib.request.urlopen(r,timeout=30))['chart']['result'][0]
                u=j['indicators']['quote'][0];d=pd.DataFrame({c:u[c] for c in('open','high','low','close','volume')},index=pd.to_datetime(j['timestamp'],unit='s',utc=True).tz_convert('America/New_York'))
                if 'adjclose' in j['indicators']: d['adj']=j['indicators']['adjclose'][0]['adjclose']
                return d,j.get('events',{})
            except Exception as e: err=e;time.sleep(1.5*(k+1))
    raise err
if __name__=='__main__':
    for t in 'SOXL KORU ^SOX EWY ^KS200 ^KS11 TQQQ TNA SPXL UPRO TECL FAS SOXX QQQ ^VIX YINN LABU UDOW CURE NAIL DPST FNGU WEBL ERX EDC DFEN RETL DRN'.split():
        for iv,kw in(('1d',dict(a=0)),('60m',dict(rng='730d',pp=True))):
            if iv=='60m' and t[0]=='^': continue
            try:
                d,ev=get(t,iv,**kw);d.to_pickle(f'd/{t.strip("^")}_{iv}.pkl');json.dump(ev,open(f'd/{t.strip("^")}_{iv}_ev.json','w'));print(t,iv,len(d),d.index[0],d.index[-1],round(d.close.dropna().iloc[-1],2),[v['splitRatio']+'@'+str(pd.to_datetime(v['date'],unit='s').date()) for v in ev.get('splits',{}).values()][-3:])
            except Exception as e: print(t,iv,'ERR',e)
            time.sleep(.4)
