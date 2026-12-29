"""검증 1(2026-12-30). 앞선 코드를 쓰지 않고 야후 일봉을 새로 받아 D·E·반등 뒤 숏을 한 날씩 다시 센다.
가격은 분할만 조정한 시고저종과 배당 목록만 쓰고, 등락은 (종가+배당)/전일 종가 − 1 로 셈한다. 비용 0.2%."""
import json,os,time,urllib.request,datetime as dt
from statistics import median
DIR="/tmp/w/v1/"; COST=.002; CUT="2026-12-21"
def get(t):
    p=DIR+t.replace("^","_")+".json"
    if not os.path.exists(p):
        u=f"https://query2.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(t)}?period1=0&period2={int(time.time())}&interval=1d&events=div%2Csplit"
        open(p,"wb").write(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=40).read()); time.sleep(.4)
    j=json.load(open(p))["chart"]["result"][0]; q=j["indicators"]["quote"][0]; day=lambda s:dt.datetime.fromtimestamp(s+j["meta"]["gmtoffset"],dt.timezone.utc).date().isoformat()
    div={}
    for v in j.get("events",{}).get("dividends",{}).values(): div[day(v["date"])]=div.get(day(v["date"]),0)+v["amount"]
    R={}
    for s,o,h,l,c,vol in zip(j["timestamp"],q["open"],q["high"],q["low"],q["close"],q["volume"]):
        if None in(o,h,l,c): continue
        R[day(s)]=(o,h,l,c,vol or 0,div.get(day(s),0))
    return [(d,*v) for d,v in sorted(R.items())]
def st(v):
    if not v: return "0건"
    s=sorted(v); return f"{len(v)}건 이익 {sum(x>0 for x in v)/len(v)*100:.0f}% 중앙 {median(v)*100:+.1f} 상위3뺀 {sum(s[:-3])/max(1,len(s)-3)*100:+.1f} 평균 {sum(v)/len(v)*100:+.2f} 최악 {s[0]*100:+.1f}"
def ret(B,i): return (B[i][4]+B[i][6])/B[i-1][4]-1          # 배당을 더한 하루 수익률
def rng(B,i): return (B[i][4]-B[i][3])/(B[i][2]-B[i][3]) if B[i][2]>B[i][3] else None
def isD(B,i,th=-.08): p=rng(B,i); return i>=2 and p is not None and B[i][5]>0 and ret(B,i)<=th and p<=.2 and ret(B,i-1)<0
if __name__=="__main__":
    for t in("SOXL","KORU"):
        B=get(t); n=len(B); print(f"\n== {t} {B[0][0]}~{B[-1][0]} {n}일, 판정은 {CUT}까지")
        for th in(-.08,-.10,-.12,-.15):
            s=[(B[i][0],ret(B,i+1)-COST) for i in range(2,n-1) if isD(B,i,th) and B[i][0]<=CUT and B[i+1][0]<=CUT]; print(f" D {th*100:.0f}% 종가→다음 종가:",st([v for _,v in s]),"| ~2019",st([v for d,v in s if d<"2020"]),"| 2020~",st([v for d,v in s if d>="2020"]))
        base=[ret(B,i+1)-COST for i in range(2,n-1) if B[i][5]>0]; print("  아무 날이나:",st(base))
        only=[ret(B,i+1)-COST for i in range(2,n-1) if B[i][5]>0 and ret(B,i)<=-.08]; print("  -8% 하락만:",st(only))
        e=[(B[i][0],B[i][4]/B[i][1]-1-COST) for i in range(3,n) if ret(B,i-1)<=-.12 and (B[i][1]+B[i][6])/B[i-1][4]-1<=-.03 and B[i][5]>0 and B[i][0]<=CUT]; print(" E 시가→종가:",st([v for _,v in e]))
    L,S,V=get("SOXL"),{b[0]:b for b in get("SOXS")},{b[0]:b[4] for b in get("^VIX")}; n=len(L)
    adj=[0.]*n; f=1.; 
    for i in range(n-1,-1,-1):                                  # 배당을 뺀 연속 종가(200일선·기준가용)
        adj[i]=L[i][4]*f
        if L[i][6] and i: f*=1-L[i][6]/L[i-1][4]
    for mode in("종가 매수","다음 시가 매수"):
        out=[]; busy=-1
        for i in range(2,n-3):
            if not isD(L,i) or adj[i+1]/adj[i]-1>=.10: continue
            for j in range(i+2,min(i+8,n-1)):
                if adj[j]<adj[i]*1.10: continue
                ma=sum(adj[max(0,j-199):j+1])/len(adj[max(0,j-199):j+1]); 
                if j<=busy or j<150 or adj[j]>=ma or V.get(L[j][0],99)>=30 or L[j][0]>CUT: break
                e=S[L[j][0]][4] if mode=="종가 매수" else S[L[j+1][0]][1]; r=None; k=j; dv=0
                while k<min(n-1,j+5):
                    k+=1; o,h,l,c,_,dd=S[L[k][0]][1:]; dv+=dd if not(mode!="종가 매수" and k==j+1) else 0
                    first=mode!="종가 매수" and k==j+1
                    if not first and ((o+dv)<=e*.85 or (o+dv)>=e*1.1): r=(o+dv)/e-1; break
                    if l+dv<=e*.85: r=-.15; break
                    if h+dv>=e*1.1: r=.10; break
                if r is None: r=(c+dv)/e-1
                busy=k; out.append((L[j][0],r-COST)); break
        print(f"\n반등 뒤 숏 {mode}:",st([v for _,v in out]),"| ~2019",st([v for d,v in out if d<"2020"]),"| 2020~",st([v for d,v in out if d>="2020"])); print("  ",[(d,round(v*100,1)) for d,v in out])
