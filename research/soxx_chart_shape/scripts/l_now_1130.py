# L. 11/30 종가 기준 재평가 (11/27·11/30 봉은 야후 값을 메모리에서 붙임)
import sys; sys.path.insert(0,'scripts')
from common import *
from math import erf, sqrt, log, comb
Phi=lambda x:0.5*(1+erf(x/sqrt(2)))
x=d[['open','high','low','close']].copy()
x.loc[pd.Timestamp('2026-11-27')]=[9036.29,9213.64,8789.31,9186.71]
x.loc[pd.Timestamp('2026-11-30')]=[9346.04,9569.36,9321.94,9438.71]
h=x.high.values; l=x.low.values; c=x.close.values; n=len(x); ix=x.index
dd=l/pd.Series(h).rolling(252,min_periods=120).max().values-1
lr=np.r_[np.nan,np.diff(np.log(c))]
def s20(i): return np.nanstd(lr[i-19:i+1],ddof=1)
def pt(dist,sg,T): return min(1,2*Phi(-dist/(sg*sqrt(T))))
def binom_p(k,m,p0):
    pk=comb(m,k)*p0**k*(1-p0)**(m-k); return min(1.0,sum(comb(m,i)*p0**i*(1-p0)**(m-i) for i in range(m+1) if comb(m,i)*p0**i*(1-p0)**(m-i)<=pk*(1+1e-9)))
C0=c[-1]; NK=9728.12; SL=8129.23; L27=8789.31
sg20=s20(n-1); sg60=np.nanstd(lr[-60:],ddof=1)
out=[f"== 11/30 종가 SOX {C0:.2f} | 넥라인 9,728까지 {NK/C0-1:+.1%} | 11/27 저가 8,789까지 {L27/C0-1:+.1%} | 스프링 저점 8,129까지 {SL/C0-1:+.1%} | 변동성 20일 {sg20:.1%}, 60일 {sg60:.1%}"]
up=log(NK/C0); dn=log(C0/SL)
out.append(f"  변동성만(추세 0): 넥라인 먼저 {dn/(up+dn):.0%} | 20일 안 8,129 재터치 "+" / ".join(f"σ{s:.1%} {pt(dn,s,20):.0%}" for s in (0.04,sg60,0.05,sg20))+f" | 60일 안 {pt(dn,sg60,60):.0%}~{pt(dn,0.05,60):.0%}")
# (a) 스프링+다음 날 강한 상승 3건의 그 뒤 경로
out.append("\n== (a) 스프링 + 다음 날 강한 상승 3건: 스프링 저점 대비 종가 경로")
for t in ('2001-07-25','2008-03-17','2011-10-04'):
    b=ix.get_loc(pd.Timestamp(t)); L=l[b]; a=b-60+int(np.argmin(l[b-60:b])); nk=h[a+1:b].max()
    path=" ".join(f"{(c[b+k]/L-1)*100:+.0f}" for k in range(1,11))
    nb=next((k for k in range(b+1,n) if c[k]>nk),None); rb=next((k for k in range(b+1,n) if l[k]<L),None)
    pk=b+1+int(np.argmax(h[b+1:(rb if rb else b+120)]))
    out.append(f"  {t}: 넥라인 {nk/L-1:+.1%} | 1~10일 {path} | 넥라인 종가 돌파 {k_ if (k_:=(nb-b if nb else None)) else '-'}일째 | 고점 {(pk-b)}일째 {h[pk]/L-1:+.1%} | 저점 재이탈 {(rb-b) if rb else '없음'}일째")
out.append(f"  지금 2026-11-25: 1~2일 {(c[-2]/SL-1)*100:+.0f} {(c[-1]/SL-1)*100:+.0f} | 넥라인 {NK/SL-1:+.1%}")
# (b) 약세장 60일 신저가 뒤 3거래일 안에 종가 +15%↑ 급반등
def ev(TH=0.15,W=3,DTH=-0.30):
    E=[]; last=-99
    for i in range(260,n):
        if dd[i]>DTH or l[i]>l[i-60:i].min() or i-last<20: continue
        f=next((k for k in range(i+1,min(n,i+W+1)) if c[k]>=l[i]*(1+TH) and l[i+1:k+1].min()>=l[i]),None)
        if f is None: continue
        L=l[i]; sg=s20(f)
        E.append(dict(저점=ix[i].date(),급반등일=ix[f].date(),반등=c[f]/L-1,고점대비=dd[i],
            재이탈20=float(l[f+1:f+21].min()<L) if f+20<n else np.nan,RW20=pt(log(c[f]/L),sg,20),
            재이탈60=float(l[f+1:f+61].min()<L) if f+60<n else np.nan,RW60=pt(log(c[f]/L),sg,60),
            재이탈120=float(l[f+1:f+121].min()<L) if f+120<n else np.nan,
            최고20=h[f+1:f+21].max()/c[f]-1 if f+20<n else np.nan,
            r20=c[f+20]/c[f]-1 if f+20<n else np.nan,r60=c[f+60]/c[f]-1 if f+60<n else np.nan,금리=regime(ix[f])))
        last=i
    return pd.DataFrame(E)
bear=[i for i in range(260,n-61) if dd[i]<=-0.30]; b20=np.mean([c[i+20]<c[i] for i in bear]); b60=np.mean([c[i+60]<c[i] for i in bear])
E=ev(); show=E.copy()
for k in ('반등','고점대비','RW20','RW60','최고20','r20','r60'): show[k]=(show[k].astype(float)*100).round(1)
out.append(f"\n== (b) 약세장(−30%↓) 60일 신저가 뒤 3거래일 안 종가 +15%↑ 급반등 (지금: 11/25 저점 → 11/30 +16.1%)\n"+show.to_string(index=False))
def line(E,nm):
    s=f"  {nm}: {len(E)}건"
    for k_,rw in (('재이탈20','RW20'),('재이탈60','RW60'),('재이탈120',None)):
        Q=E[E[k_].notna()]; s+=f" | {k_[3:]}일 안 저점 재이탈 {int(Q[k_].sum())}/{len(Q)}"+(f" (변동성만 {Q[rw].sum():.1f})" if rw else "")
    for hh,bs in ((20,b20),(60,b60)):
        y=E[f'r{hh}'].dropna(); k=int((y<0).sum()); m=len(y)
        if m: s+=f" | {hh}일 뒤 더 낮음 {k}/{m} (비교 {bs:.0%}, p={binom_p(k,m,bs):.2f}) 중앙 {np.median(y)*100:+.1f}%"
    return s
out.append(line(E,"기본"))
out.append(line(E[E.금리=='인상기'],"금리 인상기만"))
out.append("  민감도:")
for TH in (0.12,0.15,0.18):
    for DTH in (-0.25,-0.30,-0.40):
        out.append(line(ev(TH,3,DTH),f"반등 +{TH:.0%}·약세장 {DTH:.0%}"))
# 가격 환산 (11/30 종가 기준, 같은 날 도달 근사)
L0,X0,S0=39.60,137.91,48.93
out.append("\n== 가격 환산 (11/30 종가 SOXL 39.60 · SOXX 137.91 · SOXS 48.93, 같은 날 도달 근사)")
for nm,S in (("11/19 고가",10109.88),("넥라인 (11/23 고가)",NK),("11/30 고가",9569.36),("지금",C0),("11/27 저가",L27),("11/20 종가",8408.59),("스프링 저점",SL),("+24% (2001형 고점)",SL*1.238),("+29% (2008형 고점)",SL*1.293)):
    out.append(f"  {nm:22s} SOX {S:8.0f} | SOXX {X0*S/C0:6.1f} | SOXL {L0*(S/C0)**3:5.1f} | SOXS {S0*(1-3*(S/C0-1)):5.1f}")
open(f'{OUT}/l_now_1130.txt','w').write('\n'.join(out)+'\n'); print('\n'.join(out))
