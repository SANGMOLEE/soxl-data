"""토스 화면처럼 정규장 09:30부터 끊은 1시간봉으로 SOXL 본 셈 되풀이"""
from r1 import *;from r3 import L2,ev
m=pd.read_csv('/mnt/project-files/rule_lab/toss_data/toss_SOXL_15m.csv.gz');m.index=pd.to_datetime(m.time,unit='s',utc=True).dt.tz_convert(NY);m=m[['open','high','low','close']]
# 멈춘 주간은 시간봉 자료(이미 메움)로 갈음
H=hourly('SOXL');a,b=pd.Timestamp('2024-07-25 09:00',tz=NY),pd.Timestamp('2024-08-02 20:00',tz=NY);m=pd.concat([m[m.index<a],H[(H.index>=a)&(H.index<b)],m[m.index>=b]]).sort_index()
y=daily('SOXL')
mi=m.index.hour*60+m.index.minute;rth=(mi>=570)&(mi<960);lab=np.where(rth,(mi-570)//60*60+570,mi//60*60);loc=m.index.tz_localize(None);key=(loc.normalize()+pd.to_timedelta(lab,unit='m')).values
last=np.r_[key[1:]!=key[:-1],True];o=m.groupby(key).agg({'open':'first','high':'max','low':'min','close':'last'});o.index=m.index[np.flatnonzero(np.r_[True,key[1:]!=key[:-1]])]
o['R1']=wilder(o.close.values)[0]
b4=loc.floor('4h').values;g=m.close.groupby(b4).last();r,U,D=wilder(g.values);k=np.searchsorted(g.index.values,b4[last]);c=o.close.values;q=np.full(len(o),np.nan);z=k>0;q[z]=prov(U[k[z]-1],D[k[z]-1],g.values[k[z]-1],c[z]);o['R4']=q
s_=sess(m.index[last]);r,U,D=wilder(y.close.values);k=np.searchsorted(y.index.values,s_.values);q=prov(U[k-1],D[k-1],y.close.values[k-1],c);e=m.index[last];em=e.hour*60+e.minute;done=(em>=945)&(em<1200);kk=np.minimum(k,len(y)-1);o['RD']=np.where(done,r[kk],q);o['s']=s_
o=o[o.index>='2022-01-01'];s=T(o);R=[]
for th in((22,25,30),(20,22,28),(25,25,25),(30,30,30)):
    E,_=levels(s,o,zones(o,*th))
    for k in(1,2,3): R.append({'문턱':str(th),'때':k,**L2(pd.DataFrame([s.one(i) for i in ev(E,k)]) if ev(E,k) else pd.DataFrame(columns=['f5','f10','f20','x','mae','mfe','hold10','up1st']))})
print(pd.DataFrame(R).to_string(index=False))
