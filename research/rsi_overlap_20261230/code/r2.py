from tab import *;from r1 import *
rng=np.random.default_rng(1)
def excl(s,B,Z):
    """묶음마다 k가 처음 1,2,3 된 시각. 묶음끼리 10거래일은 떼지 않음(묶음 수 그대로)"""
    E,k=levels(s,s.o,Z);return E,k
for t in('SOXL','KORU'):
    s,B=full(t);o=s.o;Z=zones(o,22,25,30);E,k=excl(s,B,Z);n=len(E)
    print('\n=====',t,'묶음',n,'→2개',sum(2 in e for e in E),'→3개',sum(3 in e for e in E))
    mx=[3 if 3 in e else 2 if 2 in e else 1 for e in E]
    R=[]
    for nm,ii in(('1개 된 때(모두)',[e[1] for e in E]),('  그중 1개로 끝난 묶음',[e[1] for e,m in zip(E,mx) if m==1]),('  그중 2개 이상으로 간 묶음',[e[1] for e,m in zip(E,mx) if m>=2]),('2개 된 때',[e[2] for e in E if 2 in e]),('3개 된 때',[e[3] for e in E if 3 in e])):
        q=B.iloc[ii];d=line(q);v=q.x.dropna();d.update({'RSI50':round(100*v.mean(),2),'RSI50승':f"{int((v>0).sum())}/{len(v)}"});R.append({'때':nm,**d})
    print(pd.DataFrame(R).to_string(index=False))
    # 2개가 된 때의 짝
    P={}
    for e in E:
        if 2 in e: i=e[2];nm='+'.join(a for a,z in zip(('1h','4h','D'),Z) if z[i]);P.setdefault(nm,[]).append(i)
    print(pd.DataFrame([{'짝':a,**line(B.iloc[ii]),'RSI50':round(100*B.iloc[ii].x.mean(),2)} for a,ii in P.items()]).to_string(index=False))
    # 시간마다: 그 순간 k개일 때(묶음으로 뭉친 평균)
    r=[]
    for q in(0,1,2,3):
        m=(k[:len(B)]==q);b=B[m];r.append({'k':q,'시간':int(m.sum()),'거래일 수':o.s.values[:len(B)][m].astype('datetime64[D]').astype(str).tolist().__len__() and len(set(o.s.values[:len(B)][m])),**{c:round(100*b.groupby(o.s.values[:len(B)][m])[c].mean().mean(),1) for c in('f5','f10','f20','x')},'10일 이김%':round(100*(b.f10>0).groupby(o.s.values[:len(B)][m]).mean().mean()),'-10지킴%':round(100*b.hold10.groupby(o.s.values[:len(B)][m]).mean().mean())})
    print(pd.DataFrame(r).to_string(index=False))
    # 가짜(같은 해 아무 시각) p: 겹치지 않는 거래 목록으로
    yr=B.t.dt.year.values;rg=o.bull.values[:len(B)];
    for key,lab in((yr,'같은 해'),(yr*10+rg,'같은 해·같은 장세')):
        out=[]
        for nm,z in combos(Z).items():
            q=s.trades(z);q=q[q.f10.notna()];ii=q.i.values;g={}
            row={'조합':nm,'n':len(q)}
            pools={y:np.flatnonzero((key==y)&B.f10.notna().values) for y in set(key[ii])}
            for c in('f5','f10','f20','hold10'):
                v=B[c].values;S=np.zeros(5000)
                for y in key[ii]: S+=np.nan_to_num(v[rng.choice(pools[y],5000)])
                S/=len(ii);a=np.nanmean(v[ii]);row[c]=round(100*a,1);row[c+' 아무때']=round(100*S.mean(),1);row[c+' p']=round((S>=a).mean(),3)
            out.append(row)
        print(lab);print(pd.DataFrame(out).to_string(index=False))
