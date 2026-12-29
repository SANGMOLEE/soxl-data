from tab import *;from r1 import *
def L2(q): 
    d=line(q);v=q.x.dropna();d['RSI50']=round(100*v.mean(),2) if len(v) else np.nan;d['RSI50승']=f"{int((v>0).sum())}/{len(v)}";return {k:d.get(k) for k in('n','f5','f5승','f10','f10승','f20','f20승','추가하락중앙','-10지킴','+10먼저','RSI50','RSI50승')}
def ev(E,k): return [e[k] for e in E if k in e]
if __name__=='__main__':
    A={}
    for t in('SOXL','KORU'):
        s,B=full(t);o=s.o;Z=zones(o,22,25,30);E,k=levels(s,o,Z);A[t]=(s,B,E);yr=B.t.dt.year
        vg=o.vol.values[:len(B)]>=.07;bg=o.bull.values[:len(B)]==1
        print('\n=====',t,'지금 장세',o.bull.iloc[-1],'변동',round(o.vol.iloc[-1],3))
        R=[]
        for nm,m in (('강세장',bg),('약세장',~bg),('약세장·변동 큼',~bg&vg),('약세장·변동 작음',~bg&~vg),('강세장·변동 큼',bg&vg),('강세장·변동 작음',bg&~vg)):
            R.append({'구간':nm,'때':'아무 때',**L2(B[m].iloc[::7])})
            for q in(1,2,3): R.append({'구간':nm,'때':f'{q}개',**L2(B.iloc[[i for i in ev(E,q) if m[i]]])})
        print(pd.DataFrame(R).to_string(index=False))
        R=[]
        for y in range(2022,2027):
            for q in(1,2,3): R.append({'해':y,'때':f'{q}개',**L2(B.iloc[[i for i in ev(E,q) if yr[i]==y]])})
        print(pd.DataFrame(R).to_string(index=False))
        # 조합별 강세·약세
        R=[]
        for nm,z in combos(Z).items():
            x=s.trades(z);i=x.i.values
            for g,m in(('강세',bg),('약세',~bg)): R.append({'조합':nm,'장세':g,**L2(B.iloc[i[m[i]]])})
        print(pd.DataFrame(R).to_string(index=False))
        # 나눠 사기
        r=[]
        for e in E:
            i=e[1];a=i+1;j10=s.end(i,10)
            if j10<0: continue
            u=np.flatnonzero(s.R1[a:j10+1]>=50);jx=a+u[0] if len(u) else j10
            row={'t':B.t[i]}
            for nm,j in(('x',jx),('h',j10)):
                P=s.C[j];f=lambda en:(P/en-1-COST) if en else 0.
                buy=lambda q:(s.O[e[q]+1] if q in e and e[q]+1<=j else None)
                L=s.L[a:j+1];O=s.O[a:j+1];e0=s.O[a]
                def lim(d):
                    w=np.flatnonzero(L<=e0*(1-d));return min(e0*(1-d),O[w[0]]) if len(w) else None
                row[nm+'한번1']=f(buy(1));row[nm+'한번2']=f(buy(2)) if buy(2) else np.nan;row[nm+'겹침3분']=(f(buy(1))+f(buy(2))+f(buy(3)))/3;row[nm+'반반(1,2개)']=(f(buy(1))+f(buy(2)))/2;row[nm+'값3분']=(f(e0)+f(lim(.05))+f(lim(.10)))/3;row[nm+'채움겹침']=(1+(buy(2) is not None)+(buy(3) is not None))/3;row[nm+'채움값']=(1+(lim(.05) is not None)+(lim(.10) is not None))/3
            r.append(row)
        r=pd.DataFrame(r)
        for nm in('x','h'):
            print({'x':'RSI50 또는 10거래일','h':'10거래일'}[nm],[(c[1:],len(r[c].dropna()),f"승 {100*(r[c].dropna()>0).mean():.0f}%",f"{100*r[c].mean():+.2f}%",f"최악 {100*r[c].min():.0f}%") for c in r.columns if c[0]==nm])
    pickle.dump(A,open('d/A.pkl','wb'))
