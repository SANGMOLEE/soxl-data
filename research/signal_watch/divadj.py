"""배당락을 뺀 전일 종가. 2026-12-29 KORU(-0.3601)·SOXL(-0.1518) 배당락 날 KORU 등락이 -5.4%로 잘못 나와(실제 +0.3%) 만듦.
야후 일봉의 배당 이벤트는 배당락 당일에 비어 있으므로, 당일은 5분봉 meta.previousClose(거래소가 배당락을 뺀 전일 종가)를 쓰고
그 비율을 상태 파일에 적어 다음 날부터 쓴다. 적어 둔 것이 없으면 배당 이벤트로 셈한다."""
import json,os,subprocess,time,datetime as dt,urllib.request,urllib.parse
from zoneinfo import ZoneInfo
NY=ZoneInfo("America/New_York"); LOG=os.environ.get("DIVLOG","/mnt/project-files/rule_lab/exdiv_state.json")
def chart(t,q):
    """야후 차트. 한 번 끊겨도 점검이 멈추지 않게 두 주소로 네 번까지 다시 받는다."""
    for n in range(4):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(f"https://query{2-n%2}.finance.yahoo.com/v8/finance/chart/"+urllib.parse.quote(t)+"?"+q,headers={"User-Agent":"Mozilla/5.0"}),timeout=20))["chart"]["result"][0]
        except Exception as e:
            if n==3: raise RuntimeError(f"{t} 시세를 못 받음: {type(e).__name__}")
            time.sleep(1.5*(n+1))
def load_state(p):
    try: return json.load(open(p))
    except FileNotFoundError: return {}
    except Exception: print(f"주의: 상태 파일 {os.path.basename(p)}을 읽지 못해 빈 것으로 봄"); return {}
def save_state(p,x):
    """쓰다가 끊겨도 파일이 깨지지 않게 옆에 쓰고 바꿔 끼운다."""
    q=f"{p}.{os.getpid()}.tmp"; json.dump(x,open(q,"w"),indent=1); os.replace(q,p)
def official_prev(t):
    """(오늘 날짜, 배당락을 뺀 전일 종가). 값이 없으면 (None, None)."""
    m=chart(t,"range=1d&interval=5m")["meta"]; p=m.get("previousClose")
    return (dt.datetime.fromtimestamp(m["regularMarketTime"],NY).date(),p) if p else (None,None)
BASE={"SOXL":"SOXX","KORU":"EWY"}
def cross_check(t,prev,tol=.025):
    """배당락을 뺀 등락을 기초 ETF 등락의 3배와 견준다. (이상 없음, 글). 허용 폭 2.5%p: 2022~2026년 이 폭을 넘은 날은 SOXL 0일, KORU 1일(audit_exdiv.py)."""
    a,b=chart(t,"range=1d&interval=5m")["meta"],chart(BASE[t],"range=1d&interval=5m")["meta"]
    if not b.get("previousClose") or abs(a["regularMarketTime"]-b["regularMarketTime"])>900: return False,f"{t}: {BASE[t]} 시세나 전일 종가를 못 받아 견주지 못함"
    r,u=a["regularMarketPrice"]/prev-1,b["regularMarketPrice"]/b["previousClose"]-1
    return abs(r-3*u)<=tol,f"견줌 {t} {r*100:+.1f}% 대 {BASE[t]} {u*100:+.2f}%×3 = {u*300:+.1f}%"
def toss(names):
    """토스증권 화면의 기준가(배당락을 뺀 전일 종가)와 현재가. 못 받으면 빈 사전과 까닭."""
    try:
        r=subprocess.run(["node",os.path.join(os.path.dirname(os.path.abspath(__file__)),"toss_quote.js"),*names],capture_output=True,text=True,timeout=75); j=json.loads(r.stdout.strip().splitlines()[-1])
        return {t:q for t,q in j.items() if isinstance(q,dict) and q.get("base") and q.get("close")},"; ".join(f"{t} {q['error']}" for t,q in j.items() if isinstance(q,dict) and "error" in q) or str(j.get("error",""))
    except Exception as e: return {},f"{type(e).__name__}"
def toss_check(t,q,price,prev,high,low):
    """토스와 견준다. 기준가는 0.4% 안(토스는 센트 아래를 버림), 현재가는 받은 때가 조금 달라 1.5% 안, 고가·저가는 1% 안이면 같다고 본다. (같음, 토스 등락률, 글)"""
    age=(dt.datetime.now(dt.timezone.utc)-dt.datetime.fromisoformat(q["time"].replace("Z","+00:00"))).total_seconds()/60; b=q["close"]/q["base"]-1
    bad=[n for n,x,y,tol in(("기준가",q["base"],prev,.004),("현재가",q["close"],price,.015),("고가",q["high"],high,.01),("저가",q["low"],low,.01)) if abs(x/y-1)>tol]+(["토스 시세가 오래됨"] if age>20 else [])
    return not bad,b,f"토스 {t} {q['close']:.2f} ({b*100:+.1f}%, 기준가 {q['base']:.2f}, 고가 {q['high']:.2f}, 저가 {q['low']:.2f}) 대 우리 {(price/prev-1)*100:+.1f}%(기준가 {prev:.2f}) · "+("같음" if not bad else "다름: "+", ".join(bad))
def past_check(t,S,F,k,tol=.025):
    """어제와 그제의 등락도 기초 ETF 3배와 견준다. 배당락 다음 날 야후 배당 기록과 적어 둔 비율이 모두 없으면 여기서 걸린다. 어긋난 날의 글을 돌려준다."""
    g=chart(BASE[t],"range=1mo&interval=1d"); B={dt.datetime.fromtimestamp(s,NY).date():c for s,c in zip(g["timestamp"],g["indicators"]["quote"][0]["close"]) if c}; R,_=ratios(BASE[t],B,live=False); d=sorted(B); out=[]
    for i in(-2,-3):
        y,z=k[i],k[i-1]
        if y not in B or z not in B or d.index(y)-d.index(z)!=1: out.append(f"{y} {BASE[t]} 일봉이 없어 견주지 못함"); continue
        r,u=S[y][3]/(S[z][3]*F.get(y,1))-1,B[y]/(B[z]*R.get(y,1))-1
        if abs(r-3*u)>tol: out.append(f"{y} {t} {r*100:+.1f}% 대 {BASE[t]}×3 {u*300:+.1f}%")
    return out
def load(): return load_state(LOG)
def back_adjust(t,d,live=True):
    """시고저종 표(날짜 색인)를 배당락만큼 뒤로 조정한다. 오늘 가격은 그대로다."""
    R,note=ratios(t,{i.date():float(c) for i,c in d.close.items()},live); d=d.copy()
    for k,f in R.items(): d.loc[d.index.date<k,["open","high","low","close"]]*=f
    return d,note
def ratios(t,closes,live=True,keep=True):
    """closes={날짜: 분할만 조정한 종가}. {배당락일: 전일 종가에 곱할 비율}과 알림 글을 돌려준다. 야후 배당 기록이 있으면 그것을 먼저 쓴다. 야후 5분봉 전일 종가는 배당이 없어도 공식 종가와 0.1%쯤 다를 수 있어(2026-12-30 SOXL 37.15 대 37.20) 0.25%보다 작은 차이는 배당락으로 보지 않는다.
    keep=False면(어제 일봉이 비어 종가가 근삿값일 때) 비율을 적어 두지 않는다."""
    k=sorted(closes); R={}; note=[]; prev={k[i]:closes[k[i-1]] for i in range(1,len(k))}
    z=lambda d:int(dt.datetime.combine(d,dt.time(),NY).timestamp())
    for v in chart(t,f"period1={z(k[0])}&period2={z(k[-1]+dt.timedelta(1))}&interval=1d&events=div").get("events",{}).get("dividends",{}).values():
        d=dt.datetime.fromtimestamp(v["date"],NY).date()
        if d in prev: R[d]=1-v["amount"]/prev[d]
    L=load().get(t,{})
    for d,f in L.items():
        d=dt.date.fromisoformat(d)
        if d in prev and d not in R: R[d]=f
    if live:
        d,p=official_prev(t)
        if d==k[-1] and d in prev:
            f=p/prev[d]
            if abs(f-1)>.0025 and d not in R: R[d]=f; note.append(f"{t} 전일 종가 {prev[d]:.4f} → 배당락 기준 {p:.4f} ({(f-1)*100:+.2f}%)")
            if not .8<f<1.2: note.append(f"주의: {t} 전일 종가가 {(f-1)*100:+.0f}% 다름. 분할일 수 있으니 등락을 믿지 말고 확인할 것")
            elif f<.9975 and keep: A=load(); A.setdefault(t,{})[d.isoformat()]=round(f,6); save_state(LOG,A)
        else: note.append(f"주의: {t} 배당락 기준 전일 종가를 못 받음. 전일 종가 그대로 씀")
    return R,note
