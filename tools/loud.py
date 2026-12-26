import struct,subprocess,sys,re,os
V={'1':28,'2':46,'3':66,'4':82,'5':102,'6':120}
G={'rock':{42:'4.3.4.3.4.3.4.3.',38:'....5.......5...',36:'5.....4.5.......'},
   'busy':{42:'4343434343434343',38:'....5..1.1..5..1',36:'5..3..4...4.....'},
   'ride+tom':{51:'4.3.4.3.4.3.4.3.',38:'....5.......5...',36:'5.......5.4.....',43:'..............44',47:'............44..',49:'5...............'},
   'soft':{42:'3.2.3.2.3.2.3.2.',37:'....3.......3...',36:'3.......3.2.....'}}
PG={'shaker':{82:'4232423242324232'},'congas':{62:'4...3...4...3...',63:'..4...4...4...4.',64:'......3.......3.'},'tamb+cowbell':{54:'..4...4...4...4.',56:'4...4...4...4...'},'clave+cabasa':{75:'4..4..4...4.4...',69:'3232323232323232'}}
def vl(x):
    o=[x&127]; x>>=7
    while x: o.append(128|(x&127)); x>>=7
    return bytes(reversed(o))
def lufs(sf,bank,prog,p,ch=9):
    E=[]
    for b in range(4):
        for n,s in p.items():
            for i,c in enumerate(s):
                if c in V: t=(b*16+i)*120; E+=[(t,1,n,V[c]),(t+60,0,n,0)]
    tk=b'\0\xff\x51\x03'+struct.pack('>I',545454)[1:]; l=0
    for t,o,n,v in sorted(E): tk+=vl(t-l)+bytes([(0x90 if o else 0x80)|9,n,v]); l=t
    tk+=vl(7680-l+240)+b'\xff\x2f\0'; f=f'x{os.getpid()}'; open(f+'.mid','wb').write(b'MThd'+struct.pack('>IHHH',6,0,1,480)+b'MTrk'+struct.pack('>I',len(tk))+tk)
    open(f+'.cfg','w').write(f'select 9 1 {bank} {prog}\n')
    r=subprocess.run(['fluidsynth','-ni','-R0','-C0','-g','1','-r','48000','-O','float','-T','wav','-o','synth.midi-bank-select=gs','-f',f+'.cfg','-F',f+'.wav',sf,f+'.mid'],capture_output=True,text=True)
    q=subprocess.run(['ffmpeg','-i',f+'.wav','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr; i=q.rindex('Summary'); return float(re.search(r'I:\s+(-?[\d.]+|-inf)',q[i:]).group(1)),float(re.search(r'Peak:\s+(-?[\d.]+|-inf)',q[i:]).group(1))
H='/home/claude/'
K=[('Standard 1','/root/w/gu/GeneralUser-GS.sf2',128,0),('Crocell',H+'BMY-Crocell-RR.sf2',128,110),('DRS','BMY-DRS-RR.sf2',128,117),('Muldjord','BMY-Muldjord-RR.sf2',128,118),('Studio',H+'BMY-Studio-Modelled.sf2',128,116),('Trap Deep',H+'BMY-Trap.sf2',128,112),('Trap Dusty',H+'BMY-Trap.sf2',128,114),('Trap Heavy',H+'BMY-Trap.sf2',128,115),('Dynamic R2','/root/w/dyn2/d5.sf2',128,110)]
P=[('GU perc',K[0][1],128,0),('BMY Percussion',H+'BMY-Full-Kit-Example.sf2',128,111)]
if __name__=='__main__':
    print('LUFS / true peak'); 
    for n,f,b,p in K: print(n.ljust(16),'  '.join(f'{g} %.1f/%.1f'%lufs(f,b,p,s) for g,s in G.items()),flush=True)
    for n,f,b,p in P: print(n.ljust(16),'  '.join(f'{g} %.1f/%.1f'%lufs(f,b,p,s) for g,s in PG.items()),flush=True)
