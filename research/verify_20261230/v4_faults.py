"""고장 흉내: 시세 하나가 끊기거나, 상태 파일이 깨지거나, 시세가 늦거나, 배당락 기록이 없을 때 점검이 어떻게 되는가. 실제 상태 파일은 건드리지 않는다."""
import sys,os,io,re,contextlib,datetime as dt
os.environ["DLOG"]="/tmp/w/v1/f_d.json"; os.environ["DIVLOG"]="/tmp/w/v1/f_div.json"; W="/home/user/soxl-data/research/signal_watch/"; sys.path.insert(0,W)
import divadj; real=divadj.chart; divadj.time.sleep=lambda s:None; T0=divadj.toss; SRC=open(W+"signal_check.py").read().replace("__file__",repr(W+"signal_check.py"))
def run(nm,chart=real,toss=None,args=("close",),pre=None,show=("알림","확인","주의","토스")):
    for f in("f_d.json","f_div.json"):
        if os.path.exists("/tmp/w/v1/"+f): os.remove("/tmp/w/v1/"+f)
    if pre: pre()
    divadj.chart=chart; divadj.toss=toss or T0; sys.argv=["x",*args]; b=io.StringIO()
    with contextlib.redirect_stdout(b):
        try: exec(compile(SRC,"sc","exec"),{"__name__":"r"})
        except BaseException as e: print("멈춤!",type(e).__name__,e)
    print("\n##",nm); print("\n".join("   "+x[:330] for x in b.getvalue().splitlines() if any(k in x for k in show) or "멈춤" in x))
def down(*n):
    def c(t,q):
        if t in n: raise RuntimeError(f"{t} 시세를 못 받음: HTTPError")
        return real(t,q)
    return c
def stale(t,q):
    j=real(t,q)
    if "interval=60m" in q: j["meta"]["regularMarketTime"]-=7200; j["meta"]["regularMarketPrice"]*=1.02
    return j
def noex(t,q):
    j=real(t,q)
    if "interval=5m" in q and t in("KORU","SOXL"): j["meta"]["previousClose"]={"KORU":6.34,"SOXL":39.64}[t]
    return j
none=lambda n:({},"시험"); A=("close","--asof","2026-11-20")
run("KORU 시세가 끊김(11/20 자료)",down("KORU"),args=A); run("SOXL 시세가 끊김(지금)",down("SOXL"),none); run("EWY가 끊김(지금)",down("EWY"),none); run("토스가 끊김(지금)",real,none)
run("야후 시세가 두 시간 늦고 2% 다름",stale); run("야후가 배당락을 못 뺀 기준가를 줌",noex); run("상태 파일 둘 다 깨짐",real,none,pre=lambda:[open("/tmp/w/v1/"+f,"w").write('{"KORU": {"2026') for f in("f_d.json","f_div.json")])
import datetime
S={dt.date(2026,12,24):[0,0,0,6.62],dt.date(2026,12,28):[0,0,0,6.34],dt.date(2026,12,29):[0,0,0,6.0],dt.date(2026,12,30):[0,0,0,6.0]}
divadj.chart=real; B=real("EWY","range=1mo&interval=1d"); print("\n## 내일 기록이 없을 때 어제(12/29) 등락을 견주면"); k=sorted(S); print("  기록 없음:",divadj.past_check("KORU",S,{},k)); print("  기록 있음:",divadj.past_check("KORU",S,{dt.date(2026,12,29):.943202},k))
