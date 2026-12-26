from level import *
from scipy.io import wavfile
from scipy.signal import resample_poly,lfilter
SF='/root/w/gu/GeneralUser-GS.sf2'; SR=44100; VC=[28,46,66,82,102,116]; RG=[(0,37),(38,56),(57,74),(75,92),(93,109),(110,127)]; tops=[r[1] for r in RG]; HOLD=5.2; GAP=6.0
HID={42:[88,89,90,91],38:[92,93,94,95],36:[96,97],51:[98,99],37:[100,101],46:[102,103],40:[104],49:[105],48:[106],47:[107],43:[108]}
KITS={'Standard':(0,120,{},1.0),'Jazz':(32,121,{},1.0),'Brush':(40,122,{40:39},1.0),'808-909':(25,123,{},.3)}   # GU program, BMY program, note remap, how much the variations differ
SEC={49:4.8,51:3.8,46:2.6,42:.8,37:.6,38:1.2,40:1.2,36:1.2,48:1.8,47:2.0,43:2.4}
db=lambda x:20*np.log10(max(float(x),1e-9)); rms=lambda a:float(np.sqrt((a.mean(1)[:int(.15*SR)]**2).sum()/int(.15*SR)))
def render(prog,notes):
    E=[];at={};s=1.0
    for k in notes:
        for v in VC: at[k,v]=s; E+=[(round(s*1000),1,k,v),(round((s+HOLD)*1000),0,k,0)]; s+=GAP
    tk=b'\0\xff\x51\x03'+struct.pack('>I',1000000)[1:]+b'\0'+bytes([0xc9,prog]); l=0
    for t,o,k,v in sorted(E): tk+=vl(t-l)+bytes([0x99 if o else 0x89,k,v]); l=t
    tk+=vl(3000)+b'\xff\x2f\0'; open('g.mid','wb').write(b'MThd'+struct.pack('>IHHH',6,0,1,1000)+b'MTrk'+struct.pack('>I',len(tk))+tk)
    subprocess.run(['fluidsynth','-ni','-R0','-C0','-g','0.5','-r',str(SR),'-O','float','-T','wav','-F','g.wav',SF,'g.mid'],check=True,capture_output=True)
    _,X=wavfile.read('g.wav'); X=X.astype(float); o={}
    for (k,v),s_ in at.items():
        a=X[int(s_*SR)-300:int((s_+GAP-.2)*SR)]; e=np.abs(a).max(1); i=int(np.argmax(e>.05*e.max())); a=a[max(0,i-24):].copy(); a[:12]*=np.linspace(0,1,12)[:,None]; o[k,v]=a
    return o
def cent(a,c): u=resample_poly(a,8,1,axis=0); x=np.arange(0,len(u)-1,8*2**(c/1200)); return np.stack([np.interp(x,np.arange(len(u)),u[:,q]) for q in(0,1)],1)
def shelf(a,g,f=3500):
    A=10**(g/40);w=2*np.pi*f/SR;c=np.cos(w);al=np.sin(w)/2*np.sqrt(2);q=2*np.sqrt(A)*al
    b=[A*((A+1)+(A-1)*c+q),-2*A*((A-1)+(A+1)*c),A*((A+1)+(A-1)*c-q)];d=[(A+1)-(A-1)*c+q,2*((A-1)-(A+1)*c),(A+1)-(A-1)*c-q];return lfilter(np.array(b)/d[0],np.array(d)/d[0],a,axis=0)
REC=[(5,.9,.6),(-6,-1.0,-.7),(-3,1.2,-.4),(4,-.7,.5)]
def craft(a,j,am): c,g,at=REC[j]; y=shelf(cent(a,c*am),g*am); t=np.arange(len(y))/SR; return y*10**(at*am/20*np.exp(-t/.008))[:,None]
def trim(a,k):
    e=np.abs(a).max(1); i=np.nonzero(e>e.max()*10**(-62/20))[0]; n=min(int(i[-1])+240,int(SEC[k]*SR)); a=a[:n].copy(); capped=n>=int(SEC[k]*SR)-1; f=min(int(.35*n),int(.6*SR)) if capped else min(int(.15*n),int(.05*SR)); a[-f:]*=(np.cos(np.linspace(0,np.pi/2,f))**2)[:,None]; return a
def make(name):
    prog,bp,remap,am=KITS[name]; raw=render(prog,sorted({remap.get(k,k) for k in HID})); A={}
    n2={k:rms(raw[remap.get(k,k),82]) for k in HID}
    if name=='Brush': n2[38]*=10**(8.7/20)          # bring the brush tap up to where the Jazz snare sits; it was 17 dB under the kick
    for k,h in HID.items():
        for vi,kk in enumerate([k]+h):
            for li,v in enumerate(VC):
                a=raw[remap.get(k,k),v]; a=craft(a,vi-1,am) if vi else a; a=trim(a,k); A[kk,li]=a*n2[k]/rms(a)
    print(name,'balance at 82',{k:round(db(n2[k]/n2[38]),1) for k in n2},'seconds',{k:round(len(A[k,3])/SR,2) for k in HID}); return A,bp
def write(A,bp,name,path,G):
    sm=bytearray();H_=[];ibag=[];igen=[];imod=[];g=lambda op,v:struct.pack('<Hh',op,v);rg=lambda op,r:struct.pack('<HBB',op,*r);pk=0;shared=0
    def add(y,nm,ty,link): 
        s=len(sm)//2;sm.extend(np.round(y*32767).astype('<i2').tobytes());e=len(sm)//2;sm.extend(b'\0'*92);H_.append(struct.pack('<20sIIIIIBbHH',nm.encode()[:19],s,e,s,e,SR,60,0,link,ty));return len(H_)-1
    for k in sorted({q for q,_ in A}):
        ref=None
        for li in range(5,-1,-1):
            a=A[k,li]*G; pk=max(pk,np.abs(a).max()); 
            if ref is not None:
                w=min(len(a),len(ref),int(.4*SR))
                if np.sqrt(((a[:w]-ref[:w])**2).mean())<.02*np.sqrt((ref[:w]**2).mean()): shared+=1; ids_=ids
                else: ref=None
            if ref is None:
                L,R=a[:,0],a[:,1]; ll,rr,lr=np.dot(L,L),np.dot(R,R),np.dot(L,R); rest=1-lr*lr/(ll*rr)
                if rest<1e-4:                         # one signal, just panned: keep one copy and a pan setting (equal power)
                    th=np.arctan2(np.sqrt(rr),np.sqrt(ll)); mono=L*np.cos(th)+R*np.sin(th); mpk=np.abs(mono).max(); pk=max(pk,mpk); ids=[(int(round((th/(np.pi/2)-.5)*1000)),add(mono,f'{name}{k}_{li}',1,0))]
                else: n=len(H_); ids=[(-500,add(L,f'{name}{k}_{li}L',4,n+1)),(500,add(R,f'{name}{k}_{li}R',2,n))]
                ref=a
            for pan,i in ids: 
                ibag.append((k,li,pan,i))
    bg=[]
    for k,li,pan,i in sorted(ibag):
        bg.append(struct.pack('<HH',len(igen),len(imod))); igen+=[rg(43,(k,k)),rg(44,RG[li]),g(17,pan),g(38,2400),g(56,0),g(58,k),g(54,0)]+([g(57,1)] if k in(42,46,88,89,90,91,102,103) else [])+[struct.pack('<HH',53,i)]; imod.append(struct.pack('<HHhHH',0x0502,48,864,0,0))
    assert pk<1,pk; nm=('BMY '+name).encode(); inst=[struct.pack('<20sH',nm,0),struct.pack('<20sH',b'EOI',len(bg))]; bg.append(struct.pack('<HH',len(igen),len(imod))); igen.append(b'\0'*4); imod.append(b'\0'*10); H_.append(struct.pack('<20sIIIIIBbHH',b'EOS',*[0]*9))
    ph=[struct.pack('<20sHHHIII',nm,bp,128,0,0,0,0),struct.pack('<20sHHHIII',b'EOP',0,0,1,0,0,0)];pb=[struct.pack('<HH',0,0),struct.pack('<HH',1,0)];pg=[struct.pack('<HH',41,0),b'\0'*4]
    def ch(c,d): d=bytes(d)+(b'\0' if len(d)%2 else b'');return c+struct.pack('<I',len(d))+d
    LS=lambda k,d:ch(b'LIST',k+d);J=b''.join
    info=ch(b'ifil',struct.pack('<HH',2,1))+ch(b'isng',b'EMU8000\0')+ch(b'INAM',nm+b'\0')+ch(b'ICMT',b'From GeneralUser GS by S. Christian Collins, modified: rebuilt to the BMY kit standard, levels matched, variations crafted.\0')
    open(path,'wb').write(ch(b'RIFF',b'sfbk'+LS(b'INFO',info)+LS(b'sdta',ch(b'smpl',sm))+LS(b'pdta',J(ch(c,J(v)) for c,v in [(b'phdr',ph),(b'pbag',pb),(b'pmod',[b'\0'*10]),(b'pgen',pg),(b'inst',inst),(b'ibag',bg),(b'imod',imod),(b'igen',igen),(b'shdr',H_)])))); return db(pk),shared
if __name__=='__main__':
    os.makedirs('out',exist_ok=True); ref=m(K[0][1],128,0,G,g3)
    for name in KITS:
        A,bp=make(name); mx=max(np.abs(a).max() for a in A.values()); t0=min(1,.9/mx); write(A,bp,name,'t.sf2',t0); d=float(ref+TARGET-m('t.sf2',128,bp,G,g3)); O=f'out/BMY-{name}.sf2'
        print('   gain %.2f peak %.1f shared %d'%(d,*write(A,bp,name,O,t0*10**(d/20))),'MB %.1f'%(os.path.getsize(O)/1e6),{g:lufs(O,128,bp,G[g])[0] for g in G})
