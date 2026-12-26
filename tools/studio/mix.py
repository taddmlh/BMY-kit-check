import numpy as np,struct,sys; from scipy.signal import butter,sosfilt,fftconvolve; from scipy.fft import rfft,irfft
from desc import FC,desc,show; from look import ref
SR=48000; VC=[28,46,66,82,102,116]; RG=[(0,37),(38,56),(57,74),(75,92),(93,109),(110,127)]
db=lambda x:20*np.log10(max(float(x),1e-9)); cv=lambda v:36*np.log10(v/127)
def filt(x,k,f,o=2): return sosfilt(butter(o,f,k,fs=SR,output='sos'),x,axis=0)
def fir(g):                                                     # smooth tone curve (dB at the nine bands) as a minimum-phase filter
    N=8192; f=np.fft.rfftfreq(N,1/SR); G=np.interp(np.log(np.maximum(f,20)),np.log(FC),g)/20*np.log(10); c=irfft(G,N); c[1:N//2]*=2; c[N//2+1:]=0; return irfft(np.exp(rfft(c)),N)[:4096]*np.r_[np.ones(3072),np.linspace(1,0,1024)]
eq=lambda x,h:np.stack([fftconvolve(x[:,c],h)[:len(x)] for c in range(x.shape[1])],1)
# small wood room 6.4 x 4.8 x 2.9 m: image sources plus a short decaying tail, all calculated
def room(pos,seed,rt=.32):
    L=np.array([6.4,4.8,2.9]); ears=np.array([[2.9,2.0,1.9],[3.5,2.0,1.9]]); n=int(.55*SR); h=np.zeros((n,2)); r=np.random.default_rng(77); s=np.array(pos)
    for ix in range(-2,3):
        for iy in range(-2,3):
            for iz in range(-2,3):
                k=abs(ix)+abs(iy)+abs(iz)
                if not 0<k<4: continue
                im=np.array([(ix*L[0]+(s[0] if ix%2==0 else L[0]-s[0])),(iy*L[1]+(s[1] if iy%2==0 else L[1]-s[1])),(iz*L[2]+(s[2] if iz%2==0 else L[2]-s[2]))])
                for e in (0,1):
                    d=np.linalg.norm(im-ears[e]); a=.62**k/d; t=d/343*SR-60; i=int(t); w=2+3*k; h[max(i,0):max(i,0)+w,e]+=a*np.hanning(w+2)[1:-1]/np.hanning(w+2).sum()
    t=np.arange(n)/SR; tail=r.standard_normal((n,2))*np.exp(-6.91*t/rt)[:,None]*np.clip((t-.008)/.02,0,1)[:,None]; tail=filt(tail,'lowpass',5200,1); h/=np.sqrt((h**2).sum()/2); tail/=np.sqrt((tail**2).sum()/2); h=h+.75*tail; return filt(h/np.sqrt((h**2).sum()/2),'highpass',130,2)
# name: notes, level vs snare, choke, left-right (dB), room level dB, room position, extra stick level dB, length s, tone trim
K={'kick':([36,96,97],3.5,0,0,-20,(3.2,2.6,.3),-26,.75),'stick':([37,100,101],-8,0,.8,-13,(3.0,2.5,.7),None,.35),'snare':([38,92,93,94,95],0,0,.8,-14,(3.0,2.5,.7),-20,.8),'rim':([40,104],.5,0,.8,-13,(3.0,2.5,.7),-20,.9),
   'chh':([42,88,89,90,91],-14.5,1,2.5,-17,(2.6,2.6,.9),None,.42),'ohh':([46,102,103],-10.5,1,2.5,-17,(2.6,2.6,.9),None,1.9),'floor':([43,108],2,0,-4,-16,(3.8,2.5,.6),-22,1.6),'mid':([47,107],2,0,-1.8,-16,(3.4,2.9,.9),-22,1.4),'high':([48,106],2,0,2,-16,(3.0,2.9,.9),-22,1.2),
   'crash':([49,105],-6.5,0,2,-16,(2.7,3.0,1.4),None,3.7),'ride':([51,98,99],-15.5,0,-3,-17,(3.8,3.0,1.3),None,2.9)}
def stick(li,vi):                                              # side stick: wood stick bar modes, hoop and shell, plus a hand-damped head
    r=np.random.default_rng(7*vi+li+5); fs=np.array([205,372,640,985,1460,1530,2210,2890,3660,4550,5620,6900,8300,9900]); am=np.array([.55,.75,.5,.7,1,.8,.6,.65,.55,.6,.55,.4,.3,.2])*np.exp(.25*r.standard_normal(14)); T=np.array([.17,.15,.16,.15,.14,.12,.11,.10,.09,.08,.07,.06,.05,.04])
    t=np.arange(int(.35*SR))/SR; q=li/5; tau=.00024-.00012*q; n=int(tau*SR)+2; F=np.sin(np.pi*np.arange(n)/n); fr=fs*(1+.006*(r.random(14)-.5)); x=sum(a*np.sin(2*np.pi*f*t)*np.exp(-6.91*t/d) for a,f,d in zip(am,fr,T)); x=fftconvolve(x,F)[:len(t)]
    b=np.zeros(len(t)); i=int((.0055+.0015*r.random())*SR); b[i:]=x[:-i]; return (x+.12*(1-q)*b)[:,None]
def dry(nm,vi,li):
    if nm=='stick': return stick(li,vi)
    x=np.load(f'raw/{nm}_{vi}_{li}.npy')
    if x.shape[1]==2: m=(x[:,:1]+x[:,1:])/2; s=(x[:,:1]-x[:,1:])/2; return np.hstack([m+.55*s,m-.55*s])
    if nm=='kick': y=x[:,0]+.35*x[:,2]
    elif nm in('snare','rim'): y=filt(x[:,0],'highpass',110,3)+WB*filt(x[:,2],'highpass',300,2)+WW*filt(x[:,3],'highpass',500,2)+(HP*x[:,1] if nm=='rim' else 0)
    else: y=x[:,0]+.25*x[:,2]
    return y[:,None]
WB,WW,HP=.55,.10,25.
CAL={}
def cal(nm):
    r=ref(nm)[0]; a=np.mean([desc(dry(nm,vi,li))[0] for vi in range(min(2,len(K[nm][0]))) for li in (2,3,4)],0); g=r-a; g=np.clip(g-np.median(g[2:8]),-16,MAXG.get(nm,12)); return g
MAXG={'kick':11,'floor':9,'mid':9,'high':8}
VO={}; SL={'crash':.42,'ohh':.45,'ride':.45,'chh':.7}
def voice(nm,h):
    g=voice1(nm,h,None); return np.clip(g+voice1(nm,h,g),-12,12)
def voice1(nm,h,g0):                                               # smooth the tone from layer to layer: pull each hit most of the way to a straight soft-to-hard trend
    nv=len(K[nm][0]); L=np.array([[(lambda l:l-10*np.log10((10**(l[2:]/10)).sum()))(desc(eq(dry(nm,v,l),h) if g0 is None else eq(eq(dry(nm,v,l),h),fir(g0[v,l])))[0]) for l in range(6)] for v in range(nv)]); m=L.mean(0); x=np.arange(6)-2.5; sl=(m*x[:,None]).sum(0)/(x**2).sum()*SL.get(nm,.8); tr=m[2:5].mean(0)+sl*(np.arange(6)-3)[:,None]
    g=np.clip(.8*(tr[None]-L),-10,10); g[...,np.where(tr.mean(0)<-32)[0]]*=.3; return g
def hit(nm,vi,li):
    ks,rel,cls,lr,rl,pos,st,ln=K[nm]
    if nm not in CAL: CAL[nm]=fir(cal(nm)),room(pos,1); VO[nm]=voice(nm,CAL[nm][0])
    h,rm=CAL[nm]; x=dry(nm,vi,li); y=eq(eq(x,h),fir(VO[nm][vi,li]))
    if st is not None:                                         # breath of surface noise while the stick is in contact
        F=np.load(f'raw/{nm}_{vi}_{li}.npy')[:,4]; F=np.abs(F)/np.abs(F).max(); e=fftconvolve(F,np.exp(-np.arange(960)/SR/.0022))[:len(y)]; F=e/e.max(); F[int(.02*SR):]=0
        z=filt(np.random.default_rng(vi*50+li).standard_normal(len(y)),'highpass',2600 if nm=='kick' else 3500,2)*F; z=filt(z,'lowpass',6000,2); y+= (z*np.sqrt((y[:,0]**2).sum()/(z**2).sum())*10**((st+[-6,-4,-2,0,2,3.5][li])/20))[:,None]
    if y.shape[1]==1: y=np.repeat(y,2,1)
    p=10**(lr/40); y=y*[p,1/p]; m=y.mean(1); w=np.stack([fftconvolve(m,rm[:,c])[:len(m)+9000] for c in(0,1)],1); y=np.pad(y,((0,9000),(0,0)))+w[:len(y)+9000]*10**(rl/20)
    y=filt(y,'highpass',28 if nm=='kick' else 45 if nm in('floor','mid','high') else 90,2); n=int(ln*SR); y=y[:n]; f=int(.3*n); y[-f:]*=(np.cos(np.linspace(0,np.pi/2,f))**2)[:,None]
    pk=np.abs(y).max(); i=int(np.argmax(np.abs(y).max(1)>.02*pk)); y=y[max(0,i-12):]; y[:8]*=np.linspace(0,1,8)[:,None]; return y
if __name__=='__main__':
    for nm in sys.argv[1:] or K:
        show(nm+' REAL',ref(nm)); print('   eq',cal(nm).round(1))
        for li in (0,3,5): show(f'  L{li+1}',desc(hit(nm,0,li)))
