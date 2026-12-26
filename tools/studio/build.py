import sys; sys.argv=sys.argv[:1]
from mix import *; from concurrent.futures import ProcessPoolExecutor as PP
OFF=-6.0; STD=db(.13355)+OFF
rms=lambda y:float(np.sqrt((y.mean(1)[:int(.15*SR)]**2).sum()/int(.15*SR)))
def one(a):
    nm,vi,li=a; ks,rel,cls=K[nm][:3]; y=hit(nm,vi,li); want=10**((STD+rel-cv(82))/20); y=y*want/rms(y); over=db(np.abs(y).max()/.95)
    for _ in range(14):
        pk=np.abs(y).max()
        if pk<=.95: break
        t=.6; a=np.abs(y); y=np.where(a>t,np.sign(y)*(t+(.95-t)*np.tanh((a-t)/(.95-t))),y); y=y*want/rms(y)
    if np.abs(y).max()>.97: y*=.97/np.abs(y).max()
    return a_key(nm,vi,li),y,over,db(rms(y)/want)
a_key=lambda nm,vi,li:(nm,vi,li)
if __name__=='__main__':
    jobs=[(nm,vi,li) for nm in K for vi in range(len(K[nm][0])) for li in range(6)]
    with PP(2) as ex: R={r[0]:r[1:] for r in ex.map(one,jobs,chunksize=6)}
    print('most peak rounding',sorted(((round(v[1],1),k) for k,v in R.items()),reverse=True)[:14]); print('level misses',[(k,round(v[2],2)) for k,v in R.items() if abs(v[2])>.2])
    S=[];Z=[]
    for (nm,vi,li),(y,_,_) in R.items():
        k=K[nm][0][vi]; ids=[]
        for c in(0,1): S.append((f'{k:03d} {nm} L{li+1}{"LR"[c]}',(np.clip(y[:,c],-1,1)*32767).round().astype('<i2'))); ids.append(len(S)-1)
        Z.append((k,RG[li],ids,K[nm][2]))
    smpl=bytearray(); sh=[]
    for i,(nm,x) in enumerate(S):
        a=len(smpl)//2; smpl+=x.tobytes(); e=len(smpl)//2; smpl+=b'\0'*92; sh.append(struct.pack('<20sIIIIIBbHH',nm.encode()[:19],a,e,a,e,SR,60,0,i^1,4 if i%2==0 else 2))
    g=lambda op,v:struct.pack('<Hh',op,v); rg=lambda op,r:struct.pack('<HBB',op,*r); ibag=[];igen=[];imod=[]; name=b'BMY Studio Modelled'
    for k,r,ids,c in sorted(Z,key=lambda z:(z[0],z[1])):
        for j,i in enumerate(ids):
            ibag.append(struct.pack('<HH',len(igen),len(imod))); igen+=[rg(43,(k,k)),rg(44,r),g(17,-500 if j==0 else 500),g(38,2400),g(56,0),g(58,k),g(54,0)]+([g(57,c)] if c else [])+[struct.pack('<HH',53,i)]; imod.append(struct.pack('<HHhHH',0x0502,48,864,0,0))
    inst=[struct.pack('<20sH',name,0),struct.pack('<20sH',b'EOI',len(ibag))]; ibag.append(struct.pack('<HH',len(igen),len(imod))); igen.append(b'\0'*4); imod.append(b'\0'*10); sh.append(struct.pack('<20sIIIIIBbHH',b'EOS',*[0]*9))
    ph=[struct.pack('<20sHHHIII',name,116,128,0,0,0,0),struct.pack('<20sHHHIII',b'EOP',0,0,1,0,0,0)]; pb=[struct.pack('<HH',0,0),struct.pack('<HH',1,0)]; pg=[struct.pack('<HH',41,0),b'\0'*4]
    def ch(c,d): d=bytes(d)+(b'\0' if len(d)%2 else b''); return c+struct.pack('<I',len(d))+d
    lst=lambda k,d:ch(b'LIST',k+d); J=b''.join
    info=ch(b'ifil',struct.pack('<HH',2,1))+ch(b'isng',b'EMU8000\0')+ch(b'INAM',b'BMY Studio (modelled)\0')+ch(b'ICMT',b'BMY Studio: original acoustic kit, calculated by physical simulation of drum heads, shells, snare wires and cymbal plates. No recordings or samples used. Tone balance set against measurements of real kits.\0')
    pd=J(ch(c,J(v)) for c,v in [(b'phdr',ph),(b'pbag',pb),(b'pmod',[b'\0'*10]),(b'pgen',pg),(b'inst',inst),(b'ibag',ibag),(b'imod',imod),(b'igen',igen),(b'shdr',sh)])
    body=b'sfbk'+lst(b'INFO',info)+lst(b'sdta',ch(b'smpl',smpl))+lst(b'pdta',pd); open('/home/claude/BMY-Studio-Modelled.sf2','wb').write(ch(b'RIFF',body)); print('MB',round(len(body)/1e6,1),len(S)//2,'hits')
