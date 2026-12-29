import sys,os,json; sys.path.insert(0,"/tmp/w/fable/work/prod/rule_lab"); sys.argv=["x"]
import panic_now as P, time
ts=int(time.time())
# only 5 of 283 names return data; one of them meets the condition
def bars(t):
    i=int(t[1:]); 
    if i>=5: return t,None,None,None,None
    return (t,ts,-.09,.1,-.01) if i==0 else (t,ts,.0,.5,.0)
P.bars=bars; names=[f"T{i}" for i in range(283)]; d,n,hit,big=P.share(names); p=len(hit)/n*100
print(d,f"확인 {n}/{len(names)} 비율 {p:.1f}% → 새 소식 조건(p>=3.5):",p>=3.5)
P.bars=lambda t:(t,None,None,None,None)
try: P.share(names)
except Exception as e: print("all sources down ->",type(e).__name__,e)
