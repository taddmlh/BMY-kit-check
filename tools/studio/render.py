import numpy as np,os,sys,time
from concurrent.futures import ThreadPoolExecutor as TP
from td import drum; from tp import plate,TC
from t2p import TR,TO,TH
Q=[0,1,2,3,4,5]; os.makedirs('raw',exist_ok=True)
VS=[.9,1.7,2.8,4.2,7,10.5]
TOMV=lambda li:VS[li]
def D(li,vi,**k):
    r=np.random.default_rng(100*vi+li); k['vs']=k.get('vk',1)*VS[li]*(1+.05*(r.random()-.5)); k.pop('vk',0); k['r0']=k['r0']*(1+.22*(r.random()-.5)); k['seed']=vi*7+li+1; return drum(**k)
SN=dict(dur=.95,a=.1778,depth=.14,fb=152,fr=270,sb=.36,sr=.11,d0=7.5,d1=20,dr0=1.2,cav=.16,r0=.14,fmax=8000,mic=.8,wires=.045,wgap=2e-5,wf=90,wd=55,wk=2.5e4,wm=1,cs=2,tm=45,md=.8,ks=4e6,ms=.05,sbend=.005)
J={}
def add(nm,ks,f):
    for vi,k in enumerate(ks):
        for li in range(6): J[f'raw/{nm}_{vi}_{li}.npy']=(lambda f=f,vi=vi,li=li:f(li,vi))
add('kick',[36,96,97],lambda li,vi:D(li,vi,dur=.9,a=.2794,depth=.42,fb=46,fr=55,sb=.5,sr=.36,d0=8,d1=38,cav=.03,r0=.12,ms=.12,ks=2.5e6,al=1.7,sbend=.008,fmax=4200,mic=.3,tm=35,cs=3,vk=.75,md=1.1))
add('snare',[38,92,93,94,95],lambda li,vi:D(li,vi,**SN))
add('rim',[40,104],lambda li,vi:D(li,vi,**{**SN,'r0':.42,'hoop':1.,'ks':8e6,'dur':1.1}))
for nm,ks,a,d,f in (('floor',[43,108],.2032,.38,66),('mid',[47,107],.1651,.25,98),('high',[48,106],.1524,.21,132)):
    add(nm,ks,lambda li,vi,a=a,d=d,f=f:D(li,vi,dur=1.7,a=a,depth=d,fb=f,fr=f*1.0,d0=3.2,d1={66:16,98:19,132:23}[f],md=.62,cav=.03,r0=.24,cs=int(f),tm=70,fmax=6500 if a<.2 else 5500,ms=.05,ks=5e6,sbend=.004))
def P(li,vi,dur,h,dia,dome,bell,sx,sy,moms,taus,gap,K,cs,T,mm=.05):
    r=np.random.default_rng(1000+100*vi+li); j=lambda w:w*(r.random()-.5)
    return plate(dur,h,dia,dome,bell,sx+j(mm),sy+j(mm),moms[li]*(1+j(.08)),taus[li]*(1+j(.1)),1,gap*(1+j(.3)),K,vi*6+li+1,cs,T)
geo=lambda a,b:list(np.geomspace(a,b,6))
add('chh',[42,88,89,90,91],lambda li,vi:P(li,vi,.45,.001,.355,.008,.012,.15,.3,geo(.006,.1),geo(.0003,.00014),2e-6,2e9,3,TH))
add('ohh',[46,102,103],lambda li,vi:P(li,vi,2.1,.001,.355,.008,.012,.15,.3,geo(.01,.16),geo(.0003,.00017),3e-5,2e9,3,TO))
add('crash',[49,105],lambda li,vi:P(li,vi,3.8,.0008,.43,.012,.012,.2,.3,geo(.05,.42),geo(.0006,.0003),0,0,1,TC))
add('ride',[51,98,99],lambda li,vi:P(li,vi,3.0,.0013,.51,.014,.02,.31,.42,geo(.012,.09),geo(.00022,.00011),0,0,2,TR))
if __name__=='__main__':
    only=sys.argv[1:]; todo=[k for k in J if (not only or any(k.startswith('raw/'+o) for o in only)) and not os.path.exists(k)]; t=time.time()
    with TP(2) as ex: list(ex.map(lambda k:np.save(k,J[k]()),todo))
    print(len(todo),'rendered',round(time.time()-t),'s')
