import json,urllib.request,urllib.parse,time,sys,os
import pandas as pd
OUT="/tmp/w/daily/"
L3="SOXL TQQQ UPRO SPXL TNA TECL FAS LABU KORU YINN EDC ERX NUGT DRN CURE NAIL DPST RETL DFEN UTSL WEBL FNGU TMF MIDU URTY UDOW EURL INDL BRZU HIBL GDXU JNUG GUSH UCO BOIL AGQ UGL QLD SSO USD ROM".split()
INV="SOXS SQQQ SPXU TZA FAZ YANG LABD UVXY".split()
X2="NVDL TSLL MSTU CONL BITX ETHU MUU SOLT BITU TSLT".split()
UN="SOXX SMH QQQ SPY IWM XLK XLF EWY FXI EEM GLD GDX TLT XLE XBI EWZ INDA EWJ EWT IYR KRE ITB XLV SLV USO".split()
IX="^SOX ^NDX ^GSPC ^KS11 ^KQ11 ^VIX ^VIX3M ^RUT KRW=X 000660.KS 005930.KS NVDA MU".split()
def get(t):
    u="https://query2.finance.yahoo.com/v8/finance/chart/"+urllib.parse.quote(t)+f"?period1=0&period2={int(time.time())}&interval=1d&events=split%2Cdiv"
    j=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=30))["chart"]["result"][0]
    q=j["indicators"]["quote"][0]; a=j["indicators"].get("adjclose",[{}])[0].get("adjclose")
    off=j["meta"]["gmtoffset"]
    d=pd.DataFrame({k:q[k] for k in ("open","high","low","close","volume")}); d["adj"]=a if a else d.close
    d.insert(0,"date",pd.to_datetime([x+off for x in j["timestamp"]],unit="s").normalize())
    d=d.dropna(subset=["close"]).drop_duplicates("date",keep="last"); d.to_csv(OUT+t.replace("^","_").replace("=","_")+".csv",index=False)
    m=j["meta"]; sp=j.get("events",{}).get("splits",{})
    return t,len(d),str(d.date.iloc[0].date()),str(d.date.iloc[-1].date()),m.get("regularMarketPrice"),len(sp)
if __name__=="__main__":
    for t in (sys.argv[1:] or L3+INV+X2+UN+IX):
        for k in range(3):
            try: print(*get(t)); break
            except Exception as e: err=e; time.sleep(1.5)
        else: print(t,"FAIL",err)
        time.sleep(0.25)
