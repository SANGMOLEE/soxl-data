"""모든 시각의 앞날 표를 한 번 만들어 둠"""
from eng import *
import sys,time
def full(t,off=0):
    import os
    fn=f'd/full_{t}_{off}.pkl'
    if os.path.exists(fn): return pickle.load(open(fn,'rb'))
    o=load(t,off);s=T(o);B=pd.DataFrame([s.one(i) for i in range(s.n-1)]);pickle.dump((s,B),open(fn,'wb'));return s,B
if __name__=='__main__': t0=time.time();full(sys.argv[1]);print(sys.argv[1],round(time.time()-t0))
