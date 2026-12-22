"""엔진 검산: 무작위 매매 400개를 느린 방식으로 다시 셈해 맞춰 본다."""
from engine import *
bk=Book(); f=bk.f; t,o,h,l=[f[x].values for x in 'tohl']; g=np.random.default_rng(1); bad=0; n=0
for _ in range(400):
    e=g.integers(len(bk.exits)); i=g.integers(3000,len(bk.T)-24*31); side,kind,a,b=bk.exits[e]
    if bk.ent[i]<0: continue
    j=bk.ent[i]; p=o[j]; assert t[j]>=bk.T[i]
    if kind=='hold':
        k=j
        while k<len(t) and t[k]<t[j]+a*H: k+=1
        if k>=len(t): continue
        px=o[k]
    else:
        k=j; px=None
        while px is None:
            if t[k]>=t[j]+30*D: px=o[k]; break
            if b==b:
                s=p*(1-side*b)
                if (l[k]<=s if side>0 else h[k]>=s): px=s if k==j else (min(s,o[k]) if side>0 else max(s,o[k])); break
            q=p*(1+side*a)
            if (h[k]>=q if side>0 else l[k]<=q): px=q; break
            k+=1
    r=side*(px/p-1)-COST; n+=1
    if abs(r-bk.R[e,i])>1e-5: bad+=1; print(bk.exits[e],i,r,bk.R[e,i])
print('검산',n,'건, 어긋남',bad)
print(bk.d1.tail(6)); print('손실 많은 봉 간격(h):',np.diff(t).max()/H)
