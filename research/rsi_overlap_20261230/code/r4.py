from tab import *;from r1 import *;from r3 import L2,ev
# 민감도: 4시간봉 시작 밀기, 닫힌 봉만, 문턱
import warnings;warnings.filterwarnings('ignore')
for t in('SOXL','KORU'):
    s,B=full(t);R=[]
    def add(nm,Z):
        E,k=levels(s,s.o,Z)
        for q in(1,2,3): R.append({'바꾼 것':nm,'때':f'{q}개',**L2(B.iloc[ev(E,q)])})
    o=s.o;add('기준',zones(o,22,25,30))
    for off in(1,2,3): p=load(t,off);add(f'4시간봉 {off}시간 밀기',((o.R1<=22).values,(p.R4<=25).values,(o.RD<=30).values))
    add('닫힌 봉만',((o.R1<=22).values,(o.C4<=25).values,(o.CD<=30).values))
    for th in((20,22,28),(20,20,30),(22,22,22),(25,25,25),(30,30,30),(18,22,30),(25,28,33)): add(str(th),zones(o,*th))
    print('=====',t);print(pd.DataFrame(R).to_string(index=False))
