"""대형주 동시 투매 신호의 현재 비율. 283종 가운데 -8%↓·당일 범위 하위 20%·전일 하락인 종목의 비율(기준 3.5%).
사용: python3 -I panic_now.py [상태파일]   비율이 기준을 넘으면 "새 소식:"으로 찍고 상태파일에 적는다. 전에 켜진 날의 1·5·20거래일 뒤 성적도 찍는다.
근거: 2005~2026 QQQ 다음 날 43건 65% +1.66%, SOXL 18건 83% +9.7%(사후에 찾음). 1986~2004 나스닥100 다음 날은 +0.51%로 확인 실패, 20일 보유는 두 시대 모두 플러스."""
import json,os,sys,time,urllib.parse,urllib.request
from concurrent.futures import ThreadPoolExecutor
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,"..","signal_watch")); from divadj import official_prev,load_state,save_state
def chart(t,q): return json.load(urllib.request.urlopen(urllib.request.Request("https://query2.finance.yahoo.com/v8/finance/chart/"+urllib.parse.quote(t)+"?"+q,headers={"User-Agent":"Mozilla/5.0"}),timeout=20))["chart"]["result"][0]
def bars(t):
    for k in range(3):
        try:
            j=chart(t,"range=7d&interval=1d"); q=j["indicators"]["quote"][0]; b=[list(x) for x in zip(j["timestamp"],q["high"],q["low"],q["close"])]
            if any(not x[3] for x in b[-3:]):   # 일봉이 하루 비면 정규장 60분봉으로 채운다
                h=chart(t,"range=5d&interval=60m"); w=h["indicators"]["quote"][0]; day=lambda s:time.strftime("%Y-%m-%d",time.gmtime(s))
                for x in b[-3:]:
                    if not x[3]:
                        z=[y for y in zip(h["timestamp"],w["high"],w["low"],w["close"]) if y[3] and day(y[0])==day(x[0])]
                        if not z: return t,None,None,None,None
                        x[1:]=[max(y[1] for y in z),min(y[2] for y in z),z[-1][3]]
            (_,_,_,a),(_,_,_,p),(ts,h_,l,c)=b[-3:]
            r=c/p-1
            if r<=-.08:   # 배당락으로 크게 빠져 보이는 종목을 거른다(2026-12-29)
                d,q=official_prev(t)
                if q and d.isoformat()==time.strftime("%Y-%m-%d",time.gmtime(ts)): r=c/q-1
            return t,ts,r,(c-l)/(h_-l) if h_>l else .5,p/a-1
        except Exception: time.sleep(1.5)
    return t,None,None,None,None
def share(names):
    with ThreadPoolExecutor(5) as ex: R=[r for r in ex.map(bars,names) if r[1]]
    if not R: return "자료 없음",0,[],0
    last=max(time.strftime("%Y-%m-%d",time.gmtime(r[1])) for r in R); R=[r for r in R if time.strftime("%Y-%m-%d",time.gmtime(r[1]))==last]
    hit=[(r[0],round(r[2]*100,1)) for r in R if r[2]<=-.08 and r[3]<.2 and r[4]<0]
    return last,len(R),hit,sum(r[2]<=-.08 for r in R)
def after(t,day):
    u="https://query2.finance.yahoo.com/v8/finance/chart/"+t+"?range=6mo&interval=1d"
    j=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=20))["chart"]["result"][0]
    c=[(time.strftime("%Y-%m-%d",time.gmtime(a)),b) for a,b in zip(j["timestamp"],j["indicators"]["quote"][0]["close"]) if b]; k=[a for a,_ in c]
    if day not in k: return "자료 없음"
    i=k.index(day); return " / ".join(f"{h}일 {(c[i+h][1]/c[i][1]-1)*100:+.1f}%" if i+h<len(c) else f"{h}일 대기" for h in (1,5,20))
if __name__=="__main__":
    STATE=sys.argv[1] if len(sys.argv)>1 else "/mnt/project-files/rule_lab/panic_state.json"
    names=open(os.path.join(HERE,"panic_universe.txt")).read().split(); d,n,hit,big=share(names); p=len(hit)/max(n,1)*100
    log=load_state(STATE)
    print(f"{d} 확인 {n}/{len(names)}종 | D 조건 {len(hit)}종 = {p:.1f}% (기준 3.5%) | -8%↓ {big}종 | {hit[:12]}")
    if n<len(names)*.9: print("새 소식: 동시 투매 점검 실패. 시세를 받은 종목이 적어 비율을 내지 않음"); sys.exit()
    if p>=3.5 and d not in log: print("새 소식:",d,f"대형주 동시 투매 {p:.1f}%"); log[d]=round(p,1)
    elif p<3.5 and d in log: print("새 소식:",d,"장중에는 넘었으나 마감 자료로는 기준 미달, 취소"); del log[d]
    else: print("새 소식: 없음")
    save_state(STATE,log)
    for k in list(log)[-5:]: print("  지난 신호",k,f"{log[k]}%","| SOXL",after("SOXL",k),"| QQQ",after("QQQ",k))
