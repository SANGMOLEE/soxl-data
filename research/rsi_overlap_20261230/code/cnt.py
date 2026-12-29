from lib import *
for t in('SOXL','KORU'):
    y=daily(t);r=pd.Series(wilder(y.close.values)[0],y.index)
    print(t,'일봉 전체',y.index[0].date(),{th:int((r<=th).sum()) for th in(20,22,25,28,30,32,35)},'가장 낮은 날',r.nsmallest(5).round(1).to_dict())
    o=build(hourly(t),y);o=o[o.index>='2022-01-01']
    for th in(20,22,25,30):
        a,b,c=o.R1<=th,o.R4<=th,o.RD<=th
        def ep(z,gap=24):
            i=np.flatnonzero(z.values);return 0 if len(i)==0 else 1+int((np.diff(i)>gap).sum())
        print(t,th,'시간/묶음(24봉 끊김) 1h',a.sum(),ep(a),'4h',b.sum(),ep(b),'D',c.sum(),ep(c),'| 1h+4h',(a&b).sum(),ep(a&b),'1h+D',(a&c).sum(),ep(a&c),'4h+D',(b&c).sum(),ep(b&c),'셋',(a&b&c).sum(),ep(a&b&c))
    print(o[['R1','R4','RD']].min().round(1).to_dict(), 'RD≤30 묶음 시작', [str(x)[:13] for x in o.index[(o.RD<=30)&~((o.RD<=30).shift(24).fillna(False).astype(bool))]][:40])
