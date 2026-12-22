"""1부-3: D+ 청산((b) +15% 절반·+25% 나머지·10일 / 첫날 +10%면 정리), 반등 뒤 숏, 'VIX 25↑ 숏 금지'를 다른 종목에서 확인."""
from lab import *
from p1_old_rules import D
C=.002; VIX=raw("^VIX").close
def lim(x,i,T,W):
    c,o,h=x.close.values,x.open.values,x.high.values; L=c[i]*(1+T); e=min(i+W,len(x)-1)
    for j in range(i+1,e+1):
        if o[j]>=L: return o[j]/c[i]-1
        if h[j]>=L: return T
    return c[e]/c[i]-1
def pol(x,i):
    c=x.close.values; a=c[i+1]/c[i]-1; b=(lim(x,i,.15,10)+lim(x,i,.25,10))/2
    return {"D2 다음 날 종가":a-C,"(b)":b-C,"절반D2+절반(b)":(a+b)/2-C,"D+ 첫날+10%면 정리, 아니면 (b)":(a if a>=.10 else b)-C,"5일째 종가":c[min(i+5,len(c)-1)]/c[i]-1-C}
def main():
    ot=[t for t in CORE if t!="SOXL"]
    for nm,ts,f in (("SOXL",["SOXL"],None),("KORU",["KORU"],None),("SOXL·KORU 제외 15종",[t for t in ot if t!="KORU"],None),("SOXL 제외, 하락장&VIX30↑",ot,"p"),("SOXL 제외, 그 밖",ot,"n")):
        R={};Dt=[]
        for t in ts:
            x=load(t); v=VIX.reindex(x.index).ffill()
            for i in np.flatnonzero(D(x).values):
                if i+1>=len(x): continue
                pn=(x.close.iloc[i]<x.ma200.iloc[i]) and v.iloc[i]>=30
                if f=="p" and not pn or f=="n" and pn: continue
                Dt.append(x.index[i])
                for k,z in pol(x,i).items(): R.setdefault(k,[]).append(z)
        print(f"[{nm}]"); [print(line("  "+k,summ(z,Dt),36)) for k,z in R.items()]
    print("\n=== 반등 뒤 숏: D 뒤 2~7일째 종가 +10% 첫 도달, 첫날 +10%면 금지, 200일선 아래 & VIX<30 → 인버스 +10/-15/5일")
    inv={"SOXL":"SOXS","TQQQ":"SQQQ","UPRO":"SPXU","TNA":"TZA","FAS":"FAZ","YINN":"YANG","LABU":"LABD"}
    def shorts(t,filt=True,first10=True):
        x=load(t); s=load(inv[t]).reindex(x.index); v=VIX.reindex(x.index).ffill().values; c=x.close.values; m=x.ma200.values; out=[]; busy=-1
        so,sh,sl,sc=(s[k].values for k in("open","high","low","close"))
        for i in np.flatnonzero(D(x).values):
            if first10 and i+1<len(x) and c[i+1]/c[i]-1>=.10: continue
            for j in range(i+2,min(i+8,len(x)-1)):
                if c[j]>=c[i]*1.10:
                    if j<=busy or (filt and not(c[j]<m[j] and v[j]<30)) or np.isnan(sc[j]): break
                    e=sc[j];r=None
                    for k in range(j+1,min(len(x),j+6)):
                        if so[k]<=e*.85 or so[k]>=e*1.10: r=so[k]/e-1;break
                        if sl[k]<=e*.85: r=-.15;break
                        if sh[k]>=e*1.10: r=.10;break
                    if r is None: k=min(len(x)-1,j+5); r=sc[k]/e-1
                    busy=k; out.append((x.index[j],r-C)); break
        return out
    al=[]
    for t in inv:
        o=shorts(t); print(line(f"  {t}→{inv[t]}",summ([a for _,a in o],[d for d,_ in o]),20)); al+=o if t!="SOXL" else []
    print(line("  SOXL 제외 합산",summ([a for _,a in al],[d for d,_ in al]),20))
    al=[y for t in inv if t!="SOXL" for y in shorts(t,False)]; print(line("  SOXL 제외, 필터 없음",summ([a for _,a in al],[d for d,_ in al]),20))
    print("\n=== 'VIX 25↑면 인버스 3일 넘게 들지 말 것'(A1)·'급락 직후 인버스 금지'(B4)")
    for h in (1,3,5,10):
        for nm,cond in (("VIX≥25",lambda x,v:v>=25),("VIX<25",lambda x,v:v<25)):
            V=[];Dt=[]
            for t in inv:
                x=load(inv[t]); v=VIX.reindex(x.index).ffill(); r=fwd(x,h); m=cond(x,v)&r.notna(); V+=list(r[m]);Dt+=list(x.index[m])
            print(line(f"  {nm} 인버스 7종 {h}일",summ(V,Dt),26))
    V=[];Dt=[]
    for t in inv:
        x=load(t); r=fwd(load(inv[t]),5).reindex(x.index); m=D(x)&r.notna(); V+=list(r[m]);Dt+=list(x.index[m])
    print(line("  D 신호일 인버스 5일",summ(V,Dt),26))
if __name__=="__main__": main()
