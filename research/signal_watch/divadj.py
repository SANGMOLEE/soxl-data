"""배당락을 뺀 전일 종가. 2026-12-29 KORU(-0.3601)·SOXL(-0.1518) 배당락 날 KORU 등락이 -5.4%로 잘못 나와(실제 +0.3%) 만듦.
야후 일봉의 배당 이벤트는 배당락 당일에 비어 있으므로, 당일은 5분봉 meta.previousClose(거래소가 배당락을 뺀 전일 종가)를 쓰고
그 비율을 상태 파일에 적어 다음 날부터 쓴다. 적어 둔 것이 없으면 배당 이벤트로 셈한다."""
import json,os,subprocess,datetime as dt,urllib.request,urllib.parse
from zoneinfo import ZoneInfo
NY=ZoneInfo("America/New_York"); LOG=os.environ.get("DIVLOG","/mnt/project-files/rule_lab/exdiv_state.json")
def chart(t,q): return json.load(urllib.request.urlopen(urllib.request.Request("https://query2.finance.yahoo.com/v8/finance/chart/"+urllib.parse.quote(t)+"?"+q,headers={"User-Agent":"Mozilla/5.0"}),timeout=30))["chart"]["result"][0]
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
def toss_check(t,q,price,prev,tol=.007):
    """우리 등락률과 토스 등락률을 견준다. 토스 가격은 센트 아래를 버리므로 0.7%p까지는 같다고 본다. (같음, 토스 등락률, 글)"""
    age=(dt.datetime.now(dt.timezone.utc)-dt.datetime.fromisoformat(q["time"].replace("Z","+00:00"))).total_seconds()/60
    a,b=price/prev-1,q["close"]/q["base"]-1
    return abs(a-b)<=tol and age<20,b,f"토스 {t} {q['close']:.2f} ({b*100:+.1f}%, 기준가 {q['base']:.2f}, {age:.0f}분 전) 대 우리 {a*100:+.1f}%(기준가 {prev:.2f})"
def load(): return json.load(open(LOG)) if os.path.exists(LOG) else {}
def back_adjust(t,d,live=True):
    """시고저종 표(날짜 색인)를 배당락만큼 뒤로 조정한다. 오늘 가격은 그대로다."""
    R,note=ratios(t,{i.date():float(c) for i,c in d.close.items()},live); d=d.copy()
    for k,f in R.items(): d.loc[d.index.date<k,["open","high","low","close"]]*=f
    return d,note
def ratios(t,closes,live=True):
    """closes={날짜: 분할만 조정한 종가}. {배당락일: 전일 종가에 곱할 비율}과 알림 글을 돌려준다. 0.02%보다 작은 차이는 반올림으로 본다."""
    k=sorted(closes); R={}; note=[]; prev={k[i]:closes[k[i-1]] for i in range(1,len(k))}
    z=lambda d:int(dt.datetime.combine(d,dt.time(),NY).timestamp())
    for v in chart(t,f"period1={z(k[0])}&period2={z(k[-1]+dt.timedelta(1))}&interval=1d&events=div").get("events",{}).get("dividends",{}).values():
        d=dt.datetime.fromtimestamp(v["date"],NY).date()
        if d in prev: R[d]=1-v["amount"]/prev[d]
    L=load().get(t,{})
    for d,f in L.items():
        d=dt.date.fromisoformat(d)
        if d in prev: R[d]=f
    if live:
        d,p=official_prev(t)
        if d==k[-1] and d in prev:
            f=p/prev[d]
            if abs(f-1)>.0002: R[d]=f; note.append(f"{t} 전일 종가 {prev[d]:.4f} → 배당락 기준 {p:.4f} ({(f-1)*100:+.2f}%)")
            if not .8<f<1.2: note.append(f"주의: {t} 전일 종가가 {(f-1)*100:+.0f}% 다름. 분할일 수 있으니 등락을 믿지 말고 확인할 것")
            elif f<.9998:
                A=load(); A.setdefault(t,{})[d.isoformat()]=round(f,6); json.dump(A,open(LOG,"w"),indent=1)
        else: note.append(f"주의: {t} 배당락 기준 전일 종가를 못 받음. 전일 종가 그대로 씀")
    return R,note
