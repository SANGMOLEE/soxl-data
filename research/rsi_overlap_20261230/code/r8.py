from tab import *;from r1 import *;from r3 import ev
rng=np.random.default_rng(7)
def hold_dd(s,i,q): return s.L[i+1:int(q)+1].min()/s.O[i+1]-1
tot={}
for t in('SOXL','KORU'):
    s,B=full(t);E,_=levels(s,s.o,zones(s.o,22,25,30));yr=B.t.dt.year.values
    print('\n',t)
    for q in(1,2,3):
        ii=np.array(ev(E,q));x=B.x.values[ii];S=np.zeros(5000);S2=np.zeros(5000)
        for y in yr[ii]: P=np.flatnonzero((yr==y)&B.x.notna().values);r=B.x.values[rng.choice(P,5000)];S+=r;S2+=r>0
        dd=np.array([hold_dd(s,i,B.xj.values[i]) for i in ii]);hrs=np.array([(s.ix[int(B.xj.values[i])]-s.ix[i]).total_seconds()/3600 for i in ii]);v=np.sort(x)
        tot.setdefault(q,[]).extend(zip([str(s.o.s.values[i])[:7] for i in ii],x))
        print(f'{q}개 n{len(ii)} 평균 {100*x.mean():+.2f} 승 {(x>0).sum()}/{len(x)} 가운데 {100*np.median(x):+.1f} 빼3 {100*v[:-3].mean():+.2f} 최악 {100*v[0]:.1f} | 아무때 {100*S.mean()/len(ii):+.2f} 승 {S2.mean()/len(ii):.2f} p {(S/len(ii)>=x.mean()).mean():.4f} | 보유 중 가장 깊은 손실 가운데 {100*np.median(dd):.1f} 최대 {100*dd.min():.1f} -10% 넘게 {(dd<-.1).sum()} | 보유 시간 가운데 {np.median(hrs):.0f}시간')
    # 단독·조합 거래(10일 간격)와 같은 해 p for x (x 간격)
    for nm,z in combos(zones(s.o,22,25,30)).items():
        q=s.trades(z,'x');ii=q.i.values;x=B.x.values[ii];S=np.zeros(5000)
        for y in yr[ii]: P=np.flatnonzero((yr==y)&B.x.notna().values);S+=B.x.values[rng.choice(P,5000)]
        print(nm,len(ii),f'{100*x.mean():+.2f} {(x>0).sum()}/{len(x)} p {(S/len(ii)>=x.mean()).mean():.4f}')
# 두 종목 합쳐 달 뭉침 부트스트랩
D={q:pd.DataFrame(v,columns=['m','x']) for q,v in tot.items()};M=sorted(set(D[1].m)|set(D[2].m));S=[]
G={q:{m:g.x.values for m,g in D[q].groupby('m')} for q in D};e=np.array([])
for _ in range(4000):
    w=rng.choice(M,len(M));a=[np.concatenate([G[q].get(m,e) for m in w]) for q in(1,2,3)];S.append([a[1].mean()-a[0].mean(),(a[2].mean()-a[1].mean()) if len(a[2]) else np.nan])
S=np.array(S);print('\n합친 RSI50 청산: ',{q:(len(D[q]),round(100*D[q].x.mean(),2),f'{(D[q].x>0).sum()}/{len(D[q])}') for q in D},'2-1 90%',np.round(100*np.nanpercentile(S[:,0],[5,50,95]),1),'P>0',np.mean(S[:,0]>0),'3-2',np.round(100*np.nanpercentile(S[:,1],[5,50,95]),1),np.nanmean(S[:,1]>0))
