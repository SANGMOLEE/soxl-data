import json,urllib.request,time,sys
import pandas as pd
def get(t,iv,rng):
    u=f"https://query2.finance.yahoo.com/v8/finance/chart/{t}?range={rng}&interval={iv}&includePrePost=true"
    j=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=40))["chart"]["result"][0]
    q=j["indicators"]["quote"][0]; d=pd.DataFrame({k:q[k] for k in("open","high","low","close","volume")}); d.insert(0,"et",pd.to_datetime(j["timestamp"],unit="s",utc=True).tz_convert("America/New_York"))
    return d.dropna(subset=["close"])
for t in sys.argv[1:]:
    for iv,rng in (("60m","730d"),("15m","60d"),("5m","60d")):
        try: d=get(t,iv,rng); d.to_csv(f"/tmp/w/intra/{t}_{iv}.csv",index=False); print(t,iv,len(d),d.et.iloc[0],d.et.iloc[-1])
        except Exception as e: print(t,iv,"FAIL",e)
        time.sleep(.4)
