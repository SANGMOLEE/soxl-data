from eng import *
import sys
pd.set_option('display.width',250);pd.set_option('display.max_columns',40)
SETS={'본(22·25·30)':(22,25,30),'말씀(22)':(22,22,22),'25':(25,25,25),'30':(30,30,30),'좁게(20·22·28)':(20,22,28)}
def combos(Z):
    a,b,c=Z;return {'1h':a,'4h':b,'D':c,'1h+4h':a&b,'1h+D':a&c,'4h+D':b&c,'셋':a&b&c}
def line(q):
    if len(q)==0: return {'n':0}
    m=lambda c,f=np.nanmean:round(100*f(q[c].dropna()),1) if q[c].notna().any() else np.nan
    r={'n':len(q)}
    for c in('f5','f10','f20'): v=q[c].dropna();r[c]=round(100*v.mean(),1) if len(v) else np.nan;r[c+'승']=f"{int((v>0).sum())}/{len(v)}"
    v=np.sort(q.f10.dropna().values);r['f10중앙']=round(100*np.median(v),1) if len(v) else np.nan;r['빼3']=round(100*v[:-3].mean(),1) if len(v)>3 else np.nan;r['최악10']=round(100*v[0],1) if len(v) else np.nan
    if 'mae' in q: r['추가하락중앙']=m('mae',np.median);r['추가하락최대']=m('mae',np.min);r['최대상승중앙']=m('mfe',np.median);h=q.hold10.dropna();r['-10지킴']=f"{int(h.sum())}/{len(h)}";u=q.up1st.dropna();r['+10먼저']=f"{int(u.sum())}/{len(u)}"
    return r
if __name__=='__main__':
    for t in('SOXL','KORU'):
        o=load(t);s=T(o)
        # 바탕: 아무 시각
        B=[s.one(i) for i in range(0,s.n-1,7)];B=pd.DataFrame(B);print('\n=====',t,o.index[0],o.index[-1]);print('아무 때',line(B),'x',round(100*B.x.mean(),2))
        print('켜진 비율%',{k:round(100*float(np.mean(z)),2) for k,z in combos(zones(o,22,25,30)).items()})
        for nm,th in SETS.items():
            Z=zones(o,*th);R=[]
            for k,z in combos(Z).items():
                q=s.trades(z);x=s.trades(z,'x');d=line(q);v=x.x.dropna() if len(x) else pd.Series(dtype=float);d.update({'RSI50':round(100*v.mean(),2) if len(v) else np.nan,'RSI50승':f"{int((v>0).sum())}/{len(v)}"});R.append({'조합':k,**d})
            print('--',nm);print(pd.DataFrame(R).to_string(index=False))
