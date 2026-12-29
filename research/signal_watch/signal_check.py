"""SOXL·KORU 매매 신호를 매수·매도 시각 전에 확인한다. 주문은 하지 않는다.
사용: python3 -I signal_check.py open    개장 직후(09:34 ET). E(SOXL)가 켜졌는지 → 켜지면 10:30 ET(한국 00:30) 매수
      python3 -I signal_check.py close   마감 41분 전(15:19 ET, 반일장은 12:19 ET). D(SOXL·KORU), 어제 산 D와 오늘 산 E의 매도 알림
      --asof YYYY-MM-DD 를 붙이면 지난 날의 자료로 시험한다(60분봉, 최근 약 700일).
"알림:" 으로 시작하는 줄이 있을 때만 주인님께 알린다."""
import os,sys,datetime as dt
from zoneinfo import ZoneInfo
NY,KST=ZoneInfo("America/New_York"),ZoneInfo("Asia/Seoul")
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from divadj import chart,ratios,cross_check,past_check,toss,toss_check,load_state,save_state
mode=sys.argv[1]; asof=dt.date.fromisoformat(sys.argv[sys.argv.index("--asof")+1]) if "--asof" in sys.argv else None
DLOG=os.environ.get("DLOG","/mnt/project-files/rule_lab/d_alert_state.json")   # 05:19에 "D 켜짐"이라 알린 날. 다음 날 매도 알림에 쓴다
def close_time(d):
    """뉴욕 정규장 마감 시각. 반일장(13:00): 추수감사절 다음 날, 12/24(월~목), 7/3(월~목). 야후 값에 기대지 않으려고 규칙으로 셈한다."""
    n1=dt.date(d.year,11,1); black=n1+dt.timedelta((3-n1.weekday())%7+22)
    return dt.time(13,0) if d==black or (d.month,d.day) in((12,24),(7,3)) and d.weekday()<4 else dt.time(16,0)
def sessions(t):
    """정규장 60분봉으로 날짜별 [시가,고가,저가,종가]와, 마감 30분 전까지의 [고가,저가,가격](D를 사는 시각의 값)을 만든다.
    지난 날의 종가는 일봉으로 바꾼다. 60분봉이 분할 전 값이면(일봉과 20% 넘게 다르면) 일봉에 맞춰 줄인다."""
    if asof:
        z=lambda d:int(dt.datetime.combine(d,dt.time(),NY).timestamp()); j=chart(t,f"period1={z(asof-dt.timedelta(12))}&period2={z(asof+dt.timedelta(1))}&interval=60m"); g=chart(t,f"period1={z(asof-dt.timedelta(12))}&period2={z(asof+dt.timedelta(1))}&interval=1d")
    else: j=chart(t,"range=10d&interval=60m"); g=chart(t,"range=10d&interval=1d")
    S={}; P={}; q=j["indicators"]["quote"][0]
    for s,o,h,l,c in zip(j["timestamp"],q["open"],q["high"],q["low"],q["close"]):
        x=dt.datetime.fromtimestamp(s,NY)
        if None in(o,h,l,c) or not dt.time(9,30)<=x.time()<dt.time(16,0): continue
        if asof and x.date()==asof and x.time()>=(dt.time(10,30) if mode=="open" else dt.time(15,30)): continue
        a=S.setdefault(x.date(),[o,h,l,c]); a[1]=max(a[1],h); a[2]=min(a[2],l); a[3]=c
        if x.time()<(dt.datetime.combine(x.date(),close_time(x.date()))-dt.timedelta(minutes=30)).time(): b=P.setdefault(x.date(),[h,l,c]); b[0]=max(b[0],h); b[1]=min(b[1],l); b[2]=c
    last=max(S); have=set()
    for s,c in zip(g["timestamp"],g["indicators"]["quote"][0]["close"]):
        d=dt.datetime.fromtimestamp(s,NY).date()
        if c: have.add(d)
        if not c or d not in S or (d==last and not asof): continue
        f=c/S[d][3]
        if not .8<f<1.25 and (d!=last or not .5<f<2): S[d]=[v*f for v in S[d]]; P[d]=[v*f for v in P.get(d,[])]
        if d!=last: S[d][3]=c
    return S,P,j["meta"],len(S)>1 and sorted(S)[-2] in have
def boughtD(S,P,k,F):
    """어제 마감 30분 전(05:30)의 가격으로 D였는가. 종가로 보면 05:30에 산 것과 네 번에 한 번꼴로 어긋나 매도 알림이 빠진다(2026-12-30 검증에서 찾음)."""
    y=k[-2]
    if len(P.get(y,[]))<3: return False
    h,l,c=P[y]; return c/(S[k[-3]][3]*F.get(y,1))-1<=-.08 and c<=l+.2*(h-l) and S[k[-3]][3]<S[k[-4]][3]*F.get(k[-3],1)
now=dt.datetime.now(NY); today=asof or now.date(); out=[]
END=dt.datetime.combine(today,close_time(today),NY); kst=lambda x:x.astimezone(KST).strftime("%m/%d %H:%M")
tE,tD,tC=kst(dt.datetime.combine(today,dt.time(10,30),NY)),kst(END-dt.timedelta(minutes=30)),kst(END); closed=not asof and now>=END; half=END.hour<16
LOG=load_state(DLOG) if not asof else {}
TQ,why=toss(("SOXL","KORU")) if not asof and not closed else ({},"")
def check(t):
    """한 종목을 살펴 알림 글을 돌려준다."""
    out=[]; S,P,m,daily=sessions(t); k=sorted(S)
    if k[-1]!=today: print(f"{t}: 오늘({today}) 정규장 자료 없음. 휴장이거나 아직 개장 전. 마지막 {k[-1]}"); return out
    F,note=ratios(t,{d:v[3] for d,v in S.items()},live=not asof,keep=daily)   # 배당락일의 등락은 배당을 뺀 전일 종가로 센다
    for x in note: print(x)
    o,h,l,c=S[k[-1]]; why2=[]
    if not asof and m.get("regularMarketTime"):   # 60분봉 끝이 늦을 수 있어 현재가와 당일 고가·저가는 실시간 값으로 바꾼다
        q=dt.datetime.fromtimestamp(m["regularMarketTime"],NY); age=(now-q).total_seconds()/60
        if q.date()==today: c=m["regularMarketPrice"]; h=max(h,c,m.get("regularMarketDayHigh") or h); l=min(l,c,m.get("regularMarketDayLow") or l)
        if not closed and (q.date()!=today or age>5): why2.append(f"야후 시세가 {age:.0f}분 늦음")
    p,pp=S[k[-2]][3]*F.get(k[-1],1),S[k[-3]][3]*F.get(k[-2],1); pr=S[k[-2]][3]/pp-1; r=c/p-1; gap=o/p-1; band=l+.2*(h-l); pos=(c-l)/(h-l) if h>l else .5
    E=t=="SOXL" and pr<=-.12 and gap<=-.03
    print(f"{t} 현재 {c:.2f} ({r*100:+.1f}%) 시가 {o:.2f}(갭 {gap*100:+.1f}%) 고가 {h:.2f} 저가 {l:.2f} 범위 위치 {pos*100:.0f}% | 전일 {p:.2f} ({pr*100:+.1f}%)")
    tp=""
    if not asof and not closed:
        if t in TQ:
            same,b,y=toss_check(t,TQ[t],c,p,h,l); tp=f", 토스 {b*100:+.1f}%"; print("  "+y)
            if not same: why2.append(y.split(" · ")[-1].replace("다름: ","토스와 다름: "))
        else: print(f"  토스 {t} 시세를 못 받음({why or '까닭 모름'}). 기초 ETF로만 견줌")
        for f in(lambda:cross_check(t,p),lambda:(lambda z:(not z,"지난 이틀 등락도 기초 ETF 3배와 맞음" if not z else "; ".join(z)))(past_check(t,S,F,k))):
            try: ok,z=f()
            except Exception as e: ok,z=False,f"기초 ETF와 견주지 못함({e})"
            print("  "+z+(" · 이상 없음" if ok else " · 어긋남"))
            if not ok: why2.append(z)
    flag=f" [확인 필요: {' / '.join(why2)}]" if why2 else ""
    if flag: print("확인 필요:",t,"매수 알림을 내기 전에 전일 기준가·배당락·분할과 현재가를 다시 확인할 것")
    if mode=="open":
        if E: out.append(f"SOXL E 켜짐: 전일 {pr*100:+.1f}%, 갭 {gap*100:+.1f}%{tp}. {tE} 매수, {tC} 종가 매도. 현재 {c:.2f}{flag}")
        return out
    a8,a10=min(band,p*.92),min(band,p*.90); lim=f"{a8:.2f} 이하"+(f"(권고 기준 -10%는 {a10:.2f} 이하)" if round(a8,2)!=round(a10,2) else "")+f", 저가나 고가가 새로 나오면 저가+범위의 20%({l:.2f}+{.2*(h-l):.2f})를 다시 셈"
    D=pr<0 and r<=-.08 and c<=band
    if D: out.append(f"{t} D 켜짐: 현재 {c:.2f} ({r*100:+.1f}%{tp}{', 권고 기준 -10% 충족' if r<=-.10 else ', 원래 기준 -8%만 충족'}). {tD}에 {lim}. 맞으면 매수, 다음 거래일 종가 매도{flag}")
    elif pr<0 and r<=-.07 and pos<=.35: out.append(f"{t} D 근접: 현재 {c:.2f} ({r*100:+.1f}%{tp}). {tD}에 {lim}. 맞으면 켜짐{flag}")
    if t=="SOXL" and r<=-.115: out.append(f"SOXL E 예고: 오늘 종가가 {p*.88:.2f} 이하로 끝나고 다음 거래일 시가가 그 종가의 97% 이하이면 E")
    if E: out.append("SOXL E 매도 시각: "+("D도 켜져 팔지 않고 다음 거래일 종가까지" if D else f"{tC} 종가에 매도"))
    by,told=boughtD(S,P,k,F),t in LOG.get(k[-2].isoformat(),[])
    if by or told: out.append(f"{t} 어제 {'05:30에 산 D' if by else '알려 드린 D(05:30에는 조건을 벗어남. 사셨으면)'}: "+("오늘도 D라 하루 더" if D else f"{tC} 종가에 매도")+f". 어제 종가 {S[k[-2]][3]:.2f}{f'(배당락 기준 {p:.2f})' if k[-1] in F else ''} 대비 {r*100:+.1f}%{flag}")
    if D and not asof and not closed:
        LOG[today.isoformat()]=sorted({*LOG.get(today.isoformat(),[]),t})
        try: save_state(DLOG,LOG)
        except OSError as e: print("주의: D 알림 기록을 적지 못함",e)
    return out
print(f"{now.astimezone(KST):%m-%d %H:%M} KST · E 매수 {tE} · D 매수 {tD} · 마감 {tC} KST"+(" · 반일장: 12:19 ET에 close 점검을 따로 예약할 것" if half else "")+(" · 이미 마감. 매수·매도 알림은 내지 않음" if closed else ""))
for t in("SOXL","KORU"):   # 한 종목이 막혀도 다른 종목의 알림은 나가게 따로 돌리고, 막힌 것도 알림으로 찍는다
    try: a=check(t)
    except Exception as e: a=[f"{t} 점검 실패({type(e).__name__}: {e}). 신호를 놓쳤을 수 있으니 직접 확인할 것"]
    for x in a if not closed else []: print("알림:",x,flush=True)
    out+=a if not closed else []
if not out: print("알림 없음")
