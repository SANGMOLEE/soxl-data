"""사후 단계: 같은 장세에서 아무 때나 들어간 것보다 나은가(장세 맞춤 기준선) + 세 구간 모두 80%·이익."""
import time; from engine import *
bk=Book(); S=signals(bk); ks,sig,off=pack(S); G=regimes(bk); ex=bk.exits
rg={p:rng_(bk,p) for p in P}
BM={p:{g:np.nanmean(np.where(m[a:b][None,:],bk.R[:,a:b],np.nan),1) for g,m in G.items()} for p,(a,b) in rg.items()}
BW={p:{g:np.nanmean(np.where(m[a:b][None,:]&~np.isnan(bk.R[:,a:b]),bk.R[:,a:b]>0,np.nan),1) for g,m in G.items()} for p,(a,b) in rg.items()}
base={p:np.array([BM[p][k[2]] for k in ks]) for p in P}; bw={p:np.array([BW[p][k[2]] for k in ks]) for p in P}
def run(sh): return {p:tally(sig,off,bk.R,bk.X,*rg[p],sh[p]) for p in P}
def tt(x,b): return (x[...,2]-b)/(x[...,3]/np.sqrt(np.maximum(x[...,0],1))+1e-3/np.sqrt(np.maximum(x[...,0],1)))
def strict(r):
    f,c,o=r['find'],r['check'],r['old']; w=lambda x,n:(x[...,0]>=n)&(x[...,1]>=.8)&(x[...,2]>0)
    a=w(f,30)&(tt(f,base['find'])>=2); b=a&w(c,20)&(tt(c,base['check'])>=2); d=b&w(o,20); return a,b,d
r=run({p:0 for p in P}); a,b,d=strict(r); print('엄격: 찾기',a.sum(),'확인',b.sum(),'옛 자료까지',d.sum())
rows=[]
for k,e in zip(*np.where(b)):
    x=ex[e]; q=dict(tf=ks[k][0],cond=ks[k][1],reg=ks[k][2],side='롱' if x[0]>0 else '숏',exit=x[1],a=x[2],sl=x[3],old_ok=d[k,e])
    for p in P: q.update({f'{p}_{c}':r[p][k,e,i] for i,c in enumerate(['n','win','mean','sd','worst'])}); q[p+'_base']=base[p][k,e]; q[p+'_bwin']=bw[p][k,e]; q[p+'_t']=tt(r[p],base[p])[k,e]
    rows.append(q)
df=pd.DataFrame(rows); df.to_csv('pass_strict.csv',index=False)
g=np.random.default_rng(11); N=[]; t0=time.time()
while time.time()-t0<50:
    s={p:int(g.integers(24*30,b_-a_-24*30))//24*24 for p,(a_,b_) in rg.items()}; q=strict(run(s)); N.append([z.sum() for z in q])
N=np.array(N); print('가짜',len(N),'회 중앙',np.median(N,0),'95%',np.percentile(N,95,axis=0),'진짜 이상 비율',(N>=[a.sum(),b.sum(),d.sum()]).mean(0))
pd.set_option('display.width',260,'display.max_rows',300)
z=df[df.old_ok].copy(); print(z.groupby(['side','tf','cond','reg']).size().sort_values(ascending=False).head(50).to_string())
z['m3']=z[['find_mean','check_mean','old_mean']].min(axis=1)
c=['side','tf','cond','reg','exit','a','sl','old_n','old_win','old_mean','find_n','find_win','find_mean','check_n','check_win','check_mean','check_base','check_t','m3']
print(z.sort_values('m3',ascending=False)[c].round(3).head(50).to_string())
