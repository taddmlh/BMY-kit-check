import struct,numpy as np,sys
from loud import *
TARGET=-8.0      # every BMY kit and percussion set sits this far under GeneralUser Standard 1, so nothing needs limiting
def rd(path):
    b=bytearray(open(path,'rb').read()); ck={}; o=12
    while o+8<=len(b):
        n=struct.unpack('<I',b[o+4:o+8])[0]
        if b[o:o+4]==b'LIST':
            p=o+12
            while p+8<=o+8+n: m=struct.unpack('<I',b[p+4:p+8])[0]; ck[bytes(b[p:p+4])]=(p+8,m); p+=8+m+(m&1)
        o+=8+n+(n&1)
    return b,ck
def rows(b,ck,c,f): z=struct.calcsize(f); a,n=ck[c]; return [struct.unpack(f,b[a+z*i:a+z*i+z]) for i in range(n//z)]
def regain(src,dst,fn):                      # fn(program, note) -> dB; scales the audio itself, so every sampler agrees
    b,ck=rd(src); ph=rows(b,ck,b'phdr','<20sHHHIII'); pb=rows(b,ck,b'pbag','<HH'); pg=rows(b,ck,b'pgen','<HH'); it=rows(b,ck,b'inst','<20sH'); ib=rows(b,ck,b'ibag','<HH'); ig=rows(b,ck,b'igen','<HH'); sh=rows(b,ck,b'shdr','<20sIIIIIBbHH'); g={}
    for i in range(len(ph)-1):
        for z in range(ph[i][3],ph[i+1][3]):
            for op,ins in pg[pb[z][0]:pb[z+1][0]]:
                if op!=41: continue
                for y in range(it[ins][1],it[ins+1][1]):
                    d=dict(ig[ib[y][0]:ib[y+1][0]])
                    if 53 in d: g.setdefault(d[53],set()).add(round(fn(ph[i][1],d[43]&255),3))
    a,n=ck[b'smpl']; pcm=np.frombuffer(bytes(b[a:a+n]),'<i2').astype(float); pk=0
    for s,v in g.items():
        assert len(v)==1,(s,v); x=pcm[sh[s][1]:sh[s][2]]; x*=10**(min(v)/20); pk=max(pk,np.abs(x).max())
    assert pk<=32767,pk; b[a:a+n]=np.round(pcm).astype('<i2').tobytes(); open(dst,'wb').write(b); return 20*np.log10(pk/32768)
g3=['rock','busy','ride+tom']; m=lambda f,b,p,D,ks:np.mean([lufs(f,b,p,D[k])[0] for k in ks])
if __name__=='__main__':
    ref=m(K[0][1],128,0,G,g3); rp=m(K[0][1],128,0,PG,PG); dr=lambda f,p:round(ref+TARGET-m(f,128,p,G,g3),2)
    F=H+'BMY-Full-Kit-Example.sf2'; c=dr(H+'BMY-Crocell-RR.sf2',110); pc=round(rp+TARGET-m(F,128,111,PG,PG),2)
    T=H+'BMY-Trap.sf2'; td={p:dr(T,p) for p in(112,114,115)}; t0=round(np.mean(list(td.values())),2); q=['shaker','congas']; tp=round(m(K[0][1],128,0,PG,q)+TARGET-m(T,128,113,PG,q),2)
    gains=dict(crocell=c,percussion=pc,drs=dr('BMY-DRS-RR.sf2',117),muldjord=dr('BMY-Muldjord-RR.sf2',118),studio=dr(H+'BMY-Studio-Modelled.sf2',116),trap=t0,trap_percussion=tp); print('ref',round(ref,1),round(rp,1),'gains',gains,'trap each',td)
    os.makedirs('out',exist_ok=True)
    print('peaks',regain(H+'BMY-Crocell-RR.sf2','out/BMY-Crocell-RR.sf2',lambda p,k:c),regain(F,'out/BMY-Full-Kit-Example.sf2',lambda p,k:c if p==110 else pc),regain('BMY-DRS-RR.sf2','out/BMY-DRS-RR.sf2',lambda p,k:gains['drs']),regain('BMY-Muldjord-RR.sf2','out/BMY-Muldjord-RR.sf2',lambda p,k:gains['muldjord']),regain(H+'BMY-Studio-Modelled.sf2','out/BMY-Studio-Modelled.sf2',lambda p,k:gains['studio']),regain(T,'out/BMY-Trap.sf2',lambda p,k:t0 if p!=113 or k in(28,35,39) else tp))
