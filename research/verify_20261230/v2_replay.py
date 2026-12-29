"""검증 1의 둘째: 실시간 점검 코드(signal_check.py)를 지난 720거래일에 하루씩 그대로 돌려, 따로 셈한 답과 견준다.
받아 둔 60분봉·일봉을 그날 시점까지만 잘라 준다(배당락일은 야후처럼 그날 배당 이벤트를 비우고 previousClose로만 알려 준다)."""
import sys,os,io,json,re,contextlib,datetime as dt
from zoneinfo import ZoneInfo
import pandas as pd
sys.path[:0]=["/home/user/soxl-data/research/signal_watch","/home/user/soxl-data/research/verify_20261230"]
import divadj; from v1_rules import get
NY=ZoneInfo("America/New_York"); SRC=open(sys.argv[1] if len(sys.argv)>1 else "/home/user/soxl-data/research/signal_watch/signal_check.py").read()
H={}; DLY={}
for t in("SOXL","KORU"):
    d=pd.read_csv(f"/tmp/w/intra/{t}_60m.csv"); e=pd.to_datetime(d.et,utc=True); d["s"]=e.astype("int64")//10**9 if str(e.dtype).endswith("ns, UTC]") else [int(x.timestamp()) for x in e]; H[t]=[tuple(r) for r in d[["s","open","high","low","close"]].itertuples(index=False)]; DLY[t]=get(t)
noon=lambda s:int(dt.datetime.combine(dt.date.fromisoformat(s),dt.time(9,30),NY).timestamp())
class Now(dt.datetime):
    T=None
    @classmethod
    def now(c,tz=None): return c.T.astimezone(tz) if tz else c.T
def fake(day,cut):
    end=int(cut.timestamp())
    def chart(t,q):
        if "interval=60m" in q:
            b=[]
            for s,o,h,l,c in H[t]:
                if end-86400*16<=s<end: b.append((s,o,h,l,c))
            return {"timestamp":[x[0] for x in b],"meta":{},"indicators":{"quote":[dict(zip(("open","high","low","close"),map(list,zip(*[x[1:] for x in b]))))]}}
        D=[x for x in DLY[t] if x[0]<=day][-14:]
        if "interval=5m" in q: p,i=D[-2],D[-1]; return {"meta":{"previousClose":p[4]-i[6],"regularMarketTime":end-60,"regularMarketPrice":1}}
        ev={str(k):{"date":noon(x[0]),"amount":x[6]} for k,x in enumerate(D[:-1]) if x[6]}
        return {"timestamp":[noon(x[0]) for x in D],"meta":{},"events":{"dividends":ev},"indicators":{"quote":[{"close":[x[4] for x in D[:-1]]+[None]}]}}
    return chart
def run(day,mode):
    d=dt.date.fromisoformat(day); half=[s for s,*_ in H["SOXL"] if dt.datetime.fromtimestamp(s,NY).date()==d and dt.datetime.fromtimestamp(s,NY).time()==dt.time(14,30)]==[]
    cut=dt.datetime.combine(d,dt.time(9,31) if mode=="open" else (dt.time(12,29) if half else dt.time(15,29)),NY); Now.T=cut
    f=fake(day,cut); divadj.chart=f; divadj.LOG="/tmp/w/v1/log.json"; os.environ["DLOG"]="/tmp/w/v1/dlog.json"; divadj.toss=lambda n:({},"재생"); divadj.cross_check=lambda *a,**k:(True,"-")
    src=re.sub(r"(?m)^def chart\(.*$","chart=_chart",SRC).replace("import json,os,sys,datetime as dt","import json,os,sys").replace("__file__",'"/home/user/soxl-data/research/signal_watch/signal_check.py"')
    m=type("m",(),{}); 
    for k in("date","time","timedelta","timezone"): setattr(m,k,getattr(dt,k))
    m.datetime=Now; sys.argv=["x",mode]; b=io.StringIO()
    with contextlib.redirect_stdout(b): exec(compile(src,"sc","exec"),{"_chart":f,"dt":m,"__name__":"r"})
    return b.getvalue(),half
if __name__=="__main__":
    if os.path.exists("/tmp/w/v1/dlog.json"): os.remove("/tmp/w/v1/dlog.json")
    days=sorted({dt.datetime.fromtimestamp(s,NY).date().isoformat() for s,*_ in H["SOXL"]})[16:]; days=[d for d in days if d<="2026-12-21"]; ix={t:{x[0]:i for i,x in enumerate(DLY[t])} for t in DLY}
    bars={t:{} for t in H}
    for t in H:
        for s,o,h,l,c in H[t]:
            x=dt.datetime.fromtimestamp(s,NY)
            if dt.time(9,30)<=x.time()<dt.time(16,0): bars[t].setdefault(x.date().isoformat(),[]).append((x.time(),o,h,l,c))
    bad=0; n=0; cnt={"D":0,"E":0,"매도D":0,"매도E":0}; miss=[]
    for d in days:
        if os.path.exists("/tmp/w/v1/log.json"): os.remove("/tmp/w/v1/log.json")
        A,_=run(d,"close"); O,half=run(d,"open"); n+=1
        for t in("SOXL","KORU"):
            i=ix[t][d]; Y=DLY[t]; b=[x for x in bars[t][d] if x[0]<(dt.time(12,30) if half else dt.time(15,30))]; p=b[-1][4]; hi=max(x[2] for x in b); lo=min(x[3] for x in b)
            prev=Y[i-1][4]-Y[i][6]; pp=(Y[i-1][4]+Y[i-1][6])/Y[i-2][4]-1; want=p/prev-1<=-.08 and p<=lo+.2*(hi-lo) and pp<0; got=f"{t} D 켜짐" in A; cnt["D"]+=got
            if want!=got: bad+=1; print(d,t,"D 다름",want,got)
            yb=[x for x in bars[t].get(Y[i-1][0],[])]; 
            pr1=[x for x in yb if x[0]<dt.time(15,30)]; y=Y[i-1]; yprev=Y[i-2][4]-y[6]; ypp=(Y[i-2][4]+Y[i-2][6])/Y[i-3][4]-1
            if pr1:
                q=pr1[-1][4]; H1=max(x[2] for x in pr1); L1=min(x[3] for x in pr1); bought=q/yprev-1<=-.08 and q<=L1+.2*(H1-L1) and ypp<0; sell=f"{t} 어제 05:30에 산 D" in A or f"{t} 어제 알려" in A; cnt["매도D"]+=sell
                if bought!=sell: miss.append((d,t,"샀는데 매도 알림 없음" if bought else "사지 않았는데 매도 알림"))
        i=ix["SOXL"][d]; Y=DLY["SOXL"]; o=bars["SOXL"][d][0][1]; want=(Y[i-1][4]+Y[i-1][6])/Y[i-2][4]-1<=-.12 and o/(Y[i-1][4]-Y[i][6])-1<=-.03; got="E 켜짐" in O; cnt["E"]+=got; cnt["매도E"]+="E 매도 시각" in A
        if want!=got: bad+=1; print(d,"E 다름",want,got)
        if want!=("E 매도 시각" in A): bad+=1; print(d,"E 매도 다름")
    print(n,"거래일, 알림 횟수",cnt,"판정이 다른 날",bad); print("05:30에 산 D와 다음 날 매도 알림이 어긋난 날",len(miss)); print(*miss,sep="\n")
