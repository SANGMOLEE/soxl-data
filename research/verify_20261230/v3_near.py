"""검증 1의 셋째: 05:19 점검의 "켜짐·근접" 조건이 05:30 D를 놓치지 않는가. 토스 SOXL 5분봉(데이장 제외, 정규장만)과 야후 5분봉 KORU로 센다."""
import sys; sys.path.insert(0,"/home/user/soxl-data/research/verify_20261230")
import pandas as pd,datetime as dt; from v1_rules import get
def load(t):
    if t=="SOXL":
        d=pd.read_csv("/mnt/project-files/rule_lab/toss_data/toss_SOXL_5m.csv.gz"); c=d.columns[0]; e=pd.to_datetime(d[c],unit="s",utc=True) if pd.api.types.is_numeric_dtype(d[c]) else pd.to_datetime(d[c],utc=True)
    else: d=pd.read_csv(f"/tmp/w/intra/{t}_5m.csv"); e=pd.to_datetime(d.et,utc=True)
    e=e.dt.tz_convert("America/New_York"); d["day"]=e.dt.date.astype(str); d["t"]=e.dt.time; return d[(d.t>=dt.time(9,30))&(d.t<dt.time(16,0))]
for t in("SOXL","KORU"):
    d=load(t); B=get(t); ix={x[0]:i for i,x in enumerate(B)}; n=on=near=lost=0; L=[]; noise={"now":0,"wide":0}
    for day,g in d.groupby("day"):
        if day not in ix or ix[day]<2 or len(g)<70: continue
        i=ix[day]; prev=B[i-1][4]-B[i][6]; pp=(B[i-1][4]+B[i-1][6])/B[i-2][4]-1; f=g.close.iloc[-1]/B[i][4]; prev*=round(f) if f>1.5 else (1/round(1/f) if f<.67 else 1); n+=1
        def s(T):
            q=g[g.t<T]; p=q.close.iloc[-1]; h,l=q.high.max(),q.low.min(); return p/prev-1,(p-l)/(h-l)
        a,b=s(dt.time(15,20)); r,p=s(dt.time(15,30)); D=pp<0 and r<=-.08 and p<=.2; A=pp<0 and a<=-.08 and b<=.2; N=pp<0 and a<=-.07 and b<=.35; W=pp<0 and a<=-.06 and b<=.5
        noise["now"]+=N and not A; noise["wide"]+=W and not A
        if D: on+=1; near+=A; lost+=not(A or N); 
        if D and not(A or N): L.append((day,round(a*100,1),round(b,2),round(r*100,1),round(p,2),"넓히면 잡힘" if W else "넓혀도 못 잡음"))
    print(t,d.day.min(),d.day.max(),n,"거래일 | 05:30 D",on,"| 05:20에 이미 켜짐",near,"| 근접으로도 못 잡음",lost,L,"| 근접 알림 횟수 지금/넓힘",noise)
