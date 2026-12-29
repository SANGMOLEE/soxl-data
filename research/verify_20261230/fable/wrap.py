import sys,runpy,urllib.request,os,json,io
real=urllib.request.urlopen; MODE=os.environ["FAULT"]
def fake(req,timeout=None):
    u=req.full_url if hasattr(req,"full_url") else req
    if MODE=="koru_down" and "/KORU?" in u: raise urllib.error.HTTPError(u,429,"Too Many Requests",{},None)
    if MODE=="soxx_down" and "/SOXX?" in u: raise urllib.error.HTTPError(u,429,"Too Many Requests",{},None)
    r=real(req,timeout=timeout)
    if MODE=="stale" and "interval=60m" in u:
        j=json.load(r); x=j["chart"]["result"][0]; n=int(os.environ.get("DROP","3"))
        x["timestamp"]=x["timestamp"][:-n]; q=x["indicators"]["quote"][0]
        for k in q: q[k]=q[k][:-n]
        return io.BytesIO(json.dumps(j).encode())
    if MODE=="nullday" and "interval=1d" in u and "SOXL" in u and "events" not in u:
        j=json.load(r); x=j["chart"]["result"][0]; q=x["indicators"]["quote"][0]
        for k in q: q[k][-2]=None
        return io.BytesIO(json.dumps(j).encode())
    return r
urllib.request.urlopen=fake
sys.argv=sys.argv[1:]; runpy.run_path(sys.argv[0],run_name="__main__")
