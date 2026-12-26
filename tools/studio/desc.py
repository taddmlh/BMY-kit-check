import numpy as np
from scipy.signal import butter,sosfiltfilt
SR=48000; FC=[45,90,180,355,710,1400,2800,5600,11000]
SOS=[butter(3,[f/1.414,min(f*1.414,23000)],'bandpass',fs=SR,output='sos') for f in FC]
def desc(x):
    x=np.asarray(x,float); x=x.mean(1) if x.ndim>1 else x; x=np.pad(x,(2400,4800)); L=[];D=[];A=[]
    for s in SOS:
        e=sosfiltfilt(s,x)**2; tot=e.sum(); L.append(10*np.log10(tot+1e-15)); c=1-np.cumsum(e)/tot
        i5=np.argmax(c<.316); i25=np.argmax(c<.01); D.append(3*(i25-i5)/SR*1000)   # -5 to -20 dB, as T60 in ms
    # attack crest: energy share in first 10 ms
    L=np.array(L); e=x**2; a=2400; return L-L.max(),np.array(D),10*np.log10(e[a:a+480].sum()/e.sum())
def show(n,r): print(f'{n:22}','lev',' '.join(f'{v:4.0f}' for v in r[0]),'| T60ms',' '.join(f'{v:5.0f}' for v in r[1]),'| first10ms %.0f'%r[2])
