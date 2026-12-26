import subprocess,numpy as np,sys,time; from desc import *
def plate(dur,h,dia,dome,bell,sx,sy,mom,tau,nl,gap,K,seed,cs,T):
    fn=f'/tmp/p{time.time_ns()}.f32'; r=subprocess.run(['./plate',fn]+[str(a) for a in (dur,h,dia,dome,bell,sx,sy,mom,tau,nl,gap,K,seed,cs,*T)],capture_output=True,text=True)
    if r.returncode: print(r.stderr.strip()); return np.zeros((4800,2))+1e-9
    import os; x=np.fromfile(fn,'<f4').reshape(-1,2).astype(float); os.remove(fn); return x
TC=[7,7,7,5,4.5,5,3.8,2.8,1.9,1.2]
if __name__=='__main__':
    t=time.time(); 
    for mom,tau in ((.05,.0006),(.15,.00045),(.4,.00035)): 
        for nl in (0,1): show(f'crash p{mom} nl{nl}',desc(plate(2,.0008,.43,.012,.012,.2,.3,mom,tau,nl,0,0,1,1,TC)))
    print(time.time()-t)
