"""강세·약세 나눔이 긴 일봉에서도 같은지, 3개 겹침 뒤 최저까지 거리, 두 종목 이김 확률"""
from r7 import *
FR={'SOXL':(.123,.041),'KORU':(.094,.051)}
for t,b in(('SOXL','SOX'),('KORU','EWY')):
    y,s0=synth(b,t);o=load(t);ref=pd.DatetimeIndex(sorted(set(o.s))).intersection(y.index);a,d,D,k=dayk(y,*FR[t],ref=ref);F=fw(y,a);E=eps(k,a);bl=bull(b).reindex(y.index).shift().fillna(1).values;vol=y.close.pct_change().rolling(20).std().shift().values
    for g,nm in((1,'강세'),(0,'약세')):
        for q in(1,2,3):
            ii=[e[q] for e in E if q in e and bl[e[q]]==g];f=F.iloc[ii];w=lambda c:f'{100*f[c].mean():+.1f}% {(f[c]>0).sum()}/{f[c].notna().sum()}';print(t,nm,q,len(ii),'RSI50',w('x'),'10일',w('f10'),'20일',w('f20'),'-10%지킴',f'{int(f.hold10.sum())}/{f.hold10.notna().sum()}')
    for q in(1,2,3):
        ii=[e[q] for e in E if q in e and bl[e[q]]==0 and vol[e[q]]>=.07];f=F.iloc[ii];w=lambda c:f'{100*f[c].mean():+.1f}% {(f[c]>0).sum()}/{f[c].notna().sum()}';print('  약세·변동 7%↑',q,len(ii),'RSI50',w('x'),'10일',w('f10'),'20일',w('f20'))
    for q in(1,2,3):
        f=F.iloc[[e[q] for e in E if q in e]];w=lambda c:f'{100*f[c].mean():+.1f}% {(f[c]>0).sum()}/{f[c].notna().sum()}';print('  전체',q,len(f),'RSI50',w('x'),'5일',w('f5'),'10일',w('f10'),'20일',w('f20'),'60일',w('f60'),'지킴',f'{int(f.hold10.sum())}/{f.hold10.notna().sum()}','추가하락 가운데',round(100*f.mae.median(),1))
    f=F.iloc[20:];print('  아무 날',{c:(round(100*f[c].mean(),1),round(100*(f[c].dropna()>0).mean())) for c in('x','f5','f10','f20','f60','hold10')})
