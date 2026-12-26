import subprocess,numpy as np,time,os; from desc import *
TOM=dict(dur=1.4,a=.1525,depth=.23,fb=120,fr=135,sb=.36,sr=.25,d0=5,d1=22,dr0=.8,cav=.15,leak=0,r0=.35,ms=.045,vs=5,ks=3e6,al=1.8,hy=.15,tm=60,fmax=6000,mic=.75,wires=0,wgap=0,wm=0,wf=0,wd=0,wk=0,hoop=0,seed=1,cs=1,sbend=.006,md=1.7)
def drum(**k):
    p={**TOM,**k}; fn=f'/tmp/d{time.time_ns()}_{os.getpid()}.f32'; r=subprocess.run(['./drum',fn]+[f'{a}={b}' for a,b in p.items()],capture_output=True,text=True)
    if r.returncode: print(r.stderr.strip()); return np.zeros((4800,5))+1e-9
    x=np.fromfile(fn,'<f4').reshape(-1,5).astype(float); os.remove(fn); return x
if __name__=='__main__':
    for vs in (1.5,5,10):
        t=time.time(); x=drum(vs=vs); show(f'tom v{vs} {time.time()-t:.1f}s',desc(x[:,:2]))
    SN=dict(dur=.8,a=.1778,depth=.14,fb=185,fr=290,sb=.36,sr=.11,d0=16,d1=30,dr0=1.3,cav=.3,r0=.12,fmax=7000,mic=.8,wires=.045,wgap=2e-5,wf=90,wd=60,wk=2e5,wm=1,cs=2,tm=40)
    for vs in (1.,4,10):
        t=time.time(); x=drum(**{**SN,'vs':vs}); show(f'snare top v{vs} {time.time()-t:.1f}s',desc(x[:,0])); show('  bottom',desc(x[:,2])); show('  wires',desc(x[:,3]))
    KK=dict(dur=.9,a=.2794,depth=.42,fb=38,fr=48,sb=.5,sr=.36,d0=14,d1=60,cav=.03,r0=.1,ms=.11,ks=4e5,al=1.6,sbend=.02,fmax=3500,mic=.3,tm=30,cs=3)
    for vs in (1.5,4,8):
        t=time.time(); x=drum(**{**KK,'vs':vs}); show(f'kick v{vs} {time.time()-t:.1f}s',desc(x[:,0]))
