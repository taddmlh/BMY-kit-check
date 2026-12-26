"""BMY Trap: every sound here is computed from sine waves, square waves and noise. No recordings, no samples."""
import numpy as np, struct
from scipy.signal import butter, sosfilt
SR=48000; VC=[28,46,66,82,102,116]; RG=[(0,37),(38,56),(57,74),(75,92),(93,109),(110,127)]
db=lambda x:20*np.log10(max(float(x),1e-9)); cv=lambda v:36*np.log10(v/127)
rms=lambda a:float(np.sqrt((a[:int(.15*SR)]**2).sum()/int(.15*SR)))
T=lambda s:np.arange(int(s*SR))/SR
def filt(x,kind,f,o=2): return sosfilt(butter(o,f,kind,fs=SR,output='sos'),x)
def noise(n,seed): return np.random.default_rng(seed).standard_normal(n)*.35
def sweep(t,f0,f1,tau,ph=0): return np.sin(ph+2*np.pi*(f0*t+(f1-f0)*tau*(1-np.exp(-t/tau))))       # settles on f0
def sat(x,d): return np.tanh(x*d)/np.tanh(d)
def metal(t,k,seed):                                                                              # six clashing square waves
    r=np.random.default_rng(seed); return sum(np.sign(np.sin(2*np.pi*f*k*t+r.uniform(0,6.28))) for f in (211,317,383,509,571,823))/6
# q = how hard, 0..1; s = variation seed
def thud(q,s,f,top,tau,hold,dec,drive,lp,beat,dust=0.,low2=0.,knock=150,kn=.9):
    # heavy, dull kick: the pitch barely moves (top/f is small), a held body, then a quick fall. No bounce.
    t=T(hold+dec*7); e=np.where(t<hold,1,np.exp(-(t-hold)/dec))*(1-np.exp(-t/.0012))
    x=sweep(t,f,top*(1+.12*q),tau)+low2*np.sin(2*np.pi*2*f*t+.6)*np.exp(-t/(hold+dec*.5)); x=sat(x*e+.12*e,drive*(.75+.5*q)); x-=filt(x,'lowpass',12,1)
    x+=kn*(.7+.5*q)*(np.sin(2*np.pi*knock*t+.3)*np.exp(-t/.030)+.45*np.sin(2*np.pi*knock*2.27*t)*np.exp(-t/.014))      # the dull knock: fixed pitches, so nothing slides
    x+=filt(noise(len(t),s),'bandpass',[500,1900+900*q])*np.exp(-t/.005)*beat*(.5+q)
    if dust:                                                     # worn-sampler grit: a short breath of noise, then fewer bits
        x+=filt(noise(len(t),s+5),'bandpass',[250,2600])*np.exp(-t/.055)*dust; k=40+50*q; x=np.round(x*k)/k
    return filt(x,'lowpass',lp*(.75+.5*q),2)
DEEP=lambda q,s:thud(q,s,50,84,.011,.040,.085,2.0,1100,2.2,knock=138,kn=1.0)
DUSTY=lambda q,s:thud(q,s,57,108,.008,.025,.060,3.0,2600,3.0,dust=.75,knock=172,kn=1.15)
HEAVY=lambda q,s:thud(q,s,43,68,.014,.060,.130,2.6,800,1.8,low2=.35,knock=112,kn=1.0)
def snare(q,s,clap=0.):
    t=T(.42); n=noise(len(t),s); d=1+.004*(s%3-1)
    body=(sweep(t,196*d,330,.012)*np.exp(-t/.055)+.5*sweep(t,347*d,480,.01)*np.exp(-t/.032))*(.95-.25*q)
    wire=filt(filt(n,'highpass',1300+900*q),'lowpass',7500+8000*q,1)*np.exp(-t/(.075+.03*q))*(1.1+.9*q); crack=filt(noise(len(t),s+50),'highpass',4000)*np.exp(-t/.006)*(.4+1.4*q)
    x=body+wire+crack
    if clap: x=x*.75+clapper(q,s+9)[:len(t)]*clap
    return sat(x,.9+.9*q)
def clapper(q,s):
    t=T(.45); n=filt(noise(len(t),s),'bandpass',[850,2600+1800*q]); r=np.random.default_rng(s); e=np.zeros(len(t))
    for k,at in enumerate((0,.0095,.0205)): a=at+(r.uniform(-.001,.001) if k else 0); e+=np.where(t>=a,np.exp(-(t-a)/.0045),0)*(.75+.1*k)
    e+=np.where(t>=.030,np.exp(-(t-.030)/(.06+.03*q)),0); return sat(n*e*3.2,1+q)
def hat(q,s,dec,L,k=1.0):
    t=T(L); x=metal(t,2.9*k*(1+.004*(s%3-1)),s)*.8+noise(len(t),s)*1.1; x=filt(filt(x,'highpass',6500+1200*q,4),'lowpass',11000+8000*q,1); a=1-np.exp(-t/.0003); return x*a*(np.exp(-t/dec)+.5*q*np.exp(-t/.004))
def rim(q,s):
    t=T(.12); return sat((np.sin(2*np.pi*1720*t)+.8*np.sin(2*np.pi*497*t))*np.exp(-t/.009)+filt(noise(len(t),s),'highpass',3000)*np.exp(-t/.0025)*(.3+q),1.2+q)
def tom(q,s,f,dec): t=T(.9); return sat(sweep(t,f,f*(1.7+.5*q),.03)*np.exp(-t/dec),1.1+q)+filt(noise(len(t),s),'bandpass',[600,3500])*np.exp(-t/.01)*(.15+.5*q)
def crash(q,s):
    t=T(2.6); x=metal(t,2.2,s)*.55+noise(len(t),s); return filt(x,'highpass',3200+800*q)*(np.exp(-t/(.45+.25*q))+.6*np.exp(-t/.05))*(1-np.exp(-t/.0005))
def ride(q,s):
    t=T(1.6); x=filt(metal(t,3.6,s),'bandpass',[3500,9500])*np.exp(-t/.4)+.5*np.sin(2*np.pi*3140*t)*np.exp(-t/.25)*(.5+q)+filt(noise(len(t),s),'highpass',7000)*np.exp(-t/.02)*(.3+q); return x
def cow(q,s): t=T(.5); x=np.sign(np.sin(2*np.pi*557*t))+np.sign(np.sin(2*np.pi*838*t)); return filt(x,'bandpass',[520,3200])*(np.exp(-t/.12)+.9*np.exp(-t/.012))
def conga(q,s,f,dec): t=T(.6); return sweep(t,f,f*(1.12+.1*q),.012)*np.exp(-t/dec)+filt(noise(len(t),s),'bandpass',[900,4000])*np.exp(-t/.004)*(.2+.6*q)
def clave(q,s): t=T(.15); return (np.sin(2*np.pi*2480*t)+.35*np.sin(2*np.pi*3710*t)*q)*np.exp(-t/.014)
def shake(q,s,back):
    t=T(.16); a=.011 if back else .004; e=np.where(t<a,(t/a)**1.5*.9+.1,np.exp(-(t-a)/(.024 if back else .030))); return filt(noise(len(t),s),'bandpass',[4200 if back else 5200,13000+4000*q])*e
def snap(q,s): t=T(.25); return filt(noise(len(t),s),'bandpass',[1500,3400+1500*q])*(np.exp(-t/.006)*2+.5*np.where(t>.008,np.exp(-(t-.008)/.035),0))
def zap(q,s): t=T(.22); return sat(sweep(t,180,4200+1800*q,.022)*np.exp(-t/.06),1.5)
def tamb(q,s): t=T(.3); return filt(metal(t,5.3,s)+noise(len(t),s),'highpass',7000)*(np.exp(-t/.05)+.5*np.where(t>.022,np.exp(-(t-.022)/.03),0))
def tri(q,s): t=T(1.5); return sum(a*np.sin(2*np.pi*f*t)*np.exp(-t/d) for f,a,d in((4180,1,.5),(6730,.6,.35),(9410,.4,.2)))*(1-np.exp(-t/.0008))
# name: [notes], level against the snare at velocity 82 (dB), choke group, builder
DR=[('kick',[36],7,2,DEEP),('snare',[38,92],0,0,lambda q,s:snare(q,s)),('clapsnare',[40,104],.5,0,lambda q,s:snare(q,s+20,.8)),('rim',[37],-8,0,rim),
    ('closedhat',[42,88],-15,1,lambda q,s:hat(q,s,.018,.12)),('openhat',[46,102],-11,1,lambda q,s:hat(q,s,.13,.6)),('tomfloor',[43],4,0,lambda q,s:tom(q,s,82,.26)),('tommid',[47],3,0,lambda q,s:tom(q,s,117,.22)),('tomhigh',[48],2,0,lambda q,s:tom(q,s,165,.18)),
    ('crash',[49],-9,0,crash),('ride',[51],-17,0,ride)]
PC=[('zap',[27],-9,0,zap),('snap',[28],-7,0,snap),('long808',[35],7,2,lambda q,s:thud(q,s,49,70,.014,.25,.60,2.2,900,.3,low2=.12)),('clap',[39],-3,0,clapper),('tambourine',[54,91],-14,0,tamb),('cowbell',[56],-9,0,cow),
    ('congamute',[62],-7,0,lambda q,s:conga(q,s,392,.035)),('congaopen',[63],-5,0,lambda q,s:conga(q,s,294,.13)),('congalow',[64],-4,0,lambda q,s:conga(q,s,220,.16)),('claves',[75],-10,0,clave),('triangle',[81],-16,0,tri),
    ('shaker',[82,88,89,90],-15,0,None)]
STD=db(.13355); S=[]; Z=([],[],[],[]); worst=[]
def add(nm,x): S.append((nm,(np.clip(x,-1,1)*32767).round().astype('<i2'))); return len(S)-1
for pi,K in enumerate((DR,PC,[('dustykick',[36],7,2,DUSTY)],[('heavykick',[36],7,2,HEAVY)])):
    for si,(nm,ks,rel,cls,fn) in enumerate(K):
        for vi,k in enumerate(ks):
            for li,v in enumerate(VC):
                q=v/127; seed=1000*pi+31*si+7*vi+11
                x=shake(q,seed,vi%2==1) if nm=='shaker' else fn(q,seed)
                x=filt(x,'highpass',24,1); n=len(x); f=int(min(.25*n,.05*SR)); x[-f:]*=np.cos(np.linspace(0,np.pi/2,f))**2
                want=10**((STD+rel-cv(82))/20)
                y=x*want/rms(x); over=db(abs(y).max()/.94)
                for _ in range(12):                                # peaks too tall for the level: round them off, then reset the level
                    if abs(y).max()<=.94: break
                    y=.94*np.tanh(y/.94); y=y*want/rms(y)
                if abs(y).max()>.97: y*=.97/abs(y).max()
                worst.append((round(over,1),nm,li+1,round(db(rms(y)/want),2)))
                i=add(f'{nm[:9]}{k}L{li+1}',y); Z[pi].append((k,RG[li],[i,i],cls))
print('peaks rounded most (dB over, sound, layer, level left short):',sorted(worst,reverse=True)[:8]); print('level misses',[w for w in worst if abs(w[3])>.3])
for p in (2,3): Z[p].extend(z for z in Z[0] if z[0]!=36)           # same kit, different kick; the other sounds are shared, not copied
smpl=bytearray(); sh=[]
for nm,x in S:
    a=len(smpl)//2; smpl+=x.tobytes(); e=len(smpl)//2; smpl+=b'\0'*92; sh.append(struct.pack('<20sIIIIIBbHH',nm.encode()[:19],a,e,a,e,SR,60,0,0,1))
g=lambda op,v:struct.pack('<Hh',op,v); rg=lambda op,r:struct.pack('<HBB',op,*r); inst=[];ibag=[];igen=[];imod=[];ph=[];pb=[];pg=[]
for pi,(prog,name) in enumerate(((112,'BMY Trap Deep'),(113,'BMY Trap Perc'),(114,'BMY Trap Dusty'),(115,'BMY Trap Heavy'))):
    inst.append(struct.pack('<20sH',name.encode(),len(ibag)))
    for k,r,ids,c in sorted(Z[pi],key=lambda z:(z[0],z[1])):
        for j,i in enumerate(ids):                                 # one mono sample to both sides, so it keeps full level
            ibag.append(struct.pack('<HH',len(igen),len(imod))); igen+=[rg(43,(k,k)),rg(44,r),g(17,-500 if j==0 else 500),g(38,2400),g(56,0),g(58,k),g(54,0)]+([g(57,c)] if c else [])+[struct.pack('<HH',53,i)]
            imod.append(struct.pack('<HHhHH',0x0502,48,864,0,0))
    ph.append(struct.pack('<20sHHHIII',name.encode(),prog,128,len(pb),0,0,0)); pb.append(struct.pack('<HH',len(pg),0)); pg.append(struct.pack('<HH',41,pi))
ph.append(struct.pack('<20sHHHIII',b'EOP',0,0,len(pb),0,0,0)); pb.append(struct.pack('<HH',len(pg),0)); pg.append(b'\0'*4)
inst.append(struct.pack('<20sH',b'EOI',len(ibag))); ibag.append(struct.pack('<HH',len(igen),len(imod))); igen.append(b'\0'*4); imod.append(b'\0'*10); sh.append(struct.pack('<20sIIIIIBbHH',b'EOS',*[0]*9))
def ch(c,d): d=bytes(d)+(b'\0' if len(d)%2 else b''); return c+struct.pack('<I',len(d))+d
lst=lambda k,d:ch(b'LIST',k+d); J=b''.join
info=ch(b'ifil',struct.pack('<HH',2,1))+ch(b'isng',b'EMU8000\0')+ch(b'INAM',b'BMY Trap\0')+ch(b'ICMT',b'BMY Trap: original sounds, computed from sine waves, square waves and noise. No recordings used.\0')
pd=J(ch(c,J(v)) for c,v in [(b'phdr',ph),(b'pbag',pb),(b'pmod',[b'\0'*10]),(b'pgen',pg),(b'inst',inst),(b'ibag',ibag),(b'imod',imod),(b'igen',igen),(b'shdr',sh)])
body=b'sfbk'+lst(b'INFO',info)+lst(b'sdta',ch(b'smpl',smpl))+lst(b'pdta',pd); open('BMY-Trap.sf2','wb').write(ch(b'RIFF',body)); print('MB',round(len(body)/1e6,1),len(S),'samples')
