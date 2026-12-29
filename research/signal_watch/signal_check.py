"""SOXL·KORU 매매 신호를 매수·매도 시각 전에 확인한다. 주문은 하지 않는다.
사용: python3 -I signal_check.py open    개장 직후(09:34 ET). E(SOXL)가 켜졌는지 → 켜지면 10:30 ET(한국 00:30) 매수
      python3 -I signal_check.py close   마감 41분 전(15:19 ET, 반일장은 12:19 ET). D(SOXL·KORU), 어제 산 D와 오늘 산 E의 매도 알림
      --asof YYYY-MM-DD 를 붙이면 지난 날의 자료로 시험한다(60분봉, 최근 약 700일).
"알림:" 으로 시작하는 줄이 있을 때만 주인님께 알린다."""
import json,os,sys,datetime as dt,urllib.request,urllib.parse
from zoneinfo import ZoneInfo
NY,KST=ZoneInfo("America/New_York"),ZoneInfo("Asia/Seoul")
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from divadj import ratios,cross_check,toss,toss_check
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
def close_time(d):
    """뉴욕 정규장 마감 시각. 반일장(13:00): 추수감사절 다음 날, 12/24(월~목), 7/3(월~목). 야후 값에 기대지 않으려고 규칙으로 셈한다."""
    n1=dt.date(d.year,11,1); black=n1+dt.timedelta((3-n1.weekday())%7+22)
    return dt.time(13,0) if d==black or (d.month,d.day) in((12,24),(7,3)) and d.weekday()<4 else dt.time(16,0)
def isD(S,k,i,F): return S[k[i]][3]/(S[k[i-1]][3]*F.get(k[i],1))-1<=-.08 and S[k[i]][3]<=S[k[i]][2]+.2*(S[k[i]][1]-S[k[i]][2]) and S[k[i-1]][3]<S[k[i-2]][3]*F.get(k[i-1],1)
now=dt.datetime.now(NY); today=asof or now.date(); out=[]
END=dt.datetime.combine(today,close_time(today),NY); kst=lambda x:x.astimezone(KST).strftime("%m/%d %H:%M")
tE,tD,tC=kst(dt.datetime.combine(today,dt.time(10,30),NY)),kst(END-dt.timedelta(minutes=30)),kst(END); closed=not asof and now>=END; half=END.hour<16
TQ,why=toss(("SOXL","KORU")) if not asof and not closed else ({},"")
for t in("SOXL","KORU"):
    S,m=sessions(t); k=sorted(S)
    if k[-1]!=today: print(f"{t}: 오늘({today}) 정규장 자료 없음. 휴장이거나 아직 개장 전. 마지막 {k[-1]}"); continue
    if t=="SOXL": print(f"{now.astimezone(KST):%m-%d %H:%M} KST · E 매수 {tE} · D 매수 {tD} · 마감 {tC} KST"+(" · 반일장: 12:19 ET에 close 점검을 따로 예약할 것" if half else "")+(" · 이미 마감. 매수·매도 알림은 내지 않음" if closed else ""))
    F,note=ratios(t,{d:v[3] for d,v in S.items()},live=not asof)   # 배당락일의 등락은 배당을 뺀 전일 종가로 센다
    for x in note: print(x)
    o,h,l,c=S[k[-1]]; p,pp=S[k[-2]][3]*F.get(k[-1],1),S[k[-3]][3]*F.get(k[-2],1); pr=S[k[-2]][3]/pp-1; r=c/p-1; gap=o/p-1; band=l+.2*(h-l); pos=(c-l)/(h-l) if h>l else .5
    E=t=="SOXL" and pr<=-.12 and gap<=-.03
    print(f"{t} 현재 {c:.2f} ({r*100:+.1f}%) 시가 {o:.2f}(갭 {gap*100:+.1f}%) 고가 {h:.2f} 저가 {l:.2f} 범위 위치 {pos*100:.0f}% | 전일 {p:.2f} ({pr*100:+.1f}%)")
    ok=True; tp=""
    if not asof and not closed:
        ok,z=cross_check(t,p)
        if t in TQ: k2,b,y=toss_check(t,TQ[t],c,p); ok=ok and k2; tp=f", 토스 {b*100:+.1f}%"; print("  "+y+(" · 같음" if k2 else " · 다름"))
        else: print(f"  토스 {t} 시세를 못 받음({why or '까닭 모름'}). 기초 ETF로만 견줌")
        print("  "+z+(" · 이상 없음" if ok else " · 확인 필요: 어긋남이 큼. 전일 기준가와 배당락·분할을 다시 확인하기 전에는 매수 알림을 믿지 말 것"))
    flag="" if ok else " [기준가 확인 필요]"
    if mode=="open":
        if E: out.append(f"SOXL E 켜짐: 전일 {pr*100:+.1f}%, 갭 {gap*100:+.1f}%{tp}. {tE} 매수, {tC} 종가 매도. 현재 {c:.2f}{flag}")
        continue
    a8,a10=min(band,p*.92),min(band,p*.90); lim=f"{a8:.2f} 이하"+(f"(권고 기준 -10%는 {a10:.2f} 이하)" if round(a8,2)!=round(a10,2) else "")
    D=pr<0 and r<=-.08 and c<=band
    if D: out.append(f"{t} D 켜짐: 현재 {c:.2f} ({r*100:+.1f}%{tp}{', 권고 기준 -10% 충족' if r<=-.10 else ', 원래 기준 -8%만 충족'}). {tD}에 {lim}이면 매수, 다음 거래일 종가 매도{flag}")
    elif pr<0 and r<=-.07 and pos<=.35: out.append(f"{t} D 근접: 현재 {c:.2f} ({r*100:+.1f}%{tp}), {tD}에 {lim}이면 켜짐{flag}")
    if t=="SOXL" and r<=-.115: out.append(f"SOXL E 예고: 오늘 종가가 {p*.88:.2f} 이하로 끝나고 다음 거래일 시가가 그 종가의 97% 이하이면 E")
    if E: out.append("SOXL E 매도 시각: "+("D도 켜져 팔지 않고 다음 거래일 종가까지" if D else f"{tC} 종가에 매도"))
    if isD(S,k,len(k)-2,F): out.append(f"{t} 어제 산 D: "+("오늘도 D라 하루 더" if D else f"{tC} 종가에 매도")+f". 어제 종가 {S[k[-2]][3]:.2f}{f'(배당락 기준 {p:.2f})' if k[-1] in F else ''} 대비 {r*100:+.1f}%")
if closed: out=[]
for x in out: print("알림:",x)
if not out: print("알림 없음")
