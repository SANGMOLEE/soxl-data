"""반등 뒤 숏 신호 감시·채점 (집중연구 대상, 2026-12-23 주인님 지시).
규칙: SOXL D(당일 -8%↓, 종가 위치 하위 20%, 전일 하락) 뒤 첫날 종가가 +10%↑면 금지.
      2~7일째 종가가 처음으로 D 종가 +10% 이상이고 200일선 아래 & VIX<30 이면 그 종가에 SOXS 매수, +10% / -15% / 5거래일.
사용: python3 -I watch_rebound_short.py [상태파일]   새로 생긴 일만 "새 소식:" 으로 찍는다. 장중에 돌리면 오늘 봉은 잠정값.
"""
import json,sys,os,urllib.request,urllib.parse,datetime as dt
from zoneinfo import ZoneInfo
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","signal_watch")); from divadj import back_adjust,load_state,save_state   # 배당락 조정(2026-12-29)
import pandas as pd
NY,KST=ZoneInfo("America/New_York"),ZoneInfo("Asia/Seoul"); START="2026-10-30"
STATE=sys.argv[1] if len(sys.argv)>1 else "/mnt/project-files/rule_lab/rebound_short_state.json"
OPEN=set()
def get(t):
    u="https://query2.finance.yahoo.com/v8/finance/chart/"+urllib.parse.quote(t)+"?range=2y&interval=1d"
    j=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=30))["chart"]["result"][0]
    q=j["indicators"]["quote"][0]; ix=[dt.datetime.fromtimestamp(x,NY).date() for x in j["timestamp"]]
    d=pd.DataFrame({k:q[k] for k in("open","high","low","close")},index=pd.to_datetime(ix)); d=d[~d.index.duplicated(keep="last")]
    bad=[k for k in d.index[-6:] if d.loc[k].isna().any() and k in OPEN]   # 휴장일의 빈 줄은 결함이 아님
    if bad:   # 야후 일봉이 하루 비는 일이 있다(2026-12-23에 12/22 봉이 빔). 정규장 60분봉으로 채우고, 못 채우면 알린다.
        h=json.load(urllib.request.urlopen(urllib.request.Request("https://query2.finance.yahoo.com/v8/finance/chart/"+urllib.parse.quote(t)+"?range=10d&interval=60m",headers={"User-Agent":"Mozilla/5.0"}),timeout=30))["chart"]["result"][0]
        w=h["indicators"]["quote"][0]; b=pd.DataFrame({k:w[k] for k in("open","high","low","close")},index=pd.to_datetime([dt.datetime.fromtimestamp(x,NY).date() for x in h["timestamp"]])).dropna().groupby(level=0).agg({"open":"first","high":"max","low":"min","close":"last"})
        for k in bad: print(f"주의: {t} {k.date()} 일봉이 비어", "60분봉으로 채움(종가는 근삿값)" if k in b.index else "있고 채우지 못함. 판정을 믿지 말 것"); d.loc[k]=b.loc[k] if k in b.index else d.loc[k]
    return d.dropna(),j["meta"]
OPEN|=set(pd.date_range("2026-01-01",dt.date.today())); x,m=get("SOXL"); OPEN&=set(x.index); s,_=get("SOXS"); v,_=get("^VIX")
now=dt.datetime.now(NY); (x,nx),(s,ns)=back_adjust("SOXL",x,x.index[-1].date()==now.date()),back_adjust("SOXS",s,s.index[-1].date()==now.date())
for q in nx+ns: print(q)
reg=m["currentTradingPeriod"]["regular"]; end=dt.datetime.fromtimestamp(reg["end"],NY); last=x.index[-1].date()
def leg(e,j,tp=.10,at_open=False):
    """j일 신호, 가격 e에 산 SOXS의 결과 (수익, 청산일 위치). 아직이면 None. at_open=다음 날 시가 매수라 첫날은 시가 갭 판정을 하지 않음."""
    for k in range(j+1,min(n,j+6)):
        o,h,l,cl=s.iloc[k][["open","high","low","close"]]
        if not(at_open and k==j+1) and (o<=e*.85 or o>=e*(1+tp)): return o/e-1,k
        if l<=e*.85: return -.15,k
        if h>=e*(1+tp): return tp,k
        if k==j+5 and not(live and k==n-1): return cl/e-1,k
live=last==now.date() and now<end+dt.timedelta(minutes=5)
s=s.reindex(x.index); v=v.close.reindex(x.index).ffill(); c=x.close; r=c.pct_change(); ma=c.rolling(200).mean(); pos=(c-x.low)/(x.high-x.low)
D=(r<=-.08)&(pos<=.2)&(r.shift(1)<0); n=len(x); ev={}; rows=[]; busy=-1
tag=lambda i:" (장중 잠정)" if live and i==n-1 else ""
for i in [k for k in range(n) if D.iloc[k] and x.index[k]>=pd.Timestamp(START)]:
    d0=str(x.index[i].date()); thr=c.iloc[i]*1.10; st=f"감시 중: 2~7일째 종가 {thr:.2f} 이상이면 후보"; key="armed"
    if i+1<n and c.iloc[i+1]/c.iloc[i]-1>=.10: st=f"금지: 첫날 {(c.iloc[i+1]/c.iloc[i]-1)*100:+.1f}%{tag(i+1)}"; key="ban"
    else:
        hit=next((j for j in range(i+2,min(i+8,n)) if c.iloc[j]>=thr),None)
        if hit is not None:
            why=[] if c.iloc[hit]<ma.iloc[hit] else [f"200일선 {ma.iloc[hit]:.2f} 위"]
            if v.iloc[hit]>=30: why.append(f"VIX {v.iloc[hit]:.1f}")
            if not why and hit<=busy: st=f"건너뜀 {x.index[hit].date()}: 앞 신호의 숏을 들고 있음"; key="busy"
            elif why: st=f"필터 불통과 {x.index[hit].date()}: {', '.join(why)}{tag(hit)}"; key="filtered"
            else:
                e=s.close.iloc[hit]; res=leg(e,hit); alt=[]; busy=res[1] if res else hit+5
                for nm,e2,tp in (("익절+20%",e,.20),("다음 시가 매수",s.open.iloc[hit+1] if hit+1<n else None,.10)):   # 나란히 채점(2026-12-24)
                    q=leg(e2,hit,tp,nm!="익절+20%") if e2 else None; alt.append(f"{nm} {'%+.1f%%'%(q[0]*100) if q else '진행 중'}")
                if res: st=f"발동 {x.index[hit].date()} SOXS {e:.2f} → {x.index[res[1]].date()} {res[0]*100:+.1f}% (비용 전) [{", ".join(alt)}]"; key="closed"
                else: st=f"발동 {x.index[hit].date()} SOXS {e:.2f}, 익절 {e*1.1:.2f} / 손절 {e*.85:.2f} / 5거래일째 종가, 현재 {(s.close.iloc[-1]/e-1)*100:+.1f}%{tag(hit)}"; key="open"
        elif n-1-i>=7: st="미발동: 7일 안에 기준 도달 없음"; key="none"
        elif n-1-i>=2 and c.iloc[-1]>=thr*.97: st+=f" (근접, 현재 {c.iloc[-1]:.2f})"; key="near"
    ev[d0]=key+("_live" if live and i==n-1 else ""); rows.append((d0,round(float(c.iloc[i]),2),round(float(thr),2),st+(" / D 자체가 장중 잠정" if live and i==n-1 else "")))
old=load_state(STATE)
print(f"{now.astimezone(KST):%Y-%m-%d %H:%M} KST · SOXL {c.iloc[-1]:.2f} ({r.iloc[-1]*100:+.1f}%, 범위 위치 {pos.iloc[-1]*100:.0f}%) · 200일선 {ma.iloc[-1]:.2f} · VIX {v.iloc[-1]:.1f} · {'장중' if live else '마감 자료'} · 마감 {end.astimezone(KST):%m/%d %H:%M} KST")
for q in rows: print(" | ".join(map(str,q)))
new=[q for q in rows if old.get(q[0])!=ev[q[0]]]; new+=[(k,"장중에는 D였으나 종가 기준으로 취소") for k in old if k not in ev]; print("새 소식:",new if new else "없음")
save_state(STATE,ev)
