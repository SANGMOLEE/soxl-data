import time,pickle; from engine import *
t0=time.time(); bk=Book(); S=signals(bk); ks,sig,off=pack(S); print('조건',len(ks),'× 청산',len(bk.exits),'=',len(ks)*len(bk.exits),round(time.time()-t0,1),'s')
res={}; base={}
for p in P:
    lo,hi=rng_(bk,p); res[p]=tally(sig,off,bk.R,bk.X,lo,hi,0); base[p]=np.nanmean(bk.R[:,lo:hi],1),np.nanmean(np.where(np.isnan(bk.R[:,lo:hi]),np.nan,bk.R[:,lo:hi]>0),1)
def passed(a,b,basef):
    na,wa,ma,sa=[a[...,i] for i in range(4)]; nb,wb,mb=[b[...,i] for i in range(3)]
    t=(ma-basef[None,:])/(sa/np.sqrt(np.maximum(na,1))+1e-12)
    s1=(na>=30)&(wa>=.8)&(ma>0)&(t>=2); return s1,s1&(nb>=20)&(wb>=.8)&(mb>0),t
s1,s2,t=passed(res['find'],res['check'],base['find'][0]); o=res['old']; s3=s2&(o[...,1]>=.8)&(o[...,2]>0)
print('찾기 합격',s1.sum(),'→ 확인 합격',s2.sum(),'→ 옛 자료까지',s3.sum())
n80=(res['find'][...,0]>=30)&(res['find'][...,1]>=.8); print('찾기에서 승률만 80%↑:',n80.sum(),' 그중 평균 손실',(n80&(res['find'][...,2]<=0)).sum()); 
nc=n80&(res['check'][...,0]>=20); print('  그중 확인 구간 승률 80%↑ 유지',(nc&(res['check'][...,1]>=.8)).sum(),'/',nc.sum(),' 확인에서 평균 이익',(nc&(res['check'][...,1]>=.8)&(res['check'][...,2]>0)).sum())
rows=[]
for k,e in zip(*np.where(s1)):
    x=bk.exits[e]; d=dict(tf=ks[k][0],cond=ks[k][1],reg=ks[k][2],side='롱' if x[0]>0 else '숏',exit=x[1],a=x[2],sl=x[3],t=t[k,e],pass2=s2[k,e],pass3=s3[k,e])
    for p in P: d.update({f'{p}_{c}':res[p][k,e,i] for i,c in enumerate(['n','win','mean','sd','worst'])})
    d['base_check']=base['check'][0][e]; rows.append(d)
df=pd.DataFrame(rows); df.to_csv('pass_stage1.csv',index=False); 
pickle.dump((ks,bk.exits,res,base),open('/tmp/w/res.pkl','wb'))
rg=np.random.default_rng(7); N=[]; T1=time.time()
lf,hf=rng_(bk,'find'); lc,hc=rng_(bk,'check')
for i in range(60):
    a=tally(sig,off,bk.R,bk.X,lf,hf,int(rg.integers(24*30,hf-lf-24*30))//24*24); b=tally(sig,off,bk.R,bk.X,lc,hc,int(rg.integers(24*30,hc-lc-24*30))//24*24)
    q1,q2,_=passed(a,b,base['find'][0]); N.append((q1.sum(),q2.sum()))
    if time.time()-T1>240: break
N=np.array(N); print('가짜 신호',len(N),'회: 찾기 합격 중앙',np.median(N[:,0]),'95%',np.percentile(N[:,0],95),'| 확인까지 중앙',np.median(N[:,1]),'평균',N[:,1].mean(),'95%',np.percentile(N[:,1],95),' 진짜보다 많은 비율',(N[:,1]>=s2.sum()).mean())
np.save('/tmp/w/null.npy',N); print(round(time.time()-t0),'s')
