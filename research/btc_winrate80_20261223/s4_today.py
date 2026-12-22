"""사후 보조: 오늘 상황(하락 뒤 첫 급등일), 흔한 조건의 실제 승률, 함정 예시, MVRV 장기 보유, 펀딩비, 독립 사건 수, 레버리지."""
from s3_final import *
d=bk.d1.copy(); 
def at(m,b=d,st=D):
    t=b.index.values[m.fillna(False).values.astype(bool)]+st; i=np.searchsorted(T,t); i=i[i<len(T)]; return i[np.isin(T[i],t)]
r=d.c.pct_change(); dn=(r<0).astype(int); rd=dn.groupby((dn==0).cumsum()).cumsum(); m50,m200=d.c.rolling(50).mean(),d.c.rolling(200).mean(); bear=(d.c<m50)&(d.c<m200); dd=d.c/d.h.rolling(30).max()-1
wl=lambda r:f'{int((r>0).sum())}/{len(r)} {np.mean(r>0)*100:3.0f}% {r.mean()*100:+5.1f}% (최악 {r.min()*100:+.0f}%)' if len(r) else '-'
print('=== 오늘과 닮은 날: 이틀 이상 하락 뒤 첫 큰 상승일, 50·200일선 아래. 2012-07 이후 전체')
for th in (.05,.06):
    x=bear&(rd.shift(1)>=2)&(r>=th); i=at(x); print(f'\n+{th*100:.0f}%↑: {len(i)}건', [str(pd.to_datetime(T[j]-D,unit="ms").date()) for j in i])
    for side,sn in ((1,'롱'),(-1,'숏')):
        print(sn,'보유:',' | '.join(f'{h//24}일 {wl(bk.R[eid(side,"hold",h),trades(i,eid(side,"hold",h))])}' for h in (24,72,168,336,720)))
        for a,b in ((.02,None),(.03,None),(.05,None),(.02,.05),(.03,.05),(.03,.08),(.03,.10),(.05,.05),(.05,.10),(.03,.15)):
            e=eid(side,'tpsl',a,b); q=trades(i,e); q0=q[T[q]>=P['find'][0]]; print(f'  {sn} 익절{a*100:.0f}%/손절{"없음" if b is None else f"{b*100:.0f}%"}: 전체 {wl(bk.R[e,q])} | 2017-08 이후 {wl(bk.R[e,q0])}')
x=bear&(rd.shift(1)>=2)&(r>=.05)&(dd<=-.2); i=at(x); print('\n위 조건 + 30일 고점 대비 -20%↓:',len(i),[f'{sn} {a}/{b}: {wl(bk.R[eid(s,"tpsl",a,b),trades(i,eid(s,"tpsl",a,b))])}' for s,sn in ((1,'롱'),(-1,'숏')) for a,b in ((.03,None),(.03,.10),(.05,.10))])
print('\n=== 흔한 조건의 실제 승률 (전체 장세, 2012~17 / 2017~21 / 2022~26)')
for tf,c,s in (('1일','RSI14<30',1),('1일','RSI14>70',-1),('1일','RSI2<10',1),('4시간','RSI14<30',1),('1시간','RSI14<30',1),('4시간','RSI14>70',-1),('1일','볼린저 z<-2',1),('1일','20>50 골든크로스',1),('1일','20<50 데드크로스',-1),('1일','5연속 하락',1),('1일','MVRV<1.0',1)):
    for k,a,b in (('hold',168,None),('tpsl',.05,.05),('tpsl',.03,.10)):
        e=eid(s,k,a,b); print(f'{tf} {c} {"롱" if s>0 else "숏"} {"7일 보유" if k=="hold" else f"익절{a*100:.0f}/손절{b*100:.0f}"}:',' / '.join(wl(bk.R[e,trades(S[(tf,c,"전체")],e,p)]) for p in P))
print('\n=== 함정: 아무 때나 진입(모든 정각)')
for s,sn in ((1,'롱'),(-1,'숏')):
    for a,b in ((.01,.15),(.01,None),(.02,.15),(.05,.05)):
        e=eid(s,'tpsl',a,b); print(sn,a,b,' / '.join(f'{np.nanmean(np.where(np.isnan(x),np.nan,x>0))*100:.0f}% {np.nanmean(x)*100:+.2f}%' for x in (bk.R[e,slice(*rng_(bk,p))] for p in P)))
print('\n=== 독립 사건 수(신호가 30일 넘게 끊기면 새 사건)와 레버리지')
for nm,k,s,a in (('A','RSI14>75|200일선 위',1,.05),('A3','RSI14>75|200일선 위',1,.03),('B','30봉 고점 대비 -30%↓|200일선 아래',1,.03),('C','20봉 신고가|200일선 위',1,.03)):
    c,g=k.split('|'); i=S[('1일',c,g)]; e=eid(s,'tpsl',a); q=trades(i,e); ev=np.concatenate([[0],np.cumsum(np.diff(T[q])>30*D)]); R_=bk.R[e,q]; M=np.array([mae(z,e) for z in q])
    print(nm,'매매',len(q),'사건',ev[-1]+1,'손실이 난 사건',len(set(ev[R_<=0])),'| 전체 승률',f'{np.mean(R_>0)*100:.1f}% 평균 {R_.mean()*100:+.2f}%','| 평가손이 -10/-20/-33% 넘은 비율',[f'{np.mean(M<=-v)*100:.0f}%' for v in (.1,.2,.33)],'| 비용 0.3%면 평균',f'{(R_.mean()-.0015)*100:+.2f}%')
    if nm=='B': print('  시작일:',[str(pd.to_datetime(T[q[np.argmax(ev==v)]],unit="ms").date()) for v in range(ev[-1]+1)]); print('  손실:',[(str(pd.to_datetime(T[z],unit="ms").date()),round(float(bk.R[e,z])*100,1)) for z in q if bk.R[e,z]<=0]); print('  2026:',[(str(pd.to_datetime(T[z],unit="ms").date()),round(float(bk.o[bk.ent[z]])),round(float(bk.R[e,z])*100,1),round(mae(z,e)*100,1)) for z in q if T[z]>=ms('2026-01-01')])
    if nm=='A': print('  손실:',[(str(pd.to_datetime(T[z],unit="ms").date()),round(float(bk.R[e,z])*100,1)) for z in q if bk.R[e,z]<=0])
print('\n=== MVRV 낮을 때 사서 오래 보유 (하루 단위, 겹침 있음)')
mv=pd.DataFrame(json.load(open(RAW+'mvrv.json'))['data']); mv=pd.Series(mv.CapMVRVCur.astype(float).values,index=[ms(z[:10]) for z in mv.time]).reindex(d.index-D); mv.index=d.index
for th in (.8,.9,1.0):
    for h in (90,180,365):
        f_=(d.c.shift(-h)/d.c-1)[(mv<th)].dropna(); ev=np.cumsum(np.diff(np.concatenate([[0],f_.index.values]))>60*D); print(f'MVRV<{th} {h}일 뒤: {np.mean(f_>0)*100:.0f}% (일수 {len(f_)}, 사건 {len(set(ev))}) 중앙 {f_.median()*100:+.0f}% 최악 {f_.min()*100:+.0f}% | 아무 날 {np.mean((d.c.shift(-h)/d.c-1).dropna()>0)*100:.0f}%')
print('\n=== 펀딩비(바이낸스, 2020~2026-11): 하루 평균이 음수인 날 다음 롱 / 매우 높은 날 다음 숏')
fu=pd.read_csv(RAW+'funding.csv',header=None); fd=fu.groupby(fu[0]//D*D)[2].mean().reindex(d.index); print('평균 펀딩 8시간당',f'{fu[2].mean()*100:.4f}%')
for nm,x,s in (('펀딩<0 롱',fd<0,1),('펀딩<-0.005% 롱',fd<-5e-5,1),('펀딩>0.05% 숏',fd>5e-4,-1)):
    i=at(x)
    for k,a,b in (('hold',168,None),('tpsl',.03,None),('tpsl',.03,.10),('tpsl',.05,.05)):
        e=eid(s,k,a,b); print(nm,k,a,b,' / '.join(wl(bk.R[e,trades(i,e,p)]) for p in ('find','check')))
