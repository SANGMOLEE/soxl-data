"""SOXL·KORU 매매 신호를 매수·매도 시각 전에 확인한다. 주문은 하지 않는다.
사용: python3 -I signal_check.py open    개장 직후(09:34 ET). E(SOXL)가 켜졌는지 → 켜지면 10:30 ET(한국 00:30) 매수
      python3 -I signal_check.py close   마감 36분 전(15:24 ET). D(SOXL·KORU), 어제 산 D와 오늘 산 E의 매도 알림
      --asof YYYY-MM-DD 를 붙이면 지난 날의 자료로 시험한다(60분봉, 최근 약 700일).
"알림:" 으로 시작하는 줄이 있을 때만 주인님께 알린다."""
import json,sys,datetime as dt,urllib.request,urllib.parse
from zoneinfo import ZoneInfo
NY,KST=ZoneInfo("America/New_York"),ZoneInfo("Asia/Seoul")
mode=sys.argv[1]; asof=dt.date.fromisoformat(sys.argv[sys.argv.index("--asof")+1]) if "--asof" in sys.argv else None
def chart(t,q): return json.load(urllib.request.urlopen(urllib.request.Request("https://query2.finance.yahoo.com/v8/finance/chart/"+urllib.parse.quote(t)+"?"+q,headers={"User-Agent":"Mozilla/5.0"}),timeout=30))["chart"]["result"][0]
def sessions(t):
    """정규장 60분봉으로 날짜별 시가·고가·저가·종가를 만든다. 지난 날의 종가는 일봉이 있으면 일봉으로 바꾼다."""
    if asof:
        z=lambda d:int(dt.datetime.combine(d,dt.time(),NY).timestamp()); j=chart(t,f"period1={z(asof-dt.timedelta(12))}&period2={z(asof+dt.timedelta(1))}&interval=60m"); g=chart(t,f"period1={z(asof-dt.timedelta(12))}&period2={z(asof+dt.timedelta(1))}&interval=1d")
    else: j=chart(t,"range=10d&interval=60m"); g=chart(t,"range=10d&interval=1d")
    S={}; q=j["indicators"]["quote"][0]
    for s,o,h,l,c in zip(j["timestamp"],q["open"],q["high"],q["low"],q["close"]):
        x=dt.datetime.fromtimestamp(s,NY)
        if None in(o,h,l,c) or not dt.time(9,30)<=x.time()<dt.time(16,0): continue
        if asof and x.date()==asof and x.time()>=(dt.time(10,30) if mode=="open" else dt.time(15,30)): continue
        a=S.setdefault(x.date(),[o,h,l,c]); a[1]=max(a[1],h); a[2]=min(a[2],l); a[3]=c
    last=max(S)
    for s,c in zip(g["timestamp"],g["indicators"]["quote"][0]["close"]):
        d=dt.datetime.fromtimestamp(s,NY).date()
        if c and d in S and d!=last: S[d][3]=c
    return S,j["meta"]
isD=lambda S,k,i:S[k[i]][3]/S[k[i-1]][3]-1<=-.08 and S[k[i]][3]<=S[k[i]][2]+.2*(S[k[i]][1]-S[k[i]][2]) and S[k[i-1]][3]<S[k[i-2]][3]
now=dt.datetime.now(NY); today=asof or now.date(); out=[]
for t in("SOXL","KORU"):
    S,m=sessions(t); k=sorted(S)
    if k[-1]!=today: print(f"{t}: 오늘({today}) 정규장 자료 없음. 휴장이거나 아직 개장 전. 마지막 {k[-1]}"); continue
    if not asof:
        e=dt.datetime.fromtimestamp(m["currentTradingPeriod"]["regular"]["end"],NY)
        if t=="SOXL": print(f"{now.astimezone(KST):%m-%d %H:%M} KST · 오늘 마감 {e.astimezone(KST):%m-%d %H:%M} KST"+(" · 반일장: 마감 36분 전 점검을 따로 예약할 것" if e.hour<16 else ""))
    o,h,l,c=S[k[-1]]; p,pp=S[k[-2]][3],S[k[-3]][3]; pr=p/pp-1; r=c/p-1; gap=o/p-1; band=l+.2*(h-l); pos=(c-l)/(h-l) if h>l else .5
    E=t=="SOXL" and pr<=-.12 and gap<=-.03
    print(f"{t} 현재 {c:.2f} ({r*100:+.1f}%) 시가 {o:.2f}(갭 {gap*100:+.1f}%) 고가 {h:.2f} 저가 {l:.2f} 범위 위치 {pos*100:.0f}% | 전일 {p:.2f} ({pr*100:+.1f}%)")
    if mode=="open":
        if E: out.append(f"SOXL E 켜짐: 전일 {pr*100:+.1f}%, 갭 {gap*100:+.1f}%. 00:30(여름 23:30) 매수, 당일 종가 매도. 현재 {c:.2f}")
        continue
    a8,a10=min(band,p*.92),min(band,p*.90); lim=f"{a8:.2f} 이하"+(f"(권고 기준 -10%는 {a10:.2f} 이하)" if round(a8,2)!=round(a10,2) else "")
    D=pr<0 and r<=-.08 and c<=band
    if D: out.append(f"{t} D 켜짐: 현재 {c:.2f} ({r*100:+.1f}%{', 권고 기준 -10% 충족' if r<=-.10 else ', 원래 기준 -8%만 충족'}). 05:30(여름 04:30)에 {lim}이면 매수, 다음 날 종가 매도")
    elif pr<0 and r<=-.07 and pos<=.35: out.append(f"{t} D 근접: 현재 {c:.2f}, 05:30(여름 04:30)에 {lim}이면 켜짐")
    if t=="SOXL" and r<=-.115: out.append(f"SOXL E 예고: 오늘 종가가 {p*.88:.2f} 이하로 끝나고 다음 거래일 시가가 그 종가의 97% 이하이면 E")
    if E: out.append("SOXL E 매도 시각: "+("D도 켜져 팔지 않고 다음 날 종가까지" if D else "오늘 종가에 매도"))
    if isD(S,k,len(k)-2): out.append(f"{t} 어제 산 D: "+("오늘도 D라 하루 더" if D else "오늘 종가에 매도")+f". 어제 종가 {p:.2f} 대비 {r*100:+.1f}%")
for x in out: print("알림:",x)
if not out: print("알림 없음")
